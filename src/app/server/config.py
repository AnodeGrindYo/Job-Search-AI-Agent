from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8420
    root_dir: Path | None = None
    api_prefix: str = "/api/v1"
    title: str = "FastJobCrawler API"

    @property
    def resolved_root_dir(self) -> Path:
        return (self.root_dir or REPO_ROOT).resolve()

    @property
    def ui_dist_dir(self) -> Path:
        return self.resolved_root_dir / "ui" / "dist"


def build_server_config(
    *,
    host: str = "127.0.0.1",
    port: int = 8420,
    root_dir: Path | None = None,
) -> ServerConfig:
    return ServerConfig(host=host, port=port, root_dir=root_dir)
