import json
from argparse import Namespace

import pytest

from tools import llm, research_pipeline


def arguments():
    return Namespace(
        project="Review",
        search="Topic",
        query="control",
        start_year=2020,
        end_year=2026,
        min_citations=0,
        doc_type="Papers",
        mode="Exacta",
        reevaluate_local="False",
        target_candidates=2,
        max_pages=1,
        aduana_global_path="",
        scimago_csv_path="",
        scimago_level="Q1",
        validador_libros="3",
        campo_estudio="control",
        banderas_rojas="irrelevant",
        cuota=1,
        notebook_ids="",
        model="test-model",
        zotero=False,
    )


def prepare(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "synthetic-" + "configured")
    monkeypatch.setattr(llm, "warm_model", lambda model: None)
    args = arguments()
    args.aduana_global_path = str(tmp_path / "cache.json")
    return args


def test_pipeline_persists_valid_stage_outputs_and_counts(tmp_path, monkeypatch):
    args = prepare(tmp_path, monkeypatch)
    outputs = iter([[{"id": "example:1"}, {"id": "example:2"}], [{"id": "example:1"}], [{"id": "example:1"}]])
    monkeypatch.setattr(research_pipeline, "run_step", lambda command, name: next(outputs))
    result = research_pipeline.run_pipeline(args)
    assert result["counts"] == {"discovered": 2, "integrity_approved": 1, "relevance_approved": 1}
    assert result["zotero"]["status"] == "skipped"
    from pathlib import Path

    assert json.loads((Path(result["workspace_dir"]) / "run_summary.json").read_text())["status"] == "success"


def test_pipeline_rejects_provider_error_objects(tmp_path, monkeypatch):
    args = prepare(tmp_path, monkeypatch)
    monkeypatch.setattr(research_pipeline, "run_step", lambda command, name: {"status": "error"})
    with pytest.raises(RuntimeError, match="JSON list"):
        research_pipeline.run_pipeline(args)


def test_pipeline_rejects_partial_zotero_status(tmp_path, monkeypatch):
    args = prepare(tmp_path, monkeypatch)
    args.zotero = True
    monkeypatch.setenv("ZOTERO_API_KEY", "synthetic-" + "configured")
    monkeypatch.setenv("ZOTERO_LIBRARY_ID", "example-library")

    def workspace(*_, **__):
        directory = tmp_path / "workspace"
        directory.mkdir(exist_ok=True)
        return {"workspace_dir": str(directory), "zotero_collection_key": "EXAMPLE"}

    monkeypatch.setattr(research_pipeline, "setup_workspace", workspace)
    outputs = iter([[{"id": "x"}], [{"id": "x"}], [{"id": "x"}], {"status": "partial", "failed_items": 1}])
    monkeypatch.setattr(research_pipeline, "run_step", lambda command, name: next(outputs))
    with pytest.raises(RuntimeError, match="did not complete"):
        research_pipeline.run_pipeline(args)


def test_subprocess_failure_propagates_even_with_parseable_json(monkeypatch):
    monkeypatch.setattr(
        research_pipeline.subprocess,
        "run",
        lambda *a, **k: Namespace(stdout='{"status":"partial","failed_items":1}', returncode=1),
    )
    with pytest.raises(RuntimeError, match="failed"):
        research_pipeline.run_step(["unused"], "Export")
