from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8420
    root_dir: Path | None = None
    api_prefix: str = "/api/v1"
    title: str = "FastJobCrawler API"


def build_server_config(
    *,
    host: str = "127.0.0.1",
    port: int = 8420,
    root_dir: Path | None = None,
) -> ServerConfig:
    return ServerConfig(host=host, port=port, root_dir=root_dir)
