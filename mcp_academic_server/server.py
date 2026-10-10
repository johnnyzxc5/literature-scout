"""Read-only academic MCP server, with stdio and optional HTTP transports."""

import argparse
import asyncio
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from urllib.parse import quote

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tools.config import get_settings, redact

mcp = FastMCP(
    "Literature Scout",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", os.getenv("PORT", "8080"))),
)
READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=True)
BASES = {
    "openalex": "https://api.openalex.org",
    "semantic": "https://api.semanticscholar.org/graph/v1",
    "crossref": "https://api.crossref.org/works",
    "arxiv": "https://export.arxiv.org/api/query",
    "unpaywall": "https://api.unpaywall.org/v2",
}


def encoded(data):
    return json.dumps(data, ensure_ascii=False, indent=2)


def request(provider, path="", params=None):
    settings = get_settings()
    params = dict(params or {})
    headers = {
        "User-Agent": "LiteratureScout/1.0"
        + (f" (mailto:{settings.contact_email})" if settings.contact_email else "")
    }
    if provider == "openalex":
        if not settings.openalex_key:
            raise ValueError("Set your own OPENALEX_API_KEY")
        params["api_key"] = settings.openalex_key
    if provider == "semantic" and settings.semantic_key:
        headers["x-api-key"] = settings.semantic_key
    response = requests.get(BASES[provider] + path, params=params, headers=headers, timeout=20)
    if response.status_code != 200:
        raise RuntimeError(f"{provider} returned HTTP {response.status_code}")
    return response


def clean_doi(doi):
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi.strip(), flags=re.I)
    if not re.match(r"^10\.\d{4,9}/\S+$", value):
        raise ValueError("Expected a DOI such as 10.1234/example")
    return quote(value, safe="")


def source_of(work):
    return (work.get("primary_location") or {}).get("source") or {}


def work_summary(work):
    positions = [
        (position, word)
        for word, indices in (work.get("abstract_inverted_index") or {}).items()
        for position in indices
    ]
    return {
        "id": work.get("id"),
        "doi": work.get("doi"),
        "title": work.get("title"),
        "publication_year": work.get("publication_year"),
        "venue": source_of(work).get("display_name"),
        "publisher": source_of(work).get("host_organization_name"),
        "authors": [
            (author.get("author") or {}).get("display_name") for author in work.get("authorships") or []
        ],
        "cited_by_count": work.get("cited_by_count", 0),
        "open_access": work.get("open_access") or {},
        "abstract": " ".join(word for _, word in sorted(positions))[:4000],
    }


@mcp.tool(annotations=READ_ONLY)
def query_openalex(
    search_query: str, filter_expr: str = "", sort_by: str = "cited_by_count:desc", per_page: int = 20
) -> str:
    """Search OpenAlex with keywords and optional filters; uses the user's API key."""
    try:
        params = {"search": search_query, "sort": sort_by, "per-page": max(1, min(per_page, 50))}
        if filter_expr:
            params["filter"] = filter_expr
        data = request("openalex", "/works", params).json()
        return encoded(
            {
                "status": "success",
                "total_count": data.get("meta", {}).get("count", 0),
                "results": [work_summary(work) for work in data.get("results", [])],
            }
        )
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def query_semantic_scholar(query: str, year_range: str = "", limit: int = 15) -> str:
    """Search Semantic Scholar metadata. A personal key improves rate limits."""
    try:
        params = {
            "query": query,
            "limit": max(1, min(limit, 30)),
            "fields": "title,authors,abstract,venue,year,citationCount,tldr,influentialCitationCount,openAccessPdf",
        }
        if year_range:
            params["year"] = year_range
        data = request("semantic", "/paper/search", params).json()
        return encoded({"status": "success", "total": data.get("total", 0), "papers": data.get("data", [])})
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def query_arxiv(query: str, categories: str = "", max_results: int = 15) -> str:
    """Search arXiv preprints. Categories are optional and user-selected."""
    try:
        cats = [category.strip() for category in categories.split(",") if category.strip()]
        expression = "all:" + query
        if cats:
            expression += " AND (" + " OR ".join("cat:" + category for category in cats) + ")"
        response = request(
            "arxiv",
            params={
                "search_query": expression,
                "start": 0,
                "max_results": max(1, min(max_results, 50)),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            },
        )
        root = ET.fromstring(response.content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        entries = []
        for entry in root.findall("atom:entry", ns):
            text = lambda name: " ".join((entry.findtext("atom:" + name, "", ns) or "").split())
            link = text("id")
            entries.append(
                {
                    "title": text("title"),
                    "abstract": text("summary"),
                    "published_date": text("published")[:10],
                    "arxiv_url": link,
                    "pdf_url": link.replace("/abs/", "/pdf/"),
                    "authors": [
                        author.findtext("atom:name", "", ns) for author in entry.findall("atom:author", ns)
                    ],
                }
            )
        return encoded({"status": "success", "preprints": entries})
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def resolve_doi_publisher_metadata(doi: str) -> str:
    """Resolve DOI publisher metadata directly through Crossref."""
    try:
        data = request("crossref", "/" + clean_doi(doi)).json().get("message", {})
        parts = (
            data.get("published") or data.get("published-print") or data.get("published-online") or {}
        ).get("date-parts", [])
        return encoded(
            {
                "status": "success",
                "doi": data.get("DOI"),
                "title": (data.get("title") or [""])[0],
                "publisher": data.get("publisher"),
                "journal_or_conference": (data.get("container-title") or [""])[0],
                "year": parts[0][0] if parts and parts[0] else None,
                "authors": data.get("author", []),
                "official_abstract": re.sub(r"<[^>]+>", "", data.get("abstract") or ""),
            }
        )
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def get_author_profile_and_graph(author_name: str, institution: str = "") -> str:
    """Retrieve OpenAlex author candidates and recent works; identity needs human verification."""
    try:
        results = request("openalex", "/authors", {"search": author_name}).json().get("results", [])
        if not results:
            return encoded({"status": "not_found", "candidates": []})

        def institutions(author):
            return author.get("last_known_institutions") or (
                [author["last_known_institution"]] if author.get("last_known_institution") else []
            )

        author = results[0]
        if institution:
            matches = [
                candidate
                for candidate in results
                if any(
                    institution.lower() in (inst.get("display_name") or "").lower()
                    for inst in institutions(candidate)
                )
            ]
            if not matches:
                return encoded(
                    {
                        "status": "ambiguous",
                        "message": "No institution match; refine the query",
                        "candidates": results[:5],
                    }
                )
            author = matches[0]
        author_id = author["id"].rsplit("/", 1)[-1]
        works = (
            request(
                "openalex",
                "/works",
                {
                    "filter": f"author.id:{author_id},publication_year:{date.today().year - 2}-{date.today().year}",
                    "sort": "cited_by_count:desc",
                    "per-page": 10,
                },
            )
            .json()
            .get("results", [])
        )
        return encoded(
            {
                "status": "success",
                "author": author,
                "identity_verified": False,
                "recent_key_publications": [work_summary(work) for work in works],
            }
        )
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def resolve_open_access_pdf_url(doi: str) -> str:
    """Locate legal open-access links via Unpaywall; requires your contact email."""
    try:
        email = get_settings().contact_email
        if not email:
            raise ValueError("Set ACADEMIC_CONTACT_EMAIL for Unpaywall")
        data = request("unpaywall", "/" + clean_doi(doi), {"email": email}).json()
        location = data.get("best_oa_location") or {}
        return encoded(
            {
                "status": "success",
                "is_oa": data.get("is_oa", False),
                "pdf_url": location.get("url_for_pdf") or location.get("url"),
                "version": location.get("version"),
                "host_type": location.get("host_type"),
            }
        )
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def list_research_workspaces() -> str:
    """List local Literature Scout projects without contacting cloud accounts."""
    from tools.tool_workspace import list_workspace

    return encoded(list_workspace())


@mcp.tool(annotations=READ_ONLY)
def list_notebooks() -> str:
    """List the current user's NotebookLM notebooks (optional integration)."""
    try:
        from tools.tool_oracle import accion_list_async

        return encoded(asyncio.run(accion_list_async()))
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


@mcp.tool(annotations=READ_ONLY)
def query_notebook(notebook_id: str, question: str) -> str:
    """Ask an explicitly selected NotebookLM notebook using your own session."""
    try:
        from tools.tool_oracle import accion_ask_async

        return encoded({"status": "success", "answer": asyncio.run(accion_ask_async(notebook_id, question))})
    except Exception as error:
        return encoded({"status": "error", "message": redact(error)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=["stdio", "sse", "streamable-http"], default="stdio")
    args = parser.parse_args()
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
