"""CLI handlers for the github-skills command group."""
from __future__ import annotations

import json
import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.config import DEFAULT_MAX_REPOS


def handle_github_skills_extract(args) -> int:
    """Extract GitHub skills for a user and persist to the local DB."""
    from app.github_skills.miner import PortfolioMiner
    from app.qualification.profile import get_profile
    from app.security.secrets import get_user_secret, load_or_create_local_secret_key

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        username = getattr(args, "username", None)
        if not username:
            profile = get_profile(connection)
            username = profile.github_username if profile else None
        if not username:
            print(
                json.dumps({"error": "No username provided and no github_username in profile. "
                            "Use --username or run github-skills sync-profile first."}),
                file=sys.stderr,
            )
            return 2

        max_repos = getattr(args, "max_repos", DEFAULT_MAX_REPOS) or DEFAULT_MAX_REPOS

        token = get_user_secret(
            connection,
            user_id=1,
            secret_name="github_token",
            key=load_or_create_local_secret_key(config.paths.root_dir),
        ) or ""

        miner = PortfolioMiner(username=username, token=token, max_repos=max_repos)
        result = miner.run_sync(connection=connection)

        print(json.dumps({
            "username": result["username"],
            "repo_count": result["repo_count"],
            "skill_count": result["skill_count"],
        }, ensure_ascii=False))
        return 0
    finally:
        connection.close()


def handle_github_skills_show(args) -> int:
    """Display extracted GitHub skills from the local DB."""
    from app.github_skills.persistence import get_github_skills

    fmt = getattr(args, "format", "table") or "table"

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        skills = get_github_skills(connection)
        if not skills:
            print(json.dumps({"skills": [], "count": 0}, ensure_ascii=False))
            return 0

        if fmt == "json":
            print(json.dumps({"skills": skills, "count": len(skills)}, ensure_ascii=False))
        else:
            # table format
            header = f"{'#':<4} {'Skill':<30} {'Score':>7} {'Repos':>6} {'Category':<20}"
            print(header)
            print("-" * len(header))
            for i, skill in enumerate(skills, 1):
                print(
                    f"{i:<4} {(skill['skill'] or ''):<30} "
                    f"{skill['score']:>7.3f} {skill['repo_count']:>6} "
                    f"{(skill['category'] or ''):<20}"
                )
        return 0
    finally:
        connection.close()


def handle_github_skills_sync_profile(args) -> int:
    """Sync github_username from config / env into user_profile."""
    import os
    from app.qualification.profile import get_profile, upsert_profile

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        # Resolve username: CLI arg first, then env var, then existing profile
        username = getattr(args, "username", None)
        if not username:
            username = os.environ.get("GITHUB_USERNAME") or os.environ.get("FASTJOBCRAWLER_GITHUB_USERNAME")
        if not username:
            profile = get_profile(connection)
            username = profile.github_username if profile else None

        if not username:
            print(
                json.dumps({"error": "No github_username available. "
                            "Use --username, or set GITHUB_USERNAME env var."}),
                file=sys.stderr,
            )
            return 2

        upsert_profile(connection, github_username=username)
        profile = get_profile(connection)
        print(json.dumps({
            "github_username": profile.github_username if profile else username,
            "synced": True,
        }, ensure_ascii=False))
        return 0
    finally:
        connection.close()
