"""Create local workspaces; Zotero writes require an explicit flag."""

import argparse
import asyncio
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.common import emit, ensure_data, log, run_cli, write_json
from tools.config import get_settings, notebook_client


def safe_name(value):
    value = value.strip()
    if not value or value in (".", "..") or re.search(r'[\\/:*?"<>|\x00-\x1f]', value):
        raise ValueError("Project/search names must be nonempty names without path separators")
    return re.sub(r"\s+", "_", value)


def obtener_o_crear_coleccion(client, name, parent_key=None):
    for collection in client.all_collections():
        data = collection.get("data", {})
        if (
            not data.get("deleted")
            and data.get("name") == name
            and (data.get("parentCollection") or None) == parent_key
        ):
            return data.get("key") or collection.get("key")
    payload = {"name": name}
    if parent_key:
        payload["parentCollection"] = parent_key
    result = client.create_collections([payload])
    if not result.get("successful") or result.get("failed"):
        raise RuntimeError("Zotero collection creation failed")
    return next(iter(result["successful"].values()))["key"]


def setup_workspace(project, search, *, sync_zotero=False):
    settings = ensure_data()
    project_name = "Proyecto_" + safe_name(project)
    search_name = "Busqueda_" + safe_name(search)
    directory = settings.data_dir / "projects" / project_name / search_name
    directory.mkdir(parents=True, exist_ok=True)
    memory = directory / "memoria_local.json"
    if not memory.exists():
        write_json(memory, {})
    dossier = directory / "dossier_investigacion.md"
    if not dossier.exists():
        dossier.write_text(f"# Research dossier: {project} / {search}\n\n", encoding="utf-8")
    key = None
    if sync_zotero:
        if not settings.zotero_library_id or not settings.zotero_key:
            raise ValueError("Zotero requires ZOTERO_LIBRARY_ID and ZOTERO_API_KEY")
        if settings.zotero_library_type not in ("user", "group"):
            raise ValueError("ZOTERO_LIBRARY_TYPE must be user or group")
        from pyzotero import zotero

        client = zotero.Zotero(settings.zotero_library_id, settings.zotero_library_type, settings.zotero_key)
        parent = obtener_o_crear_coleccion(client, project_name)
        key = obtener_o_crear_coleccion(client, search_name, parent)
    return {"status": "success", "workspace_dir": str(directory), "zotero_collection_key": key}


async def fetch_notebooks_live():
    async with notebook_client() as client:
        return {notebook.id: notebook.title for notebook in await client.notebooks.list()}


def list_workspace(*, include_notebooks=False):
    directory = get_settings().data_dir / "projects"
    projects = {}
    if directory.exists():
        for project in sorted(directory.glob("Proyecto_*")):
            if project.is_dir():
                projects[project.name[9:].replace("_", " ")] = [
                    search.name[9:].replace("_", " ")
                    for search in sorted(project.glob("Busqueda_*"))
                    if search.is_dir()
                ]
    return {
        "proyectos": projects,
        "cuadernos": asyncio.run(fetch_notebooks_live()) if include_notebooks else {},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=["list", "setup"], required=True)
    parser.add_argument("--project")
    parser.add_argument("--search")
    parser.add_argument("--zotero", action="store_true", help="Create Zotero collections")
    parser.add_argument("--notebooks", action="store_true", help="List your NotebookLM notebooks")
    args = parser.parse_args()
    if args.action == "list":
        emit(list_workspace(include_notebooks=args.notebooks))
    else:
        if not args.project or not args.search:
            parser.error("--project and --search are required for setup")
        result = setup_workspace(args.project, args.search, sync_zotero=args.zotero)
        log(f"Workspace: {result['workspace_dir']}")
        emit(result)


if __name__ == "__main__":
    run_cli(main)
