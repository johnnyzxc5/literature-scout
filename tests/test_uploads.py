import asyncio
import json
from types import SimpleNamespace

import pytest

from tools import tool_ingest, tool_zotero


class ZoteroClient:
    def __init__(self):
        self.calls = []
        self.fail_note = True

    def item_template(self, item_type):
        if item_type == "note":
            return {"itemType": "note", "note": ""}
        return {
            "itemType": item_type,
            "title": "",
            "abstractNote": "",
            "date": "",
            "DOI": "",
            "publicationTitle": "",
        }

    def create_items(self, items):
        self.calls.extend(items)
        if items[0]["itemType"] == "note" and self.fail_note:
            return {"failed": {"0": {}}, "successful": {}}
        return {"successful": {"0": {"key": "NOTEKEY" if items[0]["itemType"] == "note" else "ITEMKEY"}}}


def test_zotero_partial_receipt_resumes_note_without_duplicate_paper(tmp_path):
    client = ZoteroClient()
    path = tmp_path / "upload_receipt.json"
    papers = [{"id": "example:1", "titulo": "Example", "motivo_juez": "<script>example</script>"}]
    first = tool_zotero.upload_papers(client, "COLLECTION", papers, path, "user:example")
    assert first["status"] == "partial" and first["items"][0]["item_key"] == "ITEMKEY"
    client.fail_note = False
    second = tool_zotero.upload_papers(client, "COLLECTION", papers, path, "user:example")
    assert second["status"] == "success"
    assert len([item for item in client.calls if item["itemType"] != "note"]) == 1
    assert "&lt;script&gt;" in client.calls[-1]["note"]
    third = tool_zotero.upload_papers(client, "COLLECTION", papers, path, "user:example")
    assert third["skipped_items"] == 1


def test_candidate_file_rejects_unstructured_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text('{"status":"error"}')
    with pytest.raises(ValueError):
        tool_zotero.cargar_candidates_file(path)


def test_ingest_resume_after_processing_timeout(tmp_path, monkeypatch):
    class Sources:
        added = 0
        fail = True

        async def add_url(self, *args):
            self.added += 1
            return SimpleNamespace(id="SOURCEKEY")

        async def wait_until_ready(self, *args, **kwargs):
            if self.fail:
                raise TimeoutError("simulated processing timeout")

    sources = Sources()

    class Client:
        async def __aenter__(self):
            return SimpleNamespace(sources=sources)

        async def __aexit__(self, *args):
            return None

    monkeypatch.setattr(tool_ingest, "notebook_client", Client)
    plan = tool_ingest.source_plan([], ["https://example.org/assigned"])
    receipt = tmp_path / "source_ingest_receipt.json"
    first = asyncio.run(tool_ingest.upload_sources("NOTEBOOK", plan, receipt, 1))
    assert first["status"] == "partial"
    assert first["sources"][0]["source_id"] == "SOURCEKEY"
    sources.fail = False
    second = asyncio.run(tool_ingest.upload_sources("NOTEBOOK", plan, receipt, 1))
    assert second["status"] == "success" and sources.added == 1
    assert json.loads(receipt.read_text())["NOTEBOOK"]
