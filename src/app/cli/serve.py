from __future__ import annotations

import argparse

import uvicorn

from app.server import build_server_config, create_app


def handle_serve(args: argparse.Namespace) -> int:
    server_config = build_server_config(
        host=args.host,
        port=args.port,
        root_dir=args.root_dir,
    )
    app = create_app(server_config)
    uvicorn.run(app, host=server_config.host, port=server_config.port)
    return 0
