"""Explicit Zotero export with private receipts and resumable partial uploads."""

import argparse
import hashlib
import json
import sys
from html import escape
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.common import emit, log, run_cli, write_json
from tools.config import get_settings, redact


def cargar_candidates_file(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = next(
            (
                data[key]
                for key in ("papers", "candidatos", "results", "items")
                if isinstance(data.get(key), list)
            ),
            None,
        )
    if not isinstance(data, list) or any(not isinstance(paper, dict) for paper in data):
        raise ValueError("Candidate file must contain a JSON list of paper objects")
    return data


def build_item(client, collection_key, paper):
    types = {"book-chapter": "bookSection", "book": "book", "dissertation": "thesis", "preprint": "preprint"}
    item_type = types.get(
        paper.get("tipo_doc"),
        "conferencePaper" if paper.get("fuente_tipo") == "conference" else "journalArticle",
    )
    template = client.item_template(item_type)
    fields = {
        "title": paper.get("titulo") or "Untitled",
        "abstractNote": paper.get("abstract") or "",
        "date": str(paper.get("anio") or ""),
        "DOI": (paper.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", ""),
    }
    venue_fields = {
        "conferencePaper": "proceedingsTitle",
        "bookSection": "bookTitle",
        "preprint": "repository",
        "thesis": "university",
    }
    fields[venue_fields.get(item_type, "publicationTitle")] = paper.get("fuente_nombre") or ""
    for key, value in fields.items():
        if key in template:
            template[key] = value
    template["collections"] = [collection_key]
    creators = []
    for name in paper.get("autores") or []:
        if name and isinstance(name, str):
            parts = name.strip().rsplit(" ", 1)
            creators.append(
                {
                    "creatorType": "author",
                    "firstName": parts[0] if len(parts) == 2 else "",
                    "lastName": parts[-1],
                }
            )
    template["creators"] = creators
    priority = paper.get("prioridad_lectura", paper.get("prioridad", "LOW PRIORITY"))
    prestige = paper.get("prestigio_cientifico_eje_b", paper.get("prestigio", "STANDARD ACADEMIC"))
    template["tags"] = [{"tag": str(priority)}, {"tag": str(prestige)}]
    return template


def successful_key(response):
    if not response or not response.get("successful") or response.get("failed"):
        raise RuntimeError("Zotero did not acknowledge successful creation")
    return next(iter(response["successful"].values()))["key"]


def paper_identity(paper):
    value = (
        (paper.get("doi") or paper.get("id") or json.dumps(paper, sort_keys=True, ensure_ascii=False))
        .strip()
        .lower()
    )
    value = value.replace("https://doi.org/", "").replace("http://doi.org/", "")
    return hashlib.sha256(value.encode()).hexdigest()


def upload_papers(client, collection_key, papers, receipt_path, library):
    receipt_path = Path(receipt_path)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig")) if receipt_path.exists() else {}
    entries = receipt.setdefault(library, {}).setdefault(collection_key, {})
    uploaded = 0
    failed = 0
    skipped = 0
    results = []
    for paper in papers:
        identity = paper_identity(paper)
        previous = entries.get(identity, {})
        if previous.get("status") == "success":
            skipped += 1
            results.append({**previous, "skipped_existing": True})
            continue
        item = {**previous, "title": paper.get("titulo") or "Untitled"}
        try:
            if not item.get("item_key"):
                item["item_key"] = successful_key(
                    client.create_items([build_item(client, collection_key, paper)])
                )
                item["status"] = "metadata_created"
                entries[identity] = item
                write_json(receipt_path, receipt)
            if not item.get("note_key"):
                note = client.item_template("note")
                note["parentItem"] = item["item_key"]
                reason = str(paper.get("analisis_juez", paper.get("motivo_juez", "No analysis available")))
                audit = str(paper.get("critica_auditor", "No second review available"))
                note["note"] = (
                    f"<p><b>Model screening:</b> {escape(reason)}</p><p><b>Second review:</b> {escape(audit)}</p>"
                )
                item["note_key"] = successful_key(client.create_items([note]))
            item["status"] = "success"
            item.pop("message", None)
            uploaded += 1
        except Exception as error:
            item.update({"status": "error", "message": redact(error)})
            log(f"Zotero export failed for {item['title']}: {redact(error)}")
            failed += 1
        entries[identity] = item
        write_json(receipt_path, receipt)
        results.append(dict(item))
    return {
        "status": "success" if not failed else "partial",
        "uploaded_items": uploaded,
        "failed_items": failed,
        "skipped_items": skipped,
        "receipt_path": str(receipt_path.resolve()),
        "items": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=["upload"], required=True)
    parser.add_argument("--workspace_dir")
    parser.add_argument("--zotero_collection_key", required=True)
    parser.add_argument("--final_candidates_file", required=True)
    args = parser.parse_args()
    settings = get_settings()
    if not settings.zotero_key or not settings.zotero_library_id:
        raise ValueError("Zotero requires your own ZOTERO_LIBRARY_ID and ZOTERO_API_KEY")
    if settings.zotero_library_type not in ("user", "group"):
        raise ValueError("ZOTERO_LIBRARY_TYPE must be user or group")
    papers = cargar_candidates_file(args.final_candidates_file)
    from pyzotero import zotero

    client = zotero.Zotero(settings.zotero_library_id, settings.zotero_library_type, settings.zotero_key)
    directory = (
        Path(args.workspace_dir) if args.workspace_dir else Path(args.final_candidates_file).resolve().parent
    )
    result = upload_papers(
        client,
        args.zotero_collection_key,
        papers,
        directory / "upload_receipt.json",
        settings.zotero_library_type + ":" + settings.zotero_library_id,
    )
    emit(result)
    if result["status"] != "success":
        raise SystemExit(1)


if __name__ == "__main__":
    run_cli(main)
