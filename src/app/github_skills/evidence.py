"""Evidence aggregation for GitHub skill extraction."""
from __future__ import annotations

from dataclasses import dataclass
from math import log2


@dataclass(frozen=True)
class Evidence:
    """One weighted proof that a repository demonstrates a skill."""

    skill_name: str
    repo: str
    weight: float
    source: str
    channel: str


class SkillIndex:
    """Deduplicate and aggregate skill evidence across repositories."""

    def __init__(self) -> None:
        self.evidence: dict[str, list[Evidence]] = {}
        self._caps: dict[tuple[str, str], float] = {}
        self._seen: set[tuple[str, str, str, str]] = set()
        self.per_skill_cap: dict[str, float] = {"Jupyter": 2.0}

    def add(
        self,
        skill_name: str,
        repo: str,
        weight: float,
        source: str,
        channel: str,
        *,
        cap: float = 5.0,
    ) -> None:
        key = (skill_name, repo, source, channel)
        if key in self._seen:
            return
        self._seen.add(key)

        effective_cap = min(cap, self.per_skill_cap.get(skill_name, cap))
        cap_key = (skill_name, repo)
        current = self._caps.get(cap_key, 0.0)
        allowed = max(0.0, effective_cap - current)
        if allowed <= 0:
            return

        effective_weight = min(float(weight), allowed)
        if effective_weight <= 0:
            return

        self._caps[cap_key] = current + effective_weight
        self.evidence.setdefault(skill_name, []).append(
            Evidence(
                skill_name=skill_name,
                repo=repo,
                weight=effective_weight,
                source=source,
                channel=channel,
            )
        )

    def merge(self, other: "SkillIndex") -> None:
        for evidences in other.evidence.values():
            for evidence in evidences:
                self.add(
                    evidence.skill_name,
                    evidence.repo,
                    evidence.weight,
                    evidence.source,
                    evidence.channel,
                )

    def aggregate(self) -> list[dict]:
        rows: list[dict] = []
        for skill_name, evidences in self.evidence.items():
            repo_count = len({e.repo for e in evidences})
            raw_score = sum(e.weight for e in evidences)
            score = raw_score * log2(1 + repo_count)
            rows.append(
                {
                    "skill": skill_name,
                    "score": round(score, 3),
                    "repo_count": repo_count,
                    "evidence": [
                        {
                            "repo": e.repo,
                            "weight": round(e.weight, 3),
                            "source": e.source,
                            "channel": e.channel,
                        }
                        for e in evidences
                    ],
                }
            )
        rows.sort(key=lambda row: (-row["score"], -row["repo_count"], row["skill"].lower()))
        return rows

