import pytest

from tools import tool_scout
from tools.config import get_settings, redact
from tools.tool_workspace import setup_workspace


def paper():
    return {
        "id": "example:1",
        "title": "Synthetic paper",
        "type": "article",
        "publication_year": 2026,
        "cited_by_count": 5,
        "primary_location": None,
        "authorships": None,
        "abstract_inverted_index": {"control": [0, 2], "and": [1]},
    }


def test_openalex_repeated_abstract_tokens_and_nullable_fields():
    result = tool_scout.procesar_pagina([paper()], "Papers", 0, {}, {}, False)
    assert result[0]["abstract"] == "control and control"
    assert result[0]["autores"] == []
    assert result[0]["issns"] == []


def test_history_and_citation_exclusions():
    candidate = paper()
    assert not tool_scout.procesar_pagina([candidate], "Papers", 6, {}, {}, False)
    assert not tool_scout.procesar_pagina(
        [candidate], "Papers", 0, {"example:1": {"estado": "Aceptado"}}, {}, True
    )
    assert not tool_scout.procesar_pagina(
        [candidate], "Papers", 0, {"example:1": {"estado": "Rechazado"}}, {}, False
    )
    assert tool_scout.procesar_pagina(
        [candidate], "Papers", 0, {"example:1": {"estado": "Rechazado"}}, {}, True
    )


def test_preprint_is_not_discarded_by_personal_hardcoded_year():
    candidate = {**paper(), "type": "preprint", "publication_year": 2020}
    assert tool_scout.procesar_pagina([candidate], "Papers", 100, {}, {}, False)


@pytest.mark.parametrize("name", ["../escape", "A/B", "A\\B", "", "..", "a:b"])
def test_workspace_names_cannot_escape_output_directory(name):
    with pytest.raises(ValueError):
        setup_workspace(name, "Selected topic")


def test_workspace_is_local_and_absolute_by_default(tmp_path):
    result = setup_workspace("Review", "Selected topic")
    assert result["zotero_collection_key"] is None
    assert result["workspace_dir"].startswith(str(tmp_path))
    assert get_settings().cache_path.exists()


def test_log_redaction(monkeypatch):
    value = "configured-" + "test-value"
    monkeypatch.setenv("OPENALEX_API_KEY", value)
    assert value not in redact("request failed?api_key=" + value)
    assert "[REDACTED]" in redact("access_token=unexpected-value&query=x")
