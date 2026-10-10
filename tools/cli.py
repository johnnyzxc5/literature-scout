"""Installed entry point for Literature Scout."""

import argparse
import importlib
import importlib.util
import os
import sys
from pathlib import Path

COMMANDS = {
    "run": "research_pipeline",
    "scout": "tool_scout",
    "aduana": "tool_aduana",
    "judge": "tool_judge",
    "zotero": "tool_zotero",
    "workspace": "tool_workspace",
    "oracle": "tool_oracle",
    "ingest": "tool_ingest",
}


def initialize():
    from tools.common import emit, ensure_data
    from tools.config import DEFAULT_ENV

    path = Path(os.environ.get("LITERATURE_SCOUT_ENV_FILE", ".env")).expanduser()
    created = False
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(DEFAULT_ENV)
        try:
            path.chmod(0o600)
        except OSError:
            pass
        created = True
    settings = ensure_data()
    emit(
        {
            "status": "success",
            "env_file": str(path.resolve()),
            "env_created": created,
            "data_dir": str(settings.data_dir),
            "next": "Fill your own .env, then run lit-scout doctor --online",
        }
    )


def doctor(argv):
    from tools.common import emit
    from tools.config import get_settings

    parser = argparse.ArgumentParser(description="Check setup without displaying credential values")
    parser.add_argument(
        "--online", action="store_true", help="Check Ollama connectivity/model without inference"
    )
    args = parser.parse_args(argv)
    settings = get_settings()
    checks = {
        "openalex_key_configured": bool(settings.openalex_key),
        "semantic_scholar_key_configured": bool(settings.semantic_key),
        "zotero_configured": bool(settings.zotero_key and settings.zotero_library_id),
        "scimago_csv_exists": bool(settings.scimago_csv and Path(settings.scimago_csv).is_file()),
        "notebooklm_installed": importlib.util.find_spec("notebooklm") is not None,
        "mcp_installed": importlib.util.find_spec("mcp") is not None,
        "ollama_model": settings.ollama_model,
    }
    ready = bool(settings.openalex_key)
    if args.online:
        import ollama

        try:
            client = ollama.Client(host=settings.ollama_host, timeout=5)
            client.show(settings.ollama_model)
            checks["ollama_model_available"] = True
        except Exception:
            checks["ollama_model_available"] = False
            ready = False
    else:
        checks["ollama_model_available"] = "not checked; use --online"
    emit(
        {
            "status": "ready" if ready and args.online else "configuration_check",
            "live_search_ready": ready if args.online else None,
            "checks": checks,
            "hint": "Demo works without keys. Live runs require OpenAlex and a downloaded Ollama model.",
        }
    )
    if args.online and not ready:
        raise SystemExit(1)


def demo():
    from tools.common import emit, write_json
    from tools.tool_workspace import setup_workspace

    workspace = setup_workspace("Demo", "Synthetic literature")
    directory = Path(workspace["workspace_dir"])
    candidates = [
        {
            "id": "demo:1",
            "titulo": "Synthetic example: structure-preserving control",
            "autores": ["Example Researcher"],
            "anio": 2026,
            "doi": "",
            "abstract": "Synthetic fixture illustrating the output format. This is not a publication.",
            "citas": 0,
            "tipo_doc": "article",
            "fuente_nombre": "Example Journal",
            "issns": [],
            "prioridad": "HIGH PRIORITY",
            "motivo_juez": "Simulated decision for installation verification.",
            "critica_auditor": "Simulated audit; no model inference was performed.",
        }
    ]
    for name in ("scout_candidatos.json", "aduana_aprobados.json", "judge_final.json"):
        write_json(directory / name, candidates)
    dossier = directory / "dossier_investigacion.md"
    dossier.write_text(
        "# Literature Scout demo\n\nSynthetic data. No API requests, model inference or account access.\n\n"
        "## Accepted example\n\nStructure-preserving control — simulated screening decision.\n",
        encoding="utf-8",
    )
    result = {
        "status": "success",
        "demo": True,
        "synthetic_data": True,
        "total_papers_saved": 1,
        "workspace_dir": str(directory),
        "zotero": {"status": "skipped"},
    }
    write_json(directory / "run_summary.json", result)
    emit(result)


def _main():
    parser = argparse.ArgumentParser(
        prog="lit-scout",
        description="Academic discovery, local screening and optional Zotero/NotebookLM tools",
    )
    parser.add_argument("--env-file", help="Path to your private .env")
    parser.add_argument("--data-dir", help="Private output directory")
    parser.add_argument("command", choices=["init", "doctor", "demo", *COMMANDS, "mcp"])
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    remaining = args.arguments
    if args.env_file:
        os.environ["LITERATURE_SCOUT_ENV_FILE"] = str(Path(args.env_file).expanduser().resolve())
    if args.data_dir:
        os.environ["LITERATURE_SCOUT_DATA_DIR"] = str(Path(args.data_dir).expanduser().resolve())
    from tools.common import run_cli

    def dispatch():
        if args.command == "init":
            if remaining:
                parser.error("init does not accept extra arguments")
            initialize()
        elif args.command == "doctor":
            doctor(remaining)
        elif args.command == "demo":
            if remaining:
                parser.error("demo does not accept extra arguments")
            demo()
        elif args.command == "mcp":
            sys.argv = ["lit-scout mcp", *remaining]
            importlib.import_module("mcp_academic_server.server").main()
        else:
            sys.argv = ["lit-scout " + args.command, *remaining]
            importlib.import_module("tools." + COMMANDS[args.command]).main()

    run_cli(dispatch)


def main():
    _main()


if __name__ == "__main__":
    main()
