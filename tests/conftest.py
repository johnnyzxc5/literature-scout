import pytest


@pytest.fixture(autouse=True)
def private_test_environment(tmp_path, monkeypatch):
    for name in (
        "OPENALEX_API_KEY",
        "SEMANTIC_SCHOLAR_API_KEY",
        "ZOTERO_API_KEY",
        "ZOTERO_LIBRARY_ID",
        "NOTEBOOKLM_AUTH_JSON",
        "NOTEBOOKLM_MASTER_TOKEN_JSON",
        "SCIMAGO_CSV_PATH",
        "ACADEMIC_CONTACT_EMAIL",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LITERATURE_SCOUT_DATA_DIR", str(tmp_path / "data"))
