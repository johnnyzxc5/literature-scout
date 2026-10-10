import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.config import get_settings, redact
from tools.common import run_cli, write_json
from tools import llm as local_llm

import os
import sys
import json
import csv
import argparse


# =====================================================================
# 🖨️ LOGGING (todo a stderr, stdout reservado para JSON final)
# =====================================================================
def log(msg):
    print(redact(msg), file=sys.stderr)


# =====================================================================
# 📂 GESTIÓN DE MEMORIAS INTERNAS
# =====================================================================
def cargar_memoria(ruta_json):
    """Carga de forma segura un archivo JSON de memoria. Retorna {} en caso de fallo."""
    if os.path.exists(ruta_json):
        try:
            with open(ruta_json, "r", encoding="utf-8-sig") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def guardar_memoria(ruta_json, memoria_dict):
    write_json(ruta_json, memoria_dict)


# =====================================================================
# 📊 SCIMAGO: CARGA DE BASE DE DATOS LOCAL (fidelidad exacta)
# =====================================================================
def cargar_base_scimago(ruta_csv, nivel_aceptado="Q1"):
    log(f"\n📊 [SISTEMA] Cargando base de datos Scimago local (Nivel exigido: {nivel_aceptado})...")
    issn_validos = set()
    niveles = ["Q1"] if nivel_aceptado == "Q1" else ["Q1", "Q2"]
    if not os.path.exists(ruta_csv):
        log(f"   ⚠️ [SCIMAGO] Archivo no encontrado: {ruta_csv}. Continuando sin base de datos local.")
        return issn_validos
    try:
        with open(ruta_csv, mode="r", encoding="utf-8") as f:
            lector = csv.DictReader(f, delimiter=";")
            for fila in lector:
                if fila.get("SJR Best Quartile") in niveles:
                    for i in fila.get("Issn", "").split(","):
                        limpio = i.replace("-", "").strip()
                        if limpio:
                            issn_validos.add(limpio)
    except Exception:
        pass
    log(f"   ✅ [SCIMAGO] {len(issn_validos)} ISSNs válidos cargados.")
    return issn_validos


# =====================================================================
# ⚙️ OLLAMA: PRE-CALENTAMIENTO Y MONITOREO DE VRAM (fidelidad exacta)
# =====================================================================
def precargar_y_monitorear(nombre_modelo):
    local_llm.warm_model(nombre_modelo)


# =====================================================================
# 🧠 AGENTE ADUANERO (prompt blindado, fidelidad exacta)
# =====================================================================
def agente_aduanero(
    nombre_fuente,
    editorial,
    impacto,
    tipo_doc,
    instituciones,
    fondos,
    abstract,
    validacion_sistema,
    modelo_pesado,
):
    # pyrefly: ignore [missing-import]
    from tools import llm as ollama

    prompt = f"""You are a Scientific Integrity Verifier.
    Your ONLY job is to determine if this document is a legitimate, peer-reviewed, and credible academic publication.
    Do NOT judge if the topic matches the user's specific research area; only judge the source's reliability and scientific rigor.

    [SYSTEM VERIFICATION]: {validacion_sistema}
    Venue/Journal: {nombre_fuente} | Publisher: {editorial} | Venue citation proxy: {impacto} | Type: {tipo_doc}
    Institutions: {instituciones} | Funding Grants: {fondos}
    Abstract: {abstract}

    CRITICAL RULES:
    1. New papers from top conferences (e.g., IEEE, Elsevier) often report 'Venue citation proxy: 0.0' or 'Unknown Publisher' due to database indexing delays. DO NOT reject them based solely on this if the abstract demonstrates a rigorous scientific structure OR if they come from reputable Institutions/Funding.
    2. If the Abstract says '[ÍNDICE SINTÉTICO]', focus on the title, publisher, and institutions to determine credibility.
    3. Reject ONLY if it looks like spam, predatory publishing, or lacks basic academic formatting.

    REPLY STRICTLY WITH TWO LINES:
    Line 1: 'Approve' or 'Reject'
    Line 2: Direct explanation."""
    try:
        res = ollama.generate(model=modelo_pesado, prompt=prompt, options=None)
        lineas = [l.strip() for l in res["response"].strip().split("\n") if l.strip()]
        if len(lineas) >= 2 and lineas[0].strip().lower() in ("approve", "reject"):
            return "Aprobar" if lineas[0].strip().lower() == "approve" else "Rechazar", lineas[1].replace(
                "Line 2:", ""
            ).strip()
    except Exception as error:
        raise RuntimeError("Local inference failed; no decision was recorded") from error
    raise RuntimeError("Invalid integrity decision format; no rejection was recorded")


# =====================================================================
# 🔍 FILTRO ADUANERO INTELIGENTE (lógica exacta + bypass por CSV/OA)
# =====================================================================
def filtro_aduanero_inteligente(paper, issn_set, tipo_busqueda, validador_libros, modelo_pesado):
    issns = paper.get("issns", [])
    impacto = paper.get("impacto_oa") or 0.0
    es_csv = any(i in issn_set for i in issns)
    es_oa = impacto >= 3.5

    if es_csv:
        validacion_sistema = "✅ SISTEMA CONFIRMA: Esta revista pertenece a Scimago Q1/Q2. This is venue evidence, not verification of the paper."
    elif es_oa:
        validacion_sistema = f"✅ SISTEMA CONFIRMA: OpenAlex venue citation proxy ({round(impacto, 1)})."
    else:
        validacion_sistema = "⚠️ Sistema: Revista no listada en base de datos local. Evaluar estrictamente por el formato del texto, instituciones y editorial."

    if tipo_busqueda == "Libros" and paper.get("tipo_doc") in ["book", "book-chapter"]:
        return True, "[📚 Libro Nativo]"

    inst_str = ", ".join(paper.get("instituciones", [])) if paper.get("instituciones") else "No especificadas"
    fondos_str = ", ".join(paper.get("fondos", [])) if paper.get("fondos") else "No especificados"

    decision, motivo = agente_aduanero(
        paper.get("fuente_nombre") or "Desconocida",
        paper.get("editorial") or "Desconocida",
        impacto,
        paper.get("tipo_doc") or "article",
        inst_str,
        fondos_str,
        paper.get("abstract") or "",
        validacion_sistema,
        modelo_pesado,
    )

    return (True, f"[🧠 Aduana de Integridad: {motivo}]") if decision == "Aprobar" else (False, motivo)


# =====================================================================
# 📝 ESCRITURA EN DOSSIER (registro de rechazados)
# =====================================================================
def registrar_rechazado_dossier(ruta_dossier, titulo, motivo):
    with open(ruta_dossier, "a", encoding="utf-8") as f:
        f.write(f"### 🔴 RECHAZADO: {titulo}\n")
        f.write(f"* ❌ {motivo}\n\n---\n")


# =====================================================================
# 🚀 FUNCIÓN PRINCIPAL
# =====================================================================
def main():
    parser = argparse.ArgumentParser(
        description="Tool Aduana: Inspector de Integridad Científica para Literature Scout"
    )
    parser.add_argument(
        "--workspace_dir",
        required=True,
        help="Ruta física de la sub-área, ej: ./Proyectos/Proyecto_X/Busqueda_Y",
    )
    parser.add_argument(
        "--aduana_global_path", required=True, help="Ruta al archivo central aduana_global_cache.json"
    )
    parser.add_argument("--scimago_csv_path", required=True, help="Ruta al archivo CSV de Scimago")
    parser.add_argument(
        "--scimago_level", default="Q1", choices=["Q1", "Q2"], help="Nivel de cuartil Scimago (default: Q1)"
    )
    parser.add_argument(
        "--candidates_file",
        required=True,
        help="Ruta al archivo JSON temporal con candidatos de tool_scout.py",
    )
    parser.add_argument(
        "--doc_type", required=True, choices=["Papers", "Libros", "Reviews"], help="Tipo de documento"
    )
    parser.add_argument(
        "--validador_libros",
        default="3",
        choices=["1", "2", "3"],
        help="Criterio de validación para libros (default: 3)",
    )
    parser.add_argument(
        "--model",
        default=get_settings().ollama_model,
        help="Nombre del modelo Ollama (configurable via OLLAMA_MODEL)",
    )

    args = parser.parse_args()

    # ----------------------------------------------------------------
    # 📂 RESOLVER RUTAS DENTRO DEL WORKSPACE (coordinación con tool_workspace.py)
    # ----------------------------------------------------------------
    ruta_memoria_local = os.path.join(args.workspace_dir, "memoria_local.json")
    ruta_dossier = os.path.join(args.workspace_dir, "dossier_investigacion.md")

    # ----------------------------------------------------------------
    # 📂 CARGAR MEMORIAS
    # ----------------------------------------------------------------
    log(f"📂 [ADUANA] Workspace: {args.workspace_dir}")
    aduana_global = cargar_memoria(args.aduana_global_path)
    memoria_local = cargar_memoria(ruta_memoria_local)
    log(f"📂 [ADUANA] Aduana global cargada: {len(aduana_global)} entradas")
    log(f"📂 [ADUANA] Memoria local cargada: {len(memoria_local)} entradas")

    # ----------------------------------------------------------------
    # 📋 CARGAR CANDIDATOS DE tool_scout.py
    # ----------------------------------------------------------------
    if not os.path.exists(args.candidates_file):
        log(f"❌ [ADUANA] Archivo de candidatos no encontrado: {args.candidates_file}")
        print(json.dumps([]))
        sys.exit(1)

    try:
        with open(args.candidates_file, "r", encoding="utf-8-sig") as f:
            candidatos = json.load(f)
    except Exception as e:
        log(f"❌ [ADUANA] Error al leer el archivo de candidatos: {e}")
        print(json.dumps([]))
        sys.exit(1)

    log(f"📋 [ADUANA] {len(candidatos)} candidatos recibidos de tool_scout.py")

    # ----------------------------------------------------------------
    # 📊 CARGAR BASE SCIMAGO
    # ----------------------------------------------------------------
    issn_set = cargar_base_scimago(args.scimago_csv_path, args.scimago_level)

    # ----------------------------------------------------------------
    # ⚙️ PRE-CALENTAR OLLAMA
    # ----------------------------------------------------------------
    precargar_y_monitorear(args.model)

    # ----------------------------------------------------------------
    # 🔄 PROCESAMIENTO EN CASCADA
    # ----------------------------------------------------------------
    candidatos_aprobados = []
    stats = {"bypass_global": 0, "bypass_libro": 0, "aprobados_llm": 0, "rechazados": 0}

    log(f"\n🚦 [ADUANA] Iniciando inspección de {len(candidatos)} candidatos...\n")

    for idx, paper in enumerate(candidatos):
        id_g = paper.get("id", "")
        titulo = paper.get("titulo", "Sin Título")
        doi = paper.get("doi", "")

        log(f"   [{idx + 1}/{len(candidatos)}] 🔎 Inspeccionando: {titulo[:70]}...")

        # ── PASO 1: Bypass por caché global Aduana_Aprobado ──────────
        entrada_global = aduana_global.get(id_g, {})
        if entrada_global.get("estado") == "Aduana_Aprobado":
            log("      ⚡ [ESTACIÓN 2] Bypass instantáneo (ya aprobado en caché global).")
            candidatos_aprobados.append(paper)
            stats["bypass_global"] += 1
            continue

        # ── PASO 2: Bypass automático por tipo Libro ─────────────────
        if args.doc_type == "Libros" and paper.get("tipo_doc") in ["book", "book-chapter"]:
            log("      📚 [ESTACIÓN 2] Bypass automático: Libro nativo detectado.")
            aduana_global[id_g] = {"estado": "Aduana_Aprobado", "motivo": "[📚 Libro Nativo]", "doi": doi}
            candidatos_aprobados.append(paper)
            stats["bypass_libro"] += 1
            continue

        # ── PASO 3: Filtro aduanero inteligente con Ollama ───────────
        aprobado, motivo = filtro_aduanero_inteligente(
            paper, issn_set, args.doc_type, args.validador_libros, args.model
        )

        if aprobado:
            log(f"      ✅ APROBADO | {motivo}")
            aduana_global[id_g] = {"estado": "Aduana_Aprobado", "motivo": motivo, "doi": doi}
            candidatos_aprobados.append(paper)
            stats["aprobados_llm"] += 1
        else:
            log(f"      ❌ RECHAZADO | {motivo}")

            # Persistencia inmediata en aduana global
            aduana_global[id_g] = {"estado": "Aduana_Rechazado", "motivo": motivo, "doi": doi}

            # Persistencia inmediata en memoria local de la sub-área
            memoria_local[id_g] = {
                "estado": "Rechazado",
                "motivo": f"Aduana: {motivo}",
                "titulo": titulo,
                "doi": doi,
            }

            # Append directo al dossier de investigación
            registrar_rechazado_dossier(ruta_dossier, titulo, motivo)

            stats["rechazados"] += 1

    # ----------------------------------------------------------------
    # 💾 GUARDAR ARCHIVOS ACTUALIZADOS
    # ----------------------------------------------------------------
    guardar_memoria(args.aduana_global_path, aduana_global)
    guardar_memoria(ruta_memoria_local, memoria_local)

    # ----------------------------------------------------------------
    # 📊 RESUMEN FINAL A STDERR
    # ----------------------------------------------------------------
    total = len(candidatos)
    aprobados_total = len(candidatos_aprobados)
    log(f"\n{'=' * 60}")
    log("🏁 [ADUANA] INSPECCIÓN COMPLETADA")
    log(f"   Total procesados  : {total}")
    log(f"   ⚡ Bypass global  : {stats['bypass_global']}")
    log(f"   📚 Bypass libros  : {stats['bypass_libro']}")
    log(f"   ✅ Aprobados (LLM): {stats['aprobados_llm']}")
    log(f"   ❌ Rechazados     : {stats['rechazados']}")
    log(f"   📤 Entregados     : {aprobados_total}")
    log(f"{'=' * 60}")

    # ----------------------------------------------------------------
    # 📤 OUTPUT FINAL: ÚNICAMENTE el JSON en stdout
    # ----------------------------------------------------------------
    print(json.dumps(candidatos_aprobados))


if __name__ == "__main__":
    run_cli(main)
