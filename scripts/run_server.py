"""Safe Uvicorn runner for Twiggy Genie backend (non-reload default, restricted dev reload)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402

RELOAD_DIRS = [str(PROJECT_ROOT / "app")]
RELOAD_EXCLUDES = [
    ".venv",
    ".venv/*",
    "*/.venv/*",
    "__pycache__",
    "__pycache__/*",
    "*/__pycache__/*",
    "*.py[cod]",
    ".git",
    ".git/*",
    ".pytest_cache",
    ".pytest_cache/*",
    "*.db",
    "*.sqlite",
    "*.sqlite3",
    "*.log",
    "logs",
    "logs/*",
    "dataset",
    "dataset/*",
]


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Run Twiggy Genie FastAPI backend.")
    parser.add_argument("--host", default=settings.api_host, help="Bind host.")
    parser.add_argument("--port", type=int, default=settings.api_port, help="Bind port.")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable development auto-reload restricted strictly to the app/ directory.",
    )
    args = parser.parse_args()

    kwargs: dict[str, object] = {
        "host": args.host,
        "port": args.port,
        "log_level": settings.log_level.lower(),
        "reload": args.reload,
    }
    if args.reload:
        kwargs["reload_dirs"] = RELOAD_DIRS
        kwargs["reload_excludes"] = RELOAD_EXCLUDES

    uvicorn.run("app.main:app", **kwargs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
