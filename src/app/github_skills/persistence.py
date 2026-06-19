"""Persistence layer for GitHub skill extraction results.

Tables: github_skills, github_repos
"""
from __future__ import annotations

import sqlite3


def upsert_github_skills(
    connection: sqlite3.Connection,
    skills: list[dict],
    *,
    user_id: int = 1,
) -> None:
    """Insert or update rows in github_skills.

    Each dict must contain at minimum: skill (str), score (float).
    Optional keys: repo_count (int), evidence_json (str|None),
    category (str|None).
    """
    for skill in skills:
        connection.execute(
            """
            INSERT INTO github_skills (
                user_id, skill, score, repo_count, evidence_json, category, updated_at
            )
            VALUES (
                :user_id, :skill, :score, :repo_count, :evidence_json,
                :category, CURRENT_TIMESTAMP
            )
            ON CONFLICT(user_id, skill) DO UPDATE SET
                score = excluded.score,
                repo_count = excluded.repo_count,
                evidence_json = excluded.evidence_json,
                category = excluded.category,
                updated_at = CURRENT_TIMESTAMP;
            """,
            {
                "user_id": user_id,
                "skill": skill["skill"],
                "score": skill["score"],
                "repo_count": skill.get("repo_count", 0),
                "evidence_json": skill.get("evidence_json"),
                "category": skill.get("category"),
            },
        )
    connection.commit()


def get_github_skills(connection: sqlite3.Connection, *, user_id: int = 1) -> list[dict]:
    """Return rows from github_skills for one user ordered by score descending."""
    rows = connection.execute(
        """
        SELECT id, user_id, skill, score, repo_count, evidence_json, category,
               extracted_at, updated_at
        FROM github_skills
        WHERE user_id = ?
        ORDER BY score DESC;
        """,
        (user_id,),
    ).fetchall()
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "skill": row[2],
            "score": row[3],
            "repo_count": row[4],
            "evidence_json": row[5],
            "category": row[6],
            "extracted_at": row[7],
            "updated_at": row[8],
        }
        for row in rows
    ]


def upsert_github_repos(
    connection: sqlite3.Connection,
    repos: list[dict],
    *,
    user_id: int = 1,
) -> None:
    """Insert or update rows in github_repos.

    Each dict must contain at minimum: repo_name (str).
    Optional keys: full_name, description, stars, forks, languages_json,
    topics_json, skills_json, summary, last_pushed_at, is_fork.
    """
    for repo in repos:
        full_name = repo.get("full_name") or repo["repo_name"]
        connection.execute(
            """
            INSERT INTO github_repos (
                user_id, repo_name, full_name, description, stars, forks,
                languages_json, topics_json, skills_json, summary,
                last_pushed_at, is_fork
            ) VALUES (
                :user_id, :repo_name, :full_name, :description, :stars, :forks,
                :languages_json, :topics_json, :skills_json, :summary,
                :last_pushed_at, :is_fork
            )
            ON CONFLICT(user_id, full_name) DO UPDATE SET
                repo_name = excluded.repo_name,
                full_name = excluded.full_name,
                description = excluded.description,
                stars = excluded.stars,
                forks = excluded.forks,
                languages_json = excluded.languages_json,
                topics_json = excluded.topics_json,
                skills_json = excluded.skills_json,
                summary = excluded.summary,
                last_pushed_at = excluded.last_pushed_at,
                is_fork = excluded.is_fork,
                analyzed_at = CURRENT_TIMESTAMP;
            """,
            {
                "user_id": user_id,
                "repo_name": repo["repo_name"],
                "full_name": full_name,
                "description": repo.get("description"),
                "stars": repo.get("stars", 0),
                "forks": repo.get("forks", 0),
                "languages_json": repo.get("languages_json"),
                "topics_json": repo.get("topics_json"),
                "skills_json": repo.get("skills_json"),
                "summary": repo.get("summary"),
                "last_pushed_at": repo.get("last_pushed_at"),
                "is_fork": int(repo.get("is_fork", 0)),
            },
        )
    connection.commit()


def get_github_repos(connection: sqlite3.Connection, *, user_id: int = 1) -> list[dict]:
    """Return rows from github_repos for one user ordered by stars descending."""
    rows = connection.execute(
        """
        SELECT id, user_id, repo_name, full_name, description, stars, forks,
               languages_json, topics_json, skills_json, summary,
               last_pushed_at, is_fork, analyzed_at
        FROM github_repos
        WHERE user_id = ?
        ORDER BY stars DESC;
        """,
        (user_id,),
    ).fetchall()
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "repo_name": row[2],
            "full_name": row[3],
            "description": row[4],
            "stars": row[5],
            "forks": row[6],
            "languages_json": row[7],
            "topics_json": row[8],
            "skills_json": row[9],
            "summary": row[10],
            "last_pushed_at": row[11],
            "is_fork": bool(row[12]),
            "analyzed_at": row[13],
        }
        for row in rows
    ]


def get_github_extraction_status(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
) -> dict:
    """Return a per-user summary dict with last_run, skill_count, repo_count."""
    skill_row = connection.execute(
        "SELECT COUNT(*), MAX(updated_at) FROM github_skills WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    repo_row = connection.execute(
        "SELECT COUNT(*) FROM github_repos WHERE user_id = ?;",
        (user_id,),
    ).fetchone()

    skill_count = skill_row[0] if skill_row else 0
    last_run = skill_row[1] if skill_row else None
    repo_count = repo_row[0] if repo_row else 0

    return {
        "last_run": last_run,
        "skill_count": skill_count,
        "repo_count": repo_count,
    }
