import asyncio
import json

from mcp_academic_server import server


def test_mcp_lists_all_nine_tools_without_credentials():
    tools = asyncio.run(server.mcp.list_tools())
    assert len(tools) == 9
    assert all(tool.annotations.readOnlyHint for tool in tools)


def test_mcp_handles_null_openalex_payload(monkeypatch):
    class Response:
        def json(self):
            return {
                "results": [
                    {
                        "id": "example:1",
                        "primary_location": None,
                        "authorships": None,
                        "abstract_inverted_index": None,
                    }
                ]
            }

    monkeypatch.setattr(server, "request", lambda *a, **k: Response())
    result = json.loads(server.query_openalex("example"))
    assert result["status"] == "success" and result["results"][0]["venue"] is None


def test_unpaywall_requires_users_contact_email():
    result = json.loads(server.resolve_open_access_pdf_url("10.1234/example"))
    assert result["status"] == "error"
    assert "ACADEMIC_CONTACT_EMAIL" in result["message"]


def test_crossref_uses_online_date_when_print_date_missing(monkeypatch):
    class Response:
        def json(self):
            return {"message": {"title": ["Example"], "published-online": {"date-parts": [[2026, 1, 1]]}}}

    monkeypatch.setattr(server, "request", lambda *a, **k: Response())
    assert json.loads(server.resolve_doi_publisher_metadata("10.1234/example"))["year"] == 2026
