import json
import os
import subprocess
import sys
from pathlib import Path


def invoke(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "tools.cli", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
        env=os.environ.copy(),
    )


def test_demo_without_credentials_or_accounts(tmp_path):
    result = invoke("--data-dir", str(tmp_path / "isolated"), "demo", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert output["demo"] is True and output["synthetic_data"] is True
    directory = Path(output["workspace_dir"])
    assert len(json.loads((directory / "judge_final.json").read_text())) == 1
    assert "Synthetic" in (directory / "dossier_investigacion.md").read_text()
    assert output["zotero"]["status"] == "skipped"


def test_init_preserves_existing_private_configuration(tmp_path):
    env = tmp_path / "private.env"
    env.write_text("OLLAMA_MODEL=my-selected-model\n", encoding="utf-8")
    result = invoke("--env-file", str(env), "init", cwd=tmp_path)
    assert result.returncode == 0
    assert json.loads(result.stdout)["env_created"] is False
    assert env.read_text() == "OLLAMA_MODEL=my-selected-model\n"


def test_doctor_never_displays_key(tmp_path, monkeypatch):
    value = "test-" + str(tmp_path)
    monkeypatch.setenv("OPENALEX_API_KEY", value)
    result = invoke("doctor", cwd=tmp_path)
    assert result.returncode == 0
    assert value not in result.stdout + result.stderr
    assert json.loads(result.stdout)["checks"]["openalex_key_configured"] is True


def test_live_run_missing_key_fails_as_json(tmp_path):
    result = invoke("run", "--project", "Review", "--search", "Topic", "--query", "control", cwd=tmp_path)
    assert result.returncode != 0
    assert json.loads(result.stdout)["status"] == "error"
    assert "OPENALEX_API_KEY" in result.stdout


def test_command_help_is_forwarded_to_the_tool(tmp_path):
    result = invoke("run", "--help", cwd=tmp_path)
    assert result.returncode == 0
    assert "--banderas_rojas" in result.stdout and "--zotero" in result.stdout


def test_ingest_preview_does_not_require_notebook_session(tmp_path):
    source = tmp_path / "assigned.txt"
    source.write_text("Synthetic assigned content")
    result = invoke("ingest", "--file", str(source), cwd=tmp_path)
    assert result.returncode == 0
    assert json.loads(result.stdout)["uploads_performed"] == 0
    assert source.read_text() == "Synthetic assigned content"
