"""Persistence layer for GitHub skill extraction results.

Tables: github_skills, github_repos
"""
from __future__ import annotations

import sqlite3


def upsert_github_skills(
    connection: sqlite3.Connection,
    skills: list[dict],
) -> None:
    """Insert or update rows in github_skills.

    Each dict must contain at minimum: skill (str), score (float).
    Optional keys: repo_count (int), evidence_json (str|None),
    category (str|None).
    """
    for skill in skills:
        connection.execute(
            """
            INSERT INTO github_skills (skill, score, repo_count, evidence_json, category, updated_at)
            VALUES (:skill, :score, :repo_count, :evidence_json, :category, CURRENT_TIMESTAMP)
            ON CONFLICT(skill) DO UPDATE SET
                score = excluded.score,
                repo_count = excluded.repo_count,
                evidence_json = excluded.evidence_json,
                category = excluded.category,
                updated_at = CURRENT_TIMESTAMP;
            """,
            {
                "skill": skill["skill"],
                "score": skill["score"],
                "repo_count": skill.get("repo_count", 0),
                "evidence_json": skill.get("evidence_json"),
                "category": skill.get("category"),
            },
        )
    connection.commit()


def get_github_skills(connection: sqlite3.Connection) -> list[dict]:
    """Return all rows from github_skills ordered by score descending."""
    rows = connection.execute(
        """
        SELECT id, skill, score, repo_count, evidence_json, category,
               extracted_at, updated_at
        FROM github_skills
        ORDER BY score DESC;
        """
    ).fetchall()
    return [
        {
            "id": row[0],
            "skill": row[1],
            "score": row[2],
            "repo_count": row[3],
            "evidence_json": row[4],
            "category": row[5],
            "extracted_at": row[6],
            "updated_at": row[7],
        }
        for row in rows
    ]


def upsert_github_repos(
    connection: sqlite3.Connection,
    repos: list[dict],
) -> None:
    """Insert or update rows in github_repos.

    Each dict must contain at minimum: repo_name (str).
    Optional keys: full_name, description, stars, forks, languages_json,
    topics_json, skills_json, summary, last_pushed_at, is_fork.
    """
    for repo in repos:
        connection.execute(
            """
            INSERT INTO github_repos (
                repo_name, full_name, description, stars, forks,
                languages_json, topics_json, skills_json, summary,
                last_pushed_at, is_fork
            ) VALUES (
                :repo_name, :full_name, :description, :stars, :forks,
                :languages_json, :topics_json, :skills_json, :summary,
                :last_pushed_at, :is_fork
            )
            ON CONFLICT(repo_name) DO UPDATE SET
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
                "repo_name": repo["repo_name"],
                "full_name": repo.get("full_name"),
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


def get_github_repos(connection: sqlite3.Connection) -> list[dict]:
    """Return all rows from github_repos ordered by stars descending."""
    rows = connection.execute(
        """
        SELECT id, repo_name, full_name, description, stars, forks,
               languages_json, topics_json, skills_json, summary,
               last_pushed_at, is_fork, analyzed_at
        FROM github_repos
        ORDER BY stars DESC;
        """
    ).fetchall()
    return [
        {
            "id": row[0],
            "repo_name": row[1],
            "full_name": row[2],
            "description": row[3],
            "stars": row[4],
            "forks": row[5],
            "languages_json": row[6],
            "topics_json": row[7],
            "skills_json": row[8],
            "summary": row[9],
            "last_pushed_at": row[10],
            "is_fork": bool(row[11]),
            "analyzed_at": row[12],
        }
        for row in rows
    ]


def get_github_extraction_status(connection: sqlite3.Connection) -> dict:
    """Return a summary dict with last_run, skill_count, repo_count."""
    skill_row = connection.execute(
        "SELECT COUNT(*), MAX(updated_at) FROM github_skills;"
    ).fetchone()
    repo_row = connection.execute(
        "SELECT COUNT(*) FROM github_repos;"
    ).fetchone()

    skill_count = skill_row[0] if skill_row else 0
    last_run = skill_row[1] if skill_row else None
    repo_count = repo_row[0] if repo_row else 0

    return {
        "last_run": last_run,
        "skill_count": skill_count,
        "repo_count": repo_count,
    }
