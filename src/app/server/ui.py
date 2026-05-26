from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.server.config import ServerConfig


mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")


def _is_spa_route(path: str) -> bool:
    return "." not in path


def _resolve_ui_file(ui_dist_dir: Path, relative_path: str) -> Path | None:
    candidate = (ui_dist_dir / relative_path).resolve()
    try:
        candidate.relative_to(ui_dist_dir.resolve())
    except ValueError:
        return None

    if candidate.is_file():
        return candidate
    return None


def _media_type_for_ui_file(path: Path) -> str | None:
    media_type, _ = mimetypes.guess_type(str(path))
    return media_type


def configure_ui_routes(app: FastAPI, config: ServerConfig) -> None:
    ui_dist_dir = config.ui_dist_dir
    index_path = ui_dist_dir / "index.html"
    api_prefix = config.api_prefix.lstrip("/")
    demo_path = config.resolved_root_dir / "demo" / "index.html"

    if not index_path.exists():
        return

    if demo_path.exists():
        @app.get("/demo.html", include_in_schema=False)
        async def serve_demo() -> FileResponse:
            return FileResponse(demo_path, media_type="text/html")

    @app.get("/", include_in_schema=False)
    async def serve_ui_index() -> FileResponse:
        return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_ui_asset_or_index(full_path: str) -> FileResponse:
        if full_path == "":
            return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

        if full_path == api_prefix or full_path.startswith(f"{api_prefix}/"):
            raise HTTPException(status_code=404, detail="Not Found")

        if full_path == "ws" or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not Found")

        asset = _resolve_ui_file(ui_dist_dir, full_path)
        if asset is not None:
            return FileResponse(asset, media_type=_media_type_for_ui_file(asset))

        if _is_spa_route(full_path):
            return FileResponse(index_path, media_type=_media_type_for_ui_file(index_path))

        raise HTTPException(status_code=404, detail="Not Found")
