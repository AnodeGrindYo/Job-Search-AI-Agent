"""Portfolio-level orchestration for GitHub skill extraction."""
from __future__ import annotations

import asyncio
import json
import sqlite3
from typing import Any

from app.github_skills.analyzer import RepoAnalyzer, category_for_skill
from app.github_skills.config import DEFAULT_MAX_REPOS
from app.github_skills.evidence import SkillIndex
from app.github_skills.github_http import GitHubHTTP
from app.github_skills.persistence import upsert_github_repos, upsert_github_skills


class PortfolioMiner:
    """Extract skills from a GitHub portfolio and optionally persist them."""

    def __init__(
        self,
        username: str,
        token: str = "",
        *,
        max_repos: int = DEFAULT_MAX_REPOS,
        github_client: GitHubHTTP | None = None,
        concurrency: int = 6,
        use_llm: bool = False,
        llm_generate_fn: Any | None = None,
        llm_model: str = "qwen3:latest",
        llm_base_url: str = "http://localhost:11434",
        llm_timeout: int = 10,
    ) -> None:
        self.username = username
        self.token = token
        self.max_repos = max_repos
        self.gh = github_client or GitHubHTTP(username, token)
        self.concurrency = concurrency
        self.use_llm = use_llm
        self.llm_generate_fn = llm_generate_fn
        self.llm_model = llm_model
        self.llm_base_url = llm_base_url
        self.llm_timeout = llm_timeout

    async def run(
        self,
        connection: sqlite3.Connection | None = None,
        *,
        user_id: int = 1,
    ) -> dict[str, Any]:
        repos = self._filter_repos(self.gh.get_repos(max_repos=self.max_repos))
        global_index = SkillIndex()
        repo_rows: list[dict] = []
        semaphore = asyncio.Semaphore(self.concurrency)

        async def analyze_repo(repo_meta: dict[str, Any]) -> None:
            async with semaphore:
                owner = repo_meta.get("owner", {}).get("login") or self.username
                analyzer = RepoAnalyzer(
                    self.gh,
                    str(owner),
                    repo_meta,
                    use_llm=self.use_llm,
                    llm_generate_fn=self.llm_generate_fn,
                    llm_model=self.llm_model,
                    llm_base_url=self.llm_base_url,
                    llm_timeout=self.llm_timeout,
                )
                local_index = await analyzer.analyze()
                global_index.merge(local_index)
                repo_rows.append(
                    self._repo_row(repo_meta, local_index, summary=analyzer.llm_summary)
                )

        await asyncio.gather(*(analyze_repo(repo) for repo in repos))

        skill_rows = self._skill_rows(global_index)
        result = {
            "username": self.username,
            "repo_count": len(repo_rows),
            "skill_count": len(skill_rows),
            "skills": skill_rows,
            "repos": repo_rows,
        }

        if connection is not None:
            upsert_github_skills(connection, skill_rows, user_id=user_id)
            upsert_github_repos(connection, repo_rows, user_id=user_id)

        return result

    def run_sync(
        self,
        connection: sqlite3.Connection | None = None,
        *,
        user_id: int = 1,
    ) -> dict[str, Any]:
        return asyncio.run(self.run(connection, user_id=user_id))

    def _filter_repos(self, repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
        filtered = [
            repo
            for repo in repos
            if not repo.get("archived") and (not repo.get("fork") or repo.get("permissions"))
        ]
        return filtered[: self.max_repos]

    def _skill_rows(self, index: SkillIndex) -> list[dict]:
        rows: list[dict] = []
        for row in index.aggregate():
            rows.append(
                {
                    "skill": row["skill"],
                    "score": row["score"],
                    "repo_count": row["repo_count"],
                    "evidence_json": json.dumps(row["evidence"], ensure_ascii=False),
                    "category": category_for_skill(row["skill"]),
                }
            )
        return rows

    def _repo_row(
        self,
        repo_meta: dict[str, Any],
        index: SkillIndex,
        *,
        summary: str | None = None,
    ) -> dict:
        owner = repo_meta.get("owner", {}).get("login") or self.username
        repo_name = str(repo_meta["name"])
        languages = self._safe_languages(str(owner), repo_name)
        topics = repo_meta.get("topics") or []
        skills = [row["skill"] for row in index.aggregate()]
        return {
            "repo_name": repo_name,
            "full_name": repo_meta.get("full_name") or f"{owner}/{repo_name}",
            "description": repo_meta.get("description"),
            "stars": int(repo_meta.get("stargazers_count") or 0),
            "forks": int(repo_meta.get("forks_count") or 0),
            "languages_json": json.dumps(languages, ensure_ascii=False, sort_keys=True),
            "topics_json": json.dumps(topics, ensure_ascii=False),
            "skills_json": json.dumps(skills, ensure_ascii=False),
            "summary": summary,
            "last_pushed_at": repo_meta.get("pushed_at"),
            "is_fork": int(bool(repo_meta.get("fork"))),
        }

    def _safe_languages(self, owner: str, repo_name: str) -> dict[str, int]:
        try:
            return self.gh.get_repo_languages(owner, repo_name)
        except Exception:
            return {}
