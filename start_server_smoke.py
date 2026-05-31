import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
os.environ["FASTJOBCRAWLER_LOCAL_DEV_MODE"] = "1"
os.environ["FASTJOBCRAWLER_DB_PATH"] = str(Path(__file__).parent / "var" / "fastjobcrawler.sqlite3")

from app.server import build_server_config, create_app
import uvicorn

cfg = build_server_config(host="127.0.0.1", port=8420, root_dir=Path(__file__).parent)
app = create_app(cfg)
uvicorn.run(app, host="127.0.0.1", port=8420, log_level="warning")
