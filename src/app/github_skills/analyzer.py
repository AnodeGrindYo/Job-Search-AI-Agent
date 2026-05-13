"""Repository analyzer for GitHub skill extraction."""
from __future__ import annotations

import asyncio
import inspect
import json
import re
import tomllib
from datetime import datetime, timezone
from math import log10
from typing import Any, Callable

from app.github_skills.evidence import SkillIndex
from app.github_skills.github_http import GitHubHTTP
from app.github_skills.rules import SkillRules


async def _invoke(func: Callable[..., Any], *args: Any) -> Any:
    if inspect.iscoroutinefunction(func):
        return await func(*args)
    return await asyncio.to_thread(func, *args)


async def _invoke_kwargs(func: Callable[..., Any], /, **kwargs: Any) -> Any:
    if inspect.iscoroutinefunction(func):
        return await func(**kwargs)
    return await asyncio.to_thread(lambda: func(**kwargs))


def category_for_skill(skill_name: str) -> str | None:
    for category, skills in SkillRules.CATEGORIES.items():
        if skill_name in skills:
            return category
    return None


class RepoAnalyzer:
    """Analyze one repository through independent evidence channels."""

    def __init__(
        self,
        gh: GitHubHTTP,
        owner: str,
        repo_meta: dict[str, Any],
        *,
        use_llm: bool = False,
        llm_generate_fn: Callable[..., str] | None = None,
        llm_model: str = "qwen3:latest",
        llm_base_url: str = "http://localhost:11434",
        llm_timeout: int = 10,
    ) -> None:
        self.gh = gh
        self.owner = owner
        self.meta = repo_meta
        self.repo = str(repo_meta["name"])
        self.default_branch = str(repo_meta.get("default_branch") or "HEAD")
        self._tree_cache: list[str] | None = None
        self.use_llm = use_llm
        self.llm_generate_fn = llm_generate_fn
        self.llm_model = llm_model
        self.llm_base_url = llm_base_url
        self.llm_timeout = llm_timeout
        self.llm_summary: str | None = None

    async def analyze(self) -> SkillIndex:
        index = SkillIndex()
        multiplier = self.recency_factor() * self.popularity_factor()
        await self._load_tree()
        channels = [
            self._channel_languages(index, multiplier),
            self._channel_file_hints(index, multiplier),
            self._channel_py_deps(index, multiplier),
            self._channel_js_deps(index, multiplier),
            self._channel_topics(index, multiplier),
            self._channel_name_desc(index, multiplier),
            self._channel_notebooks(index, multiplier),
            self._channel_readme(index, multiplier),
        ]
        if self.use_llm:
            channels.append(self._channel_llm_summary(index, multiplier))
        await asyncio.gather(*channels)
        return index

    def recency_factor(self) -> float:
        pushed_at = self.meta.get("pushed_at")
        if not pushed_at:
            return 1.0
        try:
            pushed = datetime.fromisoformat(str(pushed_at).replace("Z", "+00:00"))
        except ValueError:
            return 1.0
        days = (datetime.now(timezone.utc) - pushed).days
        if days <= 30:
            return 1.5
        if days <= 180:
            return 1.3
        if days <= 365:
            return 1.1
        return 1.0

    def popularity_factor(self) -> float:
        stars = int(self.meta.get("stargazers_count") or 0)
        forks = int(self.meta.get("forks_count") or 0)
        return 1.0 + min(0.5, log10(1 + stars + 0.5 * forks) / 4)

    async def _load_tree(self) -> None:
        if self._tree_cache is not None:
            return
        try:
            tree = await _invoke(
                self.gh.get_repo_tree, self.owner, self.repo, self.default_branch
            )
        except Exception:
            tree = []
        self._tree_cache = [str(path) for path in tree if path]

    async def _get_file(self, path: str) -> str | None:
        try:
            content = await _invoke(
                self.gh.get_file, self.owner, self.repo, path, self.default_branch
            )
        except Exception:
            return None
        return content if isinstance(content, str) else None

    async def _channel_languages(self, index: SkillIndex, multiplier: float) -> None:
        try:
            languages = await _invoke(self.gh.get_repo_languages, self.owner, self.repo)
        except Exception:
            return
        if not isinstance(languages, dict):
            return
        total = sum(int(value) for value in languages.values()) or 1
        for language, byte_count in languages.items():
            skill = SkillRules.map_language(str(language))
            if not skill:
                continue
            fraction = int(byte_count) / total
            if fraction < 0.02:
                continue
            index.add(
                skill,
                self.repo,
                round((0.4 + 2.6 * fraction) * multiplier, 3),
                f"{language} {fraction * 100:.1f}%",
                "languages",
            )

    async def _channel_file_hints(self, index: SkillIndex, multiplier: float) -> None:
        for path in self._tree_cache or []:
            for pattern, skill, base_weight in SkillRules.FILE_HINTS:
                if base_weight <= 0:
                    continue
                if re.search(pattern, path, re.IGNORECASE):
                    index.add(
                        skill,
                        self.repo,
                        round(base_weight * multiplier, 3),
                        path,
                        "file_hints",
                    )

    async def _channel_py_deps(self, index: SkillIndex, multiplier: float) -> None:
        paths = set(self._tree_cache or [])
        candidates = [
            path
            for path in paths
            if path.rsplit("/", 1)[-1].lower().startswith("requirements")
            and path.lower().endswith(".txt")
        ]
        candidates.extend(path for path in paths if path.rsplit("/", 1)[-1] in {"pyproject.toml", "Pipfile"})

        for path in candidates:
            content = await self._get_file(path)
            if not content:
                continue
            deps = _extract_python_dependencies(path, content)
            for dep in deps:
                skill = SkillRules.PY_DEP_TO_SKILL.get(dep)
                if skill:
                    index.add(skill, self.repo, round(1.6 * multiplier, 3), dep, "py_deps")
                concept = getattr(SkillRules, "PY_DEP_CONCEPTUAL", {}).get(dep)
                if concept:
                    index.add(concept, self.repo, round(0.9 * multiplier, 3), dep, "py_deps")

    async def _channel_js_deps(self, index: SkillIndex, multiplier: float) -> None:
        paths = [
            path
            for path in self._tree_cache or []
            if path.rsplit("/", 1)[-1] == "package.json"
        ][:5]
        for path in paths:
            content = await self._get_file(path)
            if not content:
                continue
            try:
                package = json.loads(content)
            except json.JSONDecodeError:
                continue
            deps: dict[str, Any] = {}
            for key in ("dependencies", "devDependencies", "peerDependencies"):
                value = package.get(key)
                if isinstance(value, dict):
                    deps.update(value)
            for dep in {str(name).lower() for name in deps}:
                skill = SkillRules.JS_DEP_TO_SKILL.get(dep)
                if skill:
                    index.add(skill, self.repo, round(1.6 * multiplier, 3), dep, "js_deps")

    async def _channel_topics(self, index: SkillIndex, multiplier: float) -> None:
        topic_map = getattr(SkillRules, "TOPIC_TO_SKILL", {})
        for topic in self.meta.get("topics") or []:
            skill = topic_map.get(str(topic).lower())
            if skill:
                index.add(skill, self.repo, round(2.0 * multiplier, 3), str(topic), "topics")

    async def _channel_name_desc(self, index: SkillIndex, multiplier: float) -> None:
        text = f"{self.repo} {self.meta.get('description') or ''}"
        text = text.replace("_", " ").replace("-", " ")
        for pattern, skill, base_weight in getattr(SkillRules, "REPO_KEYWORD_SKILLS", []):
            if re.search(pattern, text, re.IGNORECASE):
                index.add(
                    skill,
                    self.repo,
                    round(base_weight * multiplier, 3),
                    pattern,
                    "name_desc",
                )

    async def _channel_notebooks(self, index: SkillIndex, multiplier: float) -> None:
        notebook_paths = [
            path for path in self._tree_cache or [] if path.lower().endswith(".ipynb")
        ][:5]
        for path in notebook_paths:
            content = await self._get_file(path)
            if not content:
                continue
            try:
                notebook = json.loads(content)
            except json.JSONDecodeError:
                continue
            source = "\n".join(
                _cell_source(cell)
                for cell in notebook.get("cells", [])
                if isinstance(cell, dict)
            )
            for module, skill in getattr(SkillRules, "NOTEBOOK_IMPORT_TO_SKILL", {}).items():
                if _matches_import(source, module):
                    index.add(skill, self.repo, round(0.8 * multiplier, 3), module, "notebooks")
            for module, skill in getattr(SkillRules, "NOTEBOOK_IMPORT_TO_LIBRARY", {}).items():
                if _matches_import(source, module):
                    index.add(skill, self.repo, round(0.7 * multiplier, 3), module, "notebooks")

    async def _channel_readme(self, index: SkillIndex, multiplier: float) -> None:
        try:
            content = await _invoke(
                self.gh.get_repo_readme, self.owner, self.repo, self.default_branch
            )
        except Exception:
            return
        if not isinstance(content, str) or len(content) < 20:
            return
        text = content[:8000]
        for pattern, skill, base_weight in getattr(SkillRules, "README_SKILL_PATTERNS", []):
            if re.search(pattern, text, re.IGNORECASE):
                index.add(
                    skill,
                    self.repo,
                    round(base_weight * multiplier * 0.7, 3),
                    pattern,
                    "readme",
                )

    async def _channel_llm_summary(self, index: SkillIndex, multiplier: float) -> None:
        readme = await self._readme_for_llm()
        if not readme:
            return
        generate_fn = self.llm_generate_fn
        if generate_fn is None:
            from app.llm.ollama_client import generate as generate_fn

        prompt = _build_llm_summary_prompt(
            repo_name=self.repo,
            description=str(self.meta.get("description") or ""),
            topics=[str(topic) for topic in self.meta.get("topics") or []],
            readme=readme,
        )
        try:
            raw = await _invoke_kwargs(
                generate_fn,
                prompt=prompt,
                model=self.llm_model,
                base_url=self.llm_base_url,
                timeout=self.llm_timeout,
                temperature=0.1,
            )
        except Exception:
            return

        parsed = _parse_llm_summary_response(str(raw))
        summary = parsed.get("summary")
        if isinstance(summary, str) and summary.strip():
            self.llm_summary = summary.strip()[:500]

        for skill in _known_llm_skills(parsed.get("skills")):
            index.add(
                skill,
                self.repo,
                round(0.8 * multiplier, 3),
                "structured repo summary",
                "llm_summary",
                cap=2.0,
            )

    async def _readme_for_llm(self) -> str | None:
        try:
            content = await _invoke(
                self.gh.get_repo_readme, self.owner, self.repo, self.default_branch
            )
        except Exception:
            return None
        if not isinstance(content, str) or len(content.strip()) < 40:
            return None
        return content[:12000]


def _extract_python_dependencies(path: str, content: str) -> set[str]:
    name = path.rsplit("/", 1)[-1].lower()
    if name == "pyproject.toml":
        return _extract_pyproject_dependencies(content)
    deps: set[str] = set()
    for line in content.splitlines():
        normalized = re.split(r"[<>=\[\](),; ]", line.strip(), maxsplit=1)[0].lower()
        if normalized and not normalized.startswith("#"):
            deps.add(normalized)
    return deps


def _extract_pyproject_dependencies(content: str) -> set[str]:
    deps: set[str] = set()
    try:
        data = tomllib.loads(content)
    except tomllib.TOMLDecodeError:
        return deps
    project_deps = data.get("project", {}).get("dependencies", [])
    if isinstance(project_deps, list):
        deps.update(_dependency_name(value) for value in project_deps)
    poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
    if isinstance(poetry_deps, dict):
        deps.update(str(key).lower() for key in poetry_deps)
    return {dep for dep in deps if dep and dep != "python"}


def _dependency_name(value: Any) -> str:
    return re.split(r"[<>=\[\](),; ]", str(value).strip(), maxsplit=1)[0].lower()


def _cell_source(cell: dict[str, Any]) -> str:
    source = cell.get("source", "")
    if isinstance(source, list):
        return "".join(str(part) for part in source)
    return str(source)


def _matches_import(source: str, module: str) -> bool:
    escaped = re.escape(module)
    pattern = rf"(?:^|\n)\s*(?:import\s+{escaped}\b|from\s+{escaped}\s+import\b)"
    return bool(re.search(pattern, source, re.IGNORECASE))


def _build_llm_summary_prompt(
    *,
    repo_name: str,
    description: str,
    topics: list[str],
    readme: str,
) -> str:
    known_skills = sorted({skill for skills in SkillRules.CATEGORIES.values() for skill in skills})
    return (
        "Analyze this GitHub repository for candidate-profile enrichment.\n"
        "Return only valid JSON with exactly these keys:\n"
        '{"summary": "2-3 sentence repository summary", "skills": ["Known skill"]}\n'
        "Use only skill names from this allowed list. Do not invent skills.\n"
        f"Allowed skills: {', '.join(known_skills)}\n\n"
        f"Repository: {repo_name}\n"
        f"Description: {description}\n"
        f"Topics: {', '.join(topics)}\n\n"
        "README:\n"
        f"{readme[:12000]}"
    )


def _parse_llm_summary_response(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return {}
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {}
    return parsed if isinstance(parsed, dict) else {}


def _known_llm_skills(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    known = {skill.casefold(): skill for skills in SkillRules.CATEGORIES.values() for skill in skills}
    result: list[str] = []
    seen: set[str] = set()
    for item in value:
        skill = known.get(str(item).strip().casefold())
        if skill and skill not in seen:
            seen.add(skill)
            result.append(skill)
    return result
