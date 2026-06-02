"""User profile persistence scoped by owner user_id."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any


@dataclass
class UserProfileRecord:
    id: int = 1
    user_id: int = 1
    onsite_zones: list[str] = field(default_factory=list)
    remote_level: str = "any"  # 'none' | 'partial' | 'full' | 'worldwide' | 'any'
    min_salary: float | None = None
    max_salary: float | None = None
    salary_currency: str = "EUR"
    skills_required: list[str] = field(default_factory=list)
    skills_nice_to_have: list[str] = field(default_factory=list)
    blacklisted_companies: list[str] = field(default_factory=list)
    blacklisted_sectors: list[str] = field(default_factory=list)
    blacklisted_keywords: list[str] = field(default_factory=list)
    portfolio_url: str | None = None
    linkedin_url: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    github_username: str | None = None
    github_token: str | None = None


def _loads_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _dumps_list(items: list[str]) -> str | None:
    if not items:
        return None
    return json.dumps(items, ensure_ascii=False)


def _row_to_record(row: tuple[Any, ...]) -> UserProfileRecord:
    return UserProfileRecord(
        id=row[0],
        onsite_zones=_loads_list(row[1]),
        remote_level=row[2] or "any",
        min_salary=row[3],
        max_salary=row[4],
        salary_currency=row[5] or "EUR",
        skills_required=_loads_list(row[6]),
        skills_nice_to_have=_loads_list(row[7]),
        blacklisted_companies=_loads_list(row[8]),
        blacklisted_sectors=_loads_list(row[9]),
        blacklisted_keywords=_loads_list(row[10]),
        portfolio_url=row[11],
        linkedin_url=row[12],
        first_name=row[13],
        last_name=row[14],
        email=row[15],
        phone=row[16],
        address=row[17],
        github_username=row[18],
        github_token=row[19],
        user_id=row[20],
    )


def _ensure_owner_column(connection: sqlite3.Connection) -> None:
    """Upgrade small legacy/local user_profile tables that skipped bootstrap."""
    columns = {
        str(column[1])
        for column in connection.execute("PRAGMA table_info(user_profile);").fetchall()
    }
    if "user_id" not in columns:
        connection.execute("ALTER TABLE user_profile ADD COLUMN user_id INTEGER;")
        connection.execute("UPDATE user_profile SET user_id = 1 WHERE user_id IS NULL;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profile_user_id ON user_profile(user_id);"
    )


def get_profile(connection: sqlite3.Connection, *, user_id: int = 1) -> UserProfileRecord | None:
    """Return the user profile for user_id, or None if not yet configured."""
    _ensure_owner_column(connection)
    row = connection.execute(
        """
        SELECT id, onsite_zones, remote_level, min_salary, max_salary,
               salary_currency, skills_required, skills_nice_to_have,
               blacklisted_companies, blacklisted_sectors, blacklisted_keywords,
               portfolio_url, linkedin_url,
               first_name, last_name, email, phone, address,
               github_username, github_token, user_id
        FROM user_profile WHERE user_id = ?;
        """,
        (user_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_record(row)


def upsert_profile(
    connection: sqlite3.Connection,
    *,
    onsite_zones: list[str] | None = None,
    remote_level: str | None = None,
    min_salary: float | None = None,
    max_salary: float | None = None,
    salary_currency: str | None = None,
    skills_required: list[str] | None = None,
    skills_nice_to_have: list[str] | None = None,
    blacklisted_companies: list[str] | None = None,
    blacklisted_sectors: list[str] | None = None,
    blacklisted_keywords: list[str] | None = None,
    portfolio_url: str | None = None,
    linkedin_url: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    address: str | None = None,
    github_username: str | None = None,
    github_token: str | None = None,
    user_id: int = 1,
) -> UserProfileRecord:
    """Create or replace the user profile for user_id.

    The default owner remains user_id=1 for legacy local CLI/internal callers.
    API routes must pass the authenticated user's id explicitly.
    """
    _ensure_owner_column(connection)
    existing = get_profile(connection, user_id=user_id)

    # Merge with existing values so a partial PUT preserves unspecified fields.
    current = existing or UserProfileRecord(user_id=user_id)

    new = UserProfileRecord(
        id=current.id,
        user_id=user_id,
        onsite_zones=onsite_zones if onsite_zones is not None else current.onsite_zones,
        remote_level=remote_level if remote_level is not None else current.remote_level,
        min_salary=min_salary if min_salary is not None else current.min_salary,
        max_salary=max_salary if max_salary is not None else current.max_salary,
        salary_currency=salary_currency if salary_currency is not None else current.salary_currency,
        skills_required=skills_required if skills_required is not None else current.skills_required,
        skills_nice_to_have=skills_nice_to_have if skills_nice_to_have is not None else current.skills_nice_to_have,
        blacklisted_companies=blacklisted_companies if blacklisted_companies is not None else current.blacklisted_companies,
        blacklisted_sectors=blacklisted_sectors if blacklisted_sectors is not None else current.blacklisted_sectors,
        blacklisted_keywords=blacklisted_keywords if blacklisted_keywords is not None else current.blacklisted_keywords,
        portfolio_url=portfolio_url if portfolio_url is not None else current.portfolio_url,
        linkedin_url=linkedin_url if linkedin_url is not None else current.linkedin_url,
        first_name=first_name if first_name is not None else current.first_name,
        last_name=last_name if last_name is not None else current.last_name,
        email=email if email is not None else current.email,
        phone=phone if phone is not None else current.phone,
        address=address if address is not None else current.address,
        github_username=github_username if github_username is not None else current.github_username,
        github_token=github_token if github_token is not None else current.github_token,
    )

    connection.execute(
        """
        INSERT INTO user_profile (
            user_id, onsite_zones, remote_level, min_salary, max_salary,
            salary_currency, skills_required, skills_nice_to_have,
            blacklisted_companies, blacklisted_sectors, blacklisted_keywords,
            portfolio_url, linkedin_url, first_name, last_name, email, phone, address,
            github_username, github_token,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            onsite_zones = excluded.onsite_zones,
            remote_level = excluded.remote_level,
            min_salary = excluded.min_salary,
            max_salary = excluded.max_salary,
            salary_currency = excluded.salary_currency,
            skills_required = excluded.skills_required,
            skills_nice_to_have = excluded.skills_nice_to_have,
            blacklisted_companies = excluded.blacklisted_companies,
            blacklisted_sectors = excluded.blacklisted_sectors,
            blacklisted_keywords = excluded.blacklisted_keywords,
            portfolio_url = excluded.portfolio_url,
            linkedin_url = excluded.linkedin_url,
            first_name = excluded.first_name,
            last_name = excluded.last_name,
            email = excluded.email,
            phone = excluded.phone,
            address = excluded.address,
            github_username = excluded.github_username,
            github_token = excluded.github_token,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            new.user_id,
            _dumps_list(new.onsite_zones),
            new.remote_level,
            new.min_salary,
            new.max_salary,
            new.salary_currency,
            _dumps_list(new.skills_required),
            _dumps_list(new.skills_nice_to_have),
            _dumps_list(new.blacklisted_companies),
            _dumps_list(new.blacklisted_sectors),
            _dumps_list(new.blacklisted_keywords),
            new.portfolio_url,
            new.linkedin_url,
            new.first_name,
            new.last_name,
            new.email,
            new.phone,
            new.address,
            new.github_username,
            new.github_token,
        ),
    )
    connection.commit()
    return get_profile(connection, user_id=user_id) or new
