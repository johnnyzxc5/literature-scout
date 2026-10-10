"""Read-only NotebookLM consultation using the user's own authenticated session."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.common import emit, run_cli
from tools.config import get_settings, notebook_client


async def accion_list_async():
    path = get_settings().summaries_path
    summaries = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    async with notebook_client() as client:
        notebooks = await client.notebooks.list()
    return {
        "notebooks": [
            {"id": notebook.id, "title": notebook.title, "summary": summaries.get(notebook.id, "")}
            for notebook in notebooks
        ]
    }


async def accion_ask_async(notebook_id, question):
    async with notebook_client() as client:
        answer = await client.chat.ask(notebook_id, question)
        return getattr(answer, "answer", getattr(answer, "text", str(answer)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=["list", "ask"], required=True)
    parser.add_argument("--notebook_id")
    parser.add_argument("--question")
    args = parser.parse_args()
    if args.action == "list":
        emit(asyncio.run(accion_list_async()))
    else:
        if not args.notebook_id or not args.question:
            parser.error("ask requires --notebook_id and --question")
        emit({"status": "success", "answer": asyncio.run(accion_ask_async(args.notebook_id, args.question))})


if __name__ == "__main__":
    run_cli(main)
