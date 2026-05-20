"""
serve_api.py — Start the FastJobCrawler API server.

Usage (from repo root):
    python serve_api.py
    python serve_api.py --host 0.0.0.0 --port 8420
    python serve_api.py --root-dir /path/to/data

Options:
    --host HOST         Host interface to bind (default: 127.0.0.1)
    --port PORT         Port to bind (default: 8420)
    --root-dir DIR      Override runtime root directory

The API will be available at http://HOST:PORT/api/v1
Interactive docs at   http://HOST:PORT/docs
"""
from __future__ import annotations

import sys

import dev

if __name__ == "__main__":
    raise SystemExit(dev.main(["serve"] + sys.argv[1:]))
