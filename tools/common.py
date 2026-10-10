"""Shared JSON and CLI contracts."""

import json
import os
import sys
import tempfile
from pathlib import Path

from tools.config import get_settings, redact


def emit(data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def log(message):
    print(redact(message), file=sys.stderr, flush=True)


def write_json(path, data):
    """Replace complete state atomically, including on Windows."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as stream:
            temp_name = stream.name
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temp_name, path)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def ensure_data():
    settings = get_settings()
    for path in (settings.cache_path, settings.summaries_path):
        if not path.exists():
            write_json(path, {})
    return settings


def run_cli(main):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        return main()
    except (Exception, KeyboardInterrupt) as error:
        message = "Interrupted" if isinstance(error, KeyboardInterrupt) else redact(error)
        log(message)
        emit({"status": "error", "message": message})
        raise SystemExit(1) from None
