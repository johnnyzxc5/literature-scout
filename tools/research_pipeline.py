"""Discover, screen and optionally export academic literature."""

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.common import emit, ensure_data, log, run_cli, write_json
from tools.config import get_settings
from tools.tool_workspace import setup_workspace


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def run_step(command, name):
    log(f"Starting {name}")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    result = subprocess.run(
        command, stdout=subprocess.PIPE, stderr=sys.stderr, text=True, encoding="utf-8", env=env, check=False
    )
    try:
        output = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"{name} returned invalid JSON (exit {result.returncode})") from None
    if result.returncode:
        detail = output.get("message", "stage failed") if isinstance(output, dict) else "stage failed"
        raise RuntimeError(f"{name} failed: {detail}")
    return output


def run_pipeline(args):
    settings = ensure_data()
    if not settings.openalex_key:
        raise ValueError("Set OPENALEX_API_KEY in your .env before running a live search")
    if args.start_year > args.end_year or args.min_citations < 0:
        raise ValueError("Invalid year range or negative citation threshold")
    if args.scimago_csv_path and not Path(args.scimago_csv_path).is_file():
        raise ValueError("SCImago CSV not found; supply your own file or leave the option empty")
    if args.zotero and (not settings.zotero_library_id or not settings.zotero_key):
        raise ValueError("--zotero requires ZOTERO_LIBRARY_ID and ZOTERO_API_KEY")
    # Fail before creating remote collections or recording screening decisions.
    from tools.llm import warm_model

    warm_model(args.model)
    workspace = setup_workspace(args.project, args.search)
    directory = Path(workspace["workspace_dir"])
    cache = str(Path(args.aduana_global_path).expanduser().resolve())
    if not Path(cache).exists():
        write_json(cache, {})
    module_root = Path(__file__).resolve().parent

    def stage(tool, name, flags, output_file):
        command = [sys.executable, str(module_root / tool)]
        for key, value in flags.items():
            command.extend(["--" + key, str(value)])
        output = run_step(command, name)
        if not isinstance(output, list) or any(not isinstance(paper, dict) for paper in output):
            raise RuntimeError(f"{name} must return a JSON list of papers")
        write_json(directory / output_file, output)
        log(f"{name}: {len(output)} candidates")
        return output

    common = {"workspace_dir": str(directory), "aduana_global_path": cache}
    candidates = stage(
        "tool_scout.py",
        "Scout",
        {
            **common,
            "query": args.query,
            "start_year": args.start_year,
            "end_year": args.end_year,
            "min_citations": args.min_citations,
            "doc_type": args.doc_type,
            "mode": args.mode,
            "reevaluate_local": args.reevaluate_local,
            "target_candidates": args.target_candidates or args.cuota * 2,
            "max_pages": args.max_pages,
        },
        "scout_candidatos.json",
    )
    filtered = []
    approved = []
    if candidates:
        filtered = stage(
            "tool_aduana.py",
            "Integrity screening",
            {
                **common,
                "candidates_file": str(directory / "scout_candidatos.json"),
                "scimago_csv_path": args.scimago_csv_path,
                "scimago_level": args.scimago_level,
                "doc_type": args.doc_type,
                "validador_libros": args.validador_libros,
                "model": args.model,
            },
            "aduana_aprobados.json",
        )
    else:
        write_json(directory / "aduana_aprobados.json", [])
    if filtered:
        approved = stage(
            "tool_judge.py",
            "Relevance screening",
            {
                **common,
                "approved_candidates_file": str(directory / "aduana_aprobados.json"),
                "campo_estudio": args.campo_estudio or args.query,
                "banderas_rojas": args.banderas_rojas,
                "cuota": args.cuota,
                "notebook_ids": args.notebook_ids,
                "model": args.model,
            },
            "judge_final.json",
        )
    else:
        write_json(directory / "judge_final.json", [])
    upload = {"status": "skipped", "uploaded_items": 0, "failed_items": 0}
    if args.zotero and approved:
        workspace = setup_workspace(args.project, args.search, sync_zotero=True)
        upload = run_step(
            [
                sys.executable,
                str(module_root / "tool_zotero.py"),
                "--action",
                "upload",
                "--workspace_dir",
                str(directory),
                "--zotero_collection_key",
                workspace["zotero_collection_key"],
                "--final_candidates_file",
                str(directory / "judge_final.json"),
            ],
            "Zotero upload",
        )
        if not isinstance(upload, dict) or upload.get("status") not in ("success",):
            raise RuntimeError("Zotero upload did not complete; inspect upload_receipt.json before retrying")
    result = {
        "status": "success",
        "total_papers_saved": len(approved),
        "workspace_dir": str(directory),
        "zotero_collection_key": workspace["zotero_collection_key"],
        "counts": {
            "discovered": len(candidates),
            "integrity_approved": len(filtered),
            "relevance_approved": len(approved),
        },
        "zotero": upload,
    }
    write_json(directory / "run_summary.json", result)
    return result


def main():
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--search", required=True)
    parser.add_argument("--query", required=True)
    parser.add_argument("--start_year", type=int, default=date.today().year - 5)
    parser.add_argument("--end_year", type=int, default=date.today().year)
    parser.add_argument("--min_citations", type=int, default=0)
    parser.add_argument("--doc_type", choices=["Papers", "Libros", "Reviews"], default="Papers")
    parser.add_argument("--mode", choices=["Semantica", "Exacta"], default="Exacta")
    parser.add_argument("--reevaluate_local", choices=["True", "False"], default="False")
    parser.add_argument("--target_candidates", type=positive, default=None)
    parser.add_argument("--max_pages", type=positive, default=3)
    parser.add_argument("--aduana_global_path", default=str(settings.cache_path))
    parser.add_argument("--scimago_csv_path", default=settings.scimago_csv)
    parser.add_argument("--scimago_level", choices=["Q1", "Q2"], default="Q1")
    parser.add_argument("--validador_libros", choices=["1", "2", "3"], default="3")
    parser.add_argument("--campo_estudio", default="")
    parser.add_argument(
        "--banderas_rojas",
        default="Exclude documents unrelated to the requested topic; do not invent evidence.",
    )
    parser.add_argument("--cuota", type=positive, default=5)
    parser.add_argument("--notebook_ids", default="")
    parser.add_argument("--model", default=settings.ollama_model)
    parser.add_argument("--zotero", action="store_true", help="Upload results to your Zotero library")
    emit(run_pipeline(parser.parse_args()))


if __name__ == "__main__":
    run_cli(main)
