"""Per-user configuration. Credentials are never embedded in source or returned."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

DEFAULT_ENV = """# Literature Scout — fill in only the services you use.
OPENALEX_API_KEY=
SEMANTIC_SCHOLAR_API_KEY=
ACADEMIC_CONTACT_EMAIL=
ZOTERO_LIBRARY_ID=
ZOTERO_LIBRARY_TYPE=user
ZOTERO_API_KEY=
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_NUM_CTX=8192
OLLAMA_NUM_PREDICT=1024
OLLAMA_TIMEOUT=300
LITERATURE_SCOUT_DATA_DIR=./data
SCIMAGO_CSV_PATH=
# Optional: absolute path to your own NotebookLM storage_state.json.
NOTEBOOKLM_STORAGE_PATH=
MCP_HOST=127.0.0.1
MCP_PORT=8080
"""

_env_file = Path(os.environ.get("LITERATURE_SCOUT_ENV_FILE", ".env")).expanduser()
load_dotenv(_env_file, override=False, encoding="utf-8-sig")


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    openalex_key: str = field(repr=False)
    semantic_key: str = field(repr=False)
    zotero_key: str = field(repr=False)
    zotero_library_id: str = field(repr=False)
    zotero_library_type: str
    contact_email: str = field(repr=False)
    ollama_host: str
    ollama_model: str
    num_ctx: int
    num_predict: int
    ollama_timeout: float
    scimago_csv: str
    notebooklm_storage: str = field(repr=False)

    @property
    def cache_path(self):
        return self.data_dir / "metadata" / "aduana_global_cache.json"

    @property
    def summaries_path(self):
        return self.data_dir / "metadata" / "notebook_summaries.json"


def get_settings():
    return Settings(
        data_dir=Path(os.getenv("LITERATURE_SCOUT_DATA_DIR", "./data")).expanduser().resolve(),
        openalex_key=os.getenv("OPENALEX_API_KEY", "").strip(),
        semantic_key=os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip(),
        zotero_key=os.getenv("ZOTERO_API_KEY", "").strip(),
        zotero_library_id=os.getenv("ZOTERO_LIBRARY_ID", "").strip(),
        zotero_library_type=os.getenv("ZOTERO_LIBRARY_TYPE", "user"),
        contact_email=os.getenv("ACADEMIC_CONTACT_EMAIL", "").strip(),
        ollama_host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
        num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "8192")),
        num_predict=int(os.getenv("OLLAMA_NUM_PREDICT", "1024")),
        ollama_timeout=float(os.getenv("OLLAMA_TIMEOUT", "300")),
        scimago_csv=os.getenv("SCIMAGO_CSV_PATH", ""),
        notebooklm_storage=os.getenv("NOTEBOOKLM_STORAGE_PATH", ""),
    )


def redact(value):
    text = str(value)
    for name in (
        "OPENALEX_API_KEY",
        "SEMANTIC_SCHOLAR_API_KEY",
        "ZOTERO_API_KEY",
        "NOTEBOOKLM_AUTH_JSON",
        "NOTEBOOKLM_MASTER_TOKEN_JSON",
    ):
        secret = os.getenv(name, "")
        if secret:
            text = text.replace(secret, "[REDACTED]").replace(quote(secret, safe=""), "[REDACTED]")
    return re.sub(r"(?i)(api_key|access_token|token)=([^&\s]+)", r"\1=[REDACTED]", text)


def notebook_client():
    """Use only the current user's explicitly configured storage/profile."""
    from notebooklm import NotebookLMClient

    storage = get_settings().notebooklm_storage
    return NotebookLMClient.from_storage(path=storage or None)
