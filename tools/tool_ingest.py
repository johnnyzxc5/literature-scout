"""Preview or explicitly upload selected sources to your NotebookLM notebook."""

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.common import emit, log, run_cli, write_json
from tools.config import get_settings, notebook_client, redact


def source_plan(files, urls):
    sources = []
    for filename in files:
        path = Path(filename).expanduser().resolve()
        if not path.is_file():
            raise ValueError(f"Source file not found: {path}")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        sources.append(
            {
                "kind": "file",
                "location": str(path),
                "title": path.name,
                "bytes": path.stat().st_size,
                "fingerprint": digest.hexdigest(),
            }
        )
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme not in ("https", "http") or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("Source URLs must be HTTP(S) URLs without embedded credentials")
        sources.append(
            {"kind": "url", "location": url, "fingerprint": hashlib.sha256(url.encode()).hexdigest()}
        )
    # One source per content hash/URL, even if it was listed twice.
    return list({(source["kind"], source["fingerprint"]): source for source in sources}.values())


async def upload_sources(notebook_id, sources, receipt_path, timeout):
    receipt_path = Path(receipt_path)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig")) if receipt_path.exists() else {}
    entries = receipt.setdefault(notebook_id, {})
    results = []
    async with notebook_client() as client:
        for source in sources:
            identity = source["kind"] + ":" + source["fingerprint"]
            previous = entries.get(identity)
            if previous and previous.get("status") == "ready":
                results.append({**previous, "skipped_existing": True})
                continue
            item = dict(source)
            try:
                # Persist the source ID before waiting so a retry never uploads the same source again.
                if previous and previous.get("source_id"):
                    source_id = previous["source_id"]
                else:
                    if source["kind"] == "file":
                        created = await client.sources.add_file(notebook_id, source["location"])
                    else:
                        created = await client.sources.add_url(notebook_id, source["location"])
                    source_id = created.id
                item.update({"source_id": source_id, "status": "processing"})
                entries[identity] = item
                write_json(receipt_path, receipt)
                await client.sources.wait_until_ready(notebook_id, source_id, timeout=timeout)
                item["status"] = "ready"
            except Exception as error:
                item.update({"status": "error", "message": redact(error)})
                if previous and previous.get("source_id"):
                    item.setdefault("source_id", previous["source_id"])
                log(f"NotebookLM source ingestion failed: {redact(error)}")
            entries[identity] = item
            write_json(receipt_path, receipt)
            results.append(dict(item))
    return {
        "status": "success" if all(item["status"] == "ready" for item in results) else "partial",
        "receipt_path": str(receipt_path.resolve()),
        "sources": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", action="append", default=[], help="Repeat for each selected file")
    parser.add_argument("--url", action="append", default=[], help="Repeat for each selected URL")
    parser.add_argument("--notebook_id", help="Required only when uploading")
    parser.add_argument("--upload", action="store_true", help="Upload to your selected notebook")
    parser.add_argument("--receipt", default=str(get_settings().data_dir / "source_ingest_receipt.json"))
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    if not args.file and not args.url:
        parser.error("Select at least one --file or --url")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    plan = source_plan(args.file, args.url)
    if not args.upload:
        emit({"status": "preview", "uploads_performed": 0, "sources": plan})
        return
    if not args.notebook_id:
        parser.error("--upload requires --notebook_id")
    result = asyncio.run(upload_sources(args.notebook_id, plan, args.receipt, args.timeout))
    emit(result)
    if result["status"] != "success":
        raise SystemExit(1)


if __name__ == "__main__":
    run_cli(main)
