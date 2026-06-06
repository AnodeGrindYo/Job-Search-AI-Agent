from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


# Demo-only reference: Toulouse metropolitan area localities.
# Not a product default — the active TargetProfile drives location scope.
DEMO_TOULOUSE_GEOGRAPHIES = (
    "Toulouse",
    "Labège",
    "Balma",
    "Blagnac",
    "Colomiers",
    "Ramonville-Saint-Agne",
    "Tournefeuille",
    "Cugnaux",
    "Basso Cambo",
)

# Default is empty — product behavior must derive geographies from the profile.
DEFAULT_PRIMARY_GEOGRAPHIES: tuple[str, ...] = ()


@dataclass(frozen=True)
class PathConfig:
    root_dir: Path
    data_dir: Path
    docs_dir: Path
    tracking_dir: Path


@dataclass(frozen=True)
class DatabaseConfig:
    sqlite_path: Path


@dataclass(frozen=True)
class CrawlerConfig:
    primary_backend: str = "crawl4ai"
    secondary_backend: str | None = "crawlee"


@dataclass(frozen=True)
class ModelConfig:
    primary_model: str = "qwen3.5"
    secondary_model: str = "nemotron-cascade-2-30b-a3b"


@dataclass(frozen=True)
class ScopeConfig:
    broad_inclusion: bool = True
    include_full_remote: bool = True
    primary_geographies: tuple[str, ...] = DEFAULT_PRIMARY_GEOGRAPHIES


@dataclass(frozen=True)
class AppConfig:
    paths: PathConfig
    database: DatabaseConfig
    crawler: CrawlerConfig = field(default_factory=CrawlerConfig)
    llm: ModelConfig = field(default_factory=ModelConfig)
    scope: ScopeConfig = field(default_factory=ScopeConfig)


def resolve_project_root(start: Path | None = None) -> Path:
    if start is not None:
        # Always use the provided start argument as the project root
        return Path(start).resolve()
    return Path(__file__).resolve().parents[3]


def resolve_path(default_path: Path, env_var: str, root_dir: Path) -> Path:
    override = os.environ.get(env_var)
    # Fallback for test environments
    if not override and env_var == "FASTJOBCRAWLER_DB_PATH":
        override = os.environ.get("FASTJOBCRAWLER_SQLITE_PATH")
    if not override:
        return default_path

    candidate = Path(override)
    # If already absolute, do not re-resolve relative to root_dir
    if candidate.is_absolute():
        return candidate.resolve()
    else:
        return (root_dir / candidate).resolve()


def load_config(root_dir: Path | None = None) -> AppConfig:
    project_root = resolve_project_root(root_dir)
    default_data_dir = project_root / "var"
    data_dir = resolve_path(default_data_dir, "FASTJOBCRAWLER_DATA_DIR", project_root)
    sqlite_path = resolve_path(
        data_dir / "fastjobcrawler.sqlite3",
        "FASTJOBCRAWLER_DB_PATH",
        project_root,
    )

    return AppConfig(
        paths=PathConfig(
            root_dir=project_root,
            data_dir=data_dir,
            docs_dir=project_root / "docs",
            tracking_dir=project_root / "tracking",
        ),
        database=DatabaseConfig(sqlite_path=sqlite_path),
    )


def serialize_config(config: AppConfig) -> dict[str, object]:
    return {
        "paths": {
            "root_dir": str(config.paths.root_dir),
            "data_dir": str(config.paths.data_dir),
            "docs_dir": str(config.paths.docs_dir),
            "tracking_dir": str(config.paths.tracking_dir),
        },
        "database": {
            "sqlite_path": str(config.database.sqlite_path),
        },
        "crawler": {
            "primary_backend": config.crawler.primary_backend,
            "secondary_backend": config.crawler.secondary_backend,
        },
        "llm": {
            "primary_model": config.llm.primary_model,
            "secondary_model": config.llm.secondary_model,
        },
        "scope": {
            "broad_inclusion": config.scope.broad_inclusion,
            "include_full_remote": config.scope.include_full_remote,
            "primary_geographies": list(config.scope.primary_geographies),
        },
    }
