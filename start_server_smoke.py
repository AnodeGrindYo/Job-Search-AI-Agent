"""Quick local dev server launcher — use the venv Python.

Run with:
    .\.venv\Scripts\python.exe start_server_smoke.py

Or via dev.py (builds UI first):
    .\.venv\Scripts\python.exe dev.py serve
"""

import sys
import os
from pathlib import Path

# Ensure we're running from the venv
venv_python = Path(__file__).parent / ".venv" / "Scripts" / "python.exe"
if venv_python.exists() and Path(sys.executable).resolve() != venv_python.resolve():
    import subprocess
    os.execv(str(venv_python), [str(venv_python)] + sys.argv)

sys.path.insert(0, str(Path(__file__).parent / "src"))
os.environ["FASTJOBCRAWLER_LOCAL_DEV_MODE"] = "1"
os.environ["FASTJOBCRAWLER_DB_PATH"] = str(Path(__file__).parent / "var" / "fastjobcrawler.sqlite3")

from app.server import build_server_config, create_app
import uvicorn

cfg = build_server_config(host="127.0.0.1", port=8420, root_dir=Path(__file__).parent)
app = create_app(cfg)
uvicorn.run(app, host="127.0.0.1", port=8420, log_level="info")
