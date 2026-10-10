import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.config import get_settings, notebook_client, redact
from tools.common import run_cli, write_json
from tools import llm as local_llm

import os
import sys
import json
import re
import importlib.util
import time
import asyncio
import argparse
import requests
import urllib.parse

# =====================================================================
# 🔑 CREDENCIALES
# =====================================================================
SEMANTIC_API_KEY = get_settings().semantic_key


# =====================================================================
# 🖨️ LOGGING (todo a stderr, stdout reservado para JSON final)
# =====================================================================
def log(msg):
    print(redact(msg), file=sys.stderr)


# =====================================================================
# 📂 GESTIÓN DE MEMORIAS INTERNAS
# =====================================================================
def cargar_memoria(ruta_json):
    """Carga de forma segura un archivo JSON. Retorna {} en caso de fallo."""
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
# ☁️ ORÁCULO NOTEBOOKLM — Adaptado para notebook_ids externos
# =====================================================================
class OraculoNotebookLM:
    """
    Adaptación de OraculoNotebookLM para tool_judge.py.
    Se inicializa con la lista de notebook_ids pasada por argumento,
    sin menú interactivo. No inicia sesiones automáticamente.
    """

    def __init__(self, notebook_ids: list):
        self.activo = False
        self.notebook_ids = notebook_ids  # Lista de IDs de cuadernos recibidos por CLI
        self.ruta_resumenes = str(get_settings().summaries_path)
        self.resumenes = self._cargar_resumenes()
        if not notebook_ids:
            return

        self.activo = importlib.util.find_spec("notebooklm") is not None
        if not self.activo:
            log("NotebookLM integration not installed; continuing without optional oracle.")

    def _cargar_resumenes(self):
        if os.path.exists(self.ruta_resumenes):
            try:
                with open(self.ruta_resumenes, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def generar_menu_para_juez(self):
        """Genera el texto de contexto de cuadernos disponibles para el prompt del Juez.
        IMPORTANTE: No expone los IDs crudos al LLM para evitar que los copie en sus preguntas."""
        if not self.activo or not self.notebook_ids:
            return "No hay cuadernos teóricos vinculados."
        texto = ""
        for i, c_id in enumerate(self.notebook_ids, 1):
            resumen = self.resumenes.get(c_id, "Teoría general no especificada.")
            texto += f"- Oracle Notebook #{i}: {resumen}\n"
        return texto

    @staticmethod
    def _limpiar_pregunta(pregunta):
        """Elimina IDs de cuadernos y frases innecesarias que el LLM pueda haber pegado."""
        import re

        # Eliminar patrones como 'in notebook <uuid>' o 'notebook #1' etc.
        pregunta = re.sub(r"\bin\s+notebook\s+[a-f0-9\-]{10,}", "", pregunta, flags=re.IGNORECASE)
        pregunta = re.sub(r"\bnotebook\s+#?\d+", "", pregunta, flags=re.IGNORECASE)
        pregunta = re.sub(r"[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}", "", pregunta)
        # Limpiar signos de interrogación dobles y espacios extra
        pregunta = re.sub(r"\?+", "?", pregunta)
        pregunta = re.sub(r"\s{2,}", " ", pregunta).strip().rstrip("?") + "?"
        return pregunta

    @staticmethod
    def _truncar_respuesta(texto, max_chars=3000):
        """Trunca la respuesta del Oracle para no desbordar el contexto del LLM.
        3000 chars ≈ 750-900 tokens, suficiente para dar contexto sin saturar."""
        if len(texto) <= max_chars:
            return texto
        return texto[:max_chars].rsplit(".", 1)[0] + ". [... respuesta truncada por longitud]"

    def consultar(self, pregunta):
        """Consulta asíncrona a todos los cuadernos vinculados y devuelve respuesta concatenada.
        Limpia la pregunta de IDs y trunca respuestas muy largas."""
        if not self.activo or not self.notebook_ids:
            return "Oráculo inactivo o sin cuadernos configurados."

        pregunta_limpia = self._limpiar_pregunta(pregunta)
        log(f"      📤 [ORÁCULO] Pregunta limpia enviada: {pregunta_limpia}")

        async def fetch_answers():
            respuestas = ""
            try:
                async with notebook_client() as client:
                    for i, c_id in enumerate(self.notebook_ids, 1):
                        try:
                            res = await client.chat.ask(c_id, pregunta_limpia)
                            res_texto = getattr(res, "answer", getattr(res, "text", str(res)))
                            # Truncar respuestas individuales
                            res_texto = self._truncar_respuesta(res_texto)
                            respuestas += f"[Oracle Notebook #{i}]:\n{res_texto}\n\n"
                        except Exception as e:
                            respuestas += f"[Oracle Notebook #{i} - Error]: {redact(e)}\n"
            except Exception:
                # Optional evidence is unavailable; do not log in during screening.
                log("NotebookLM unavailable. Run notebooklm login explicitly before retrying.")
                respuestas = "[ORACLE UNAVAILABLE] No additional theoretical evidence was obtained."
            return respuestas.strip()

        return asyncio.run(fetch_answers())


# =====================================================================
# 🔍 RAYOS X: SNIPPET SEMANTIC SCHOLAR (fidelidad exacta de scout_openalex.py)
# =====================================================================
def buscar_snippet_semantic_scholar(doi, query, api_key=""):
    """Búsqueda de fragmentos por Rayos X en el cuerpo del paper."""
    if not doi:
        return None
    clean_doi = doi.lower().replace("https://doi.org/", "").replace("http://doi.org/", "").strip()

    query_encoded = urllib.parse.quote(query)
    url = f"https://api.semanticscholar.org/graph/v1/snippet/search?query={query_encoded}&paperIds=DOI:{clean_doi}&limit=1"
    headers = {"x-api-key": api_key} if api_key else {}

    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            data = res.json()
            matches = data.get("data", [])
            if matches and len(matches) > 0:
                snippet_info = matches[0].get("snippet", {})
                text = snippet_info.get("text", "")
                section = snippet_info.get("section", "Sección no especificada")
                if text:
                    return f"(Sección: {section}) {text}"
    except Exception:
        pass
    return None


# =====================================================================
# ⚙️ OLLAMA: PRE-CALENTAMIENTO Y MONITOREO DE VRAM (fidelidad exacta)
# =====================================================================
def precargar_y_monitorear(nombre_modelo):
    local_llm.warm_model(nombre_modelo)


# =====================================================================
# 🧠 AGENTE JUEZ (blindaje XML exacto, 3 iteraciones, DOUBT + SNIPPET)
# =====================================================================
def agente_juez(titulo, contexto_xml, banderas_rojas, campo_estudio, modelo_pesado, oraculo, doi=""):
    # pyrefly: ignore [missing-import]
    from tools import llm as ollama

    info_adicional = ""
    contexto_actual = contexto_xml
    snippet_guardado = ""
    mapa_cuadernos = oraculo.generar_menu_para_juez()

    for intento in range(3):
        prompt = f"""You are a Peer Reviewer in '{campo_estudio}'.
        [RED FLAGS]: {banderas_rojas}

        [DOCUMENT CONTEXT (XML Format)]:
        {contexto_actual}

        [AVAILABLE THEORETICAL ORACLE NOTEBOOKS]:
        {mapa_cuadernos}

        {f"[ORACLE FEEDBACK TO YOUR PREVIOUS DOUBT]: {info_adicional}" if info_adicional else ""}

        CRITICAL RULES:
        1. TITLE CONTEXT: You MUST take the <title> into account. If the title explicitly addresses the RED FLAGS (e.g., mentions "Robust MPC" or "Fault-Tolerant"), consider this as strong evidence, even if the abstract is brief.
        2. SNIPPET SYNTAX: If you use 'NEED_SNIPPET', your query MUST be plain natural language, 1 to 4 words maximum. NO boolean operators (AND, OR). NO quotes. NO parentheses. Example: 'disturbance rejection'.

        Evaluate the document against the RED FLAGS. You have THREE options. REPLY STRICTLY WITH TWO LINES.

        Option 1: If you have enough info to APPROVE or REJECT.
        Line 1: 'Approve' or 'Reject'
        Line 2: Explanation.

        Option 2: If the abstract mentions a theory/method and you are UNSURE, ask the Theoretical Oracle.
        Line 1: 'DOUBT'
        Line 2: [Your specific theoretical question in plain English. Do NOT include notebook IDs, numbers, or codes.]

        Option 3: If the abstract is too vague to make a decision but seems promising, request an X-Ray search inside the full PDF body.
        Line 1: 'NEED_SNIPPET'
        Line 2: [1 to 4 words maximum. PLAIN TEXT ONLY]
        """
        try:
            res = ollama.generate(model=modelo_pesado, prompt=prompt, options=None)
            lineas = [l.strip() for l in res["response"].strip().split("\n") if l.strip()]

            if len(lineas) >= 2:
                accion = lineas[0].upper()
                mensaje = lineas[1].replace("Line 2:", "").strip()

                if "DOUBT" in accion and intento < 2:
                    if oraculo.activo and oraculo.notebook_ids:
                        log("\n      🚨 [ALERTA DE ORÁCULO]: El Juez detectó una duda teórica.")
                        log(f"      🤔 [PREGUNTA DEL JUEZ]: {mensaje}")
                        info_adicional = oraculo.consultar(mensaje)
                        if "inactivo" in info_adicional.lower() or "sin cuadernos" in info_adicional.lower():
                            log(
                                "      ⚠️ [ORÁCULO] Sin cuadernos vinculados — no se consultó NotebookLM. Reevaluando sin contexto adicional...\n"
                            )
                        else:
                            log(
                                "      ✅ [RESPUESTA INYECTADA]: NotebookLM ha proporcionado el contexto. Reevaluando...\n"
                            )
                        continue
                    else:
                        log(
                            "\n      ⚠️ [ORÁCULO] Juez tuvo duda pero no hay cuadernos vinculados. Forzando decisión final..."
                        )
                        contexto_actual += "\n\n<system_alarm>NO ORACLE AVAILABLE. YOU MUST NOW MAKE A FINAL DECISION (APPROVE OR REJECT) BASED STRICTLY ON THE AVAILABLE INFORMATION. DO NOT EXPRESS DOUBT AGAIN.</system_alarm>"
                        continue

                if "NEED_SNIPPET" in accion and intento < 2:
                    query_limpia = re.sub(r"[^a-zA-Z0-9\s-]", "", mensaje)
                    query_limpia = (
                        query_limpia.replace("AND", "").replace("OR", "").replace("NOT", "").strip()
                    )
                    query_limpia = " ".join(query_limpia.split()[:4])

                    log("\n      🔍 [RAYOS X]: Inspeccionando interior del PDF...")
                    log(f"      🎯 [BÚSQUEDA SANEADA]: '{query_limpia}'")
                    snippet_text = buscar_snippet_semantic_scholar(doi, query_limpia, SEMANTIC_API_KEY)
                    time.sleep(1.1)

                    if snippet_text:
                        log("      ✅ [SNIPPET ENCONTRADO]: Fragmento añadido al contexto.")
                        snippet_guardado = f"(Buscando '{query_limpia}'): {snippet_text}"
                        contexto_actual += f"\n\n<body_snippet_discovered_by_system>\n{snippet_text}\n</body_snippet_discovered_by_system>"
                    else:
                        log("      ⚠️ [SNIPPET NO DISPONIBLE]: No additional provider snippet available.")
                        contexto_actual += "\n\n<system_alarm>SNIPPET SEARCH FAILED. NO ADDITIONAL FULL-TEXT EVIDENCE WAS OBTAINED. YOU MUST NOW MAKE A FINAL DECISION (APPROVE OR REJECT) BASED STRICTLY ON THE TITLE AND ABSTRACT ABOVE. DO NOT REQUEST ANOTHER SNIPPET.</system_alarm>"

                    log("      🔄 Reevaluando con nueva evidencia...")
                    continue

                if accion not in ("APPROVE", "REJECT"):
                    continue
                propuesta = "Aprobar" if accion == "APPROVE" else "Rechazar"
                return propuesta, mensaje, snippet_guardado
        except Exception as error:
            raise RuntimeError("Local inference failed; no decision was recorded") from error

    raise RuntimeError("Invalid relevance decision format; no rejection was recorded")


# =====================================================================
# 🗂️ AGENTE TAXÓNOMO (Eje A: Ajuste Estratégico / Eje B: Prestigio)
# =====================================================================
def agente_taxonomo(paper, campo_estudio, subarea, modelo_pesado, contexto_xml):
    # pyrefly: ignore [missing-import]
    from tools import llm as ollama

    instituciones_str = (
        ", ".join(paper.get("instituciones", [])) if paper.get("instituciones") else "No especificadas"
    )
    fondos_str = ", ".join(paper.get("fondos", [])) if paper.get("fondos") else "No especificados"
    premium = paper.get("metricas_premium", {})
    influyentes = premium.get("influentialCitationCount", 0)
    velocidad = premium.get("citationVelocity", 0)

    prompt = f"""You are a Research Taxonomist in '{campo_estudio}'. The specific sub-area of this search is '{subarea}'.
    Evaluate the overall priority of this paper using a 2-Axis Matrix:
    Axis A (Strategic Fit): Justify if it is Crucial, Complementary, or Peripheral to the specific sub-area '{subarea}'.
    Axis B (Scientific Standing): Based on venue, institutions, funding, and influential citations, strictly assign ONE of these exact levels: 'ELITE', 'HIGH STANDARD', or 'STANDARD ACADEMIC'. No extra text.

    Metrics for Evaluation:
    Total Citations: {paper.get("citas", 0)} | Influential Citations: {influyentes} | Velocity: {velocidad}
    Institutions: {instituciones_str} | Funding: {fondos_str}

    [DOCUMENT CONTEXT (XML Format)]:
    {contexto_xml}

    Output ONLY ONE of these exact Priority levels for Line 1:
    'CRITICAL PRIORITY', 'HIGH PRIORITY', 'MEDIUM PRIORITY', or 'LOW PRIORITY'.

    REPLY STRICTLY WITH THREE LINES:
    Line 1: [Priority Level]
    Line 2: [Axis A - Strategic Fit Justification]
    Line 3: [Axis B - Exact Scientific Standing Level (ELITE, HIGH STANDARD, or STANDARD ACADEMIC)]"""

    try:
        res = ollama.generate(model=modelo_pesado, prompt=prompt, options=None)
        lineas = [l.strip() for l in res["response"].strip().split("\n") if l.strip()]

        if len(lineas) < 3:
            raise ValueError("Invalid priority classification format")
        prio = "LOW PRIORITY"
        ajuste = "Error de mapeo en Ajuste."
        prestigio = "STANDARD ACADEMIC"

        if len(lineas) >= 1:
            prio_raw = lineas[0].upper()
            if "CRITICAL" in prio_raw:
                prio = "CRITICAL PRIORITY"
            elif "HIGH" in prio_raw:
                prio = "HIGH PRIORITY"
            elif "MEDIUM" in prio_raw:
                prio = "MEDIUM PRIORITY"
            else:
                prio = "LOW PRIORITY"

        if len(lineas) >= 2:
            ajuste = lineas[1].replace("Line 2:", "").replace("Axis A:", "").strip()

        if len(lineas) >= 3:
            eje_b_raw = lineas[2].upper()
            if "ELITE" in eje_b_raw:
                prestigio = "ELITE"
            elif "HIGH STANDARD" in eje_b_raw:
                prestigio = "HIGH STANDARD"
            else:
                prestigio = "STANDARD ACADEMIC"

        return prio, ajuste, prestigio
    except Exception as error:
        raise RuntimeError("Local inference failed; no decision was recorded") from error

    return "LOW PRIORITY", "System mapping error.", "STANDARD ACADEMIC"


# =====================================================================
# ⚖️ AGENTE DE SEGUNDA REVISION (firma definitiva)
# =====================================================================
def agente_auditor(contexto_xml, propuesta_juez, banderas_rojas, campo_estudio, modelo_pesado):
    # pyrefly: ignore [missing-import]
    from tools import llm as ollama

    prompt = f"""Second reviewer for {campo_estudio}.
    [JUDGE'S DECISION]: {propuesta_juez}
    [RED FLAGS]: {banderas_rojas}

    [EVALUATED CONTEXT (XML Format)]:
    {contexto_xml}

    REPLY STRICTLY WITH TWO LINES:
    Line 1: 'Approved' or 'Rejected'
    Line 2: Justification."""
    try:
        res = ollama.generate(model=modelo_pesado, prompt=prompt, options=None)
        lineas = [l.strip() for l in res["response"].strip().split("\n") if l.strip()]
        if len(lineas) >= 2 and lineas[0].strip().lower() in ("approved", "rejected"):
            dec = "Aprobado" if lineas[0].strip().lower() == "approved" else "Rechazado"
            return dec, lineas[1].replace("Line 2:", "").strip()
    except Exception as error:
        raise RuntimeError("Local inference failed; no decision was recorded") from error
    raise RuntimeError("Invalid second-review decision format; no rejection was recorded")


# =====================================================================
# 📝 AGENTE ARCHIVISTA (escribe bloque Markdown de aprobados)
# =====================================================================
def agente_archivista(
    paper, motivo_juez, prio, ajuste, prestigio, critica_auditor, ruta_dossier, snippet_guardado=""
):
    instituciones_str = (
        ", ".join(paper.get("instituciones", [])) if paper.get("instituciones") else "No especificadas"
    )
    premium = paper.get("metricas_premium", {})
    influyentes = premium.get("influentialCitationCount", 0)
    velocidad = premium.get("citationVelocity", 0)

    with open(ruta_dossier, "a", encoding="utf-8") as f:
        f.write(f"### 🟢 ACEPTADO: {paper.get('titulo', 'Sin Título')}\n")
        f.write(
            f"* **Autores:** {', '.join(paper.get('autores', [])[:3])} et al. | **Año:** {paper.get('anio', 'N/A')}\n"
        )
        f.write(f"* **Procedencia:** {instituciones_str}\n")
        f.write(
            f"* **Métricas Premium:** {paper.get('citas', 0)} citas totales | {influyentes} Citas Influyentes | Velocidad: {velocidad}\n"
        )
        f.write(f"* **Prioridad de Lectura:** {prio.upper()}\n")
        f.write(f"    * *Ajuste Estratégico (Eje A):* {ajuste}\n")
        f.write(f"    * *Prestigio Científico (Eje B):* {prestigio}\n")
        if snippet_guardado:
            f.write(f"* **🔍 Rescate por Rayos X:** {snippet_guardado}\n")
        f.write(f"* **Análisis Juez:** {motivo_juez}\n")
        f.write(f"* **Auditor:** {critica_auditor}\n")
        f.write(f"* **URL/DOI:** {paper.get('doi', '')}\n\n---\n")


# =====================================================================
# 🚀 FUNCIÓN PRINCIPAL
# =====================================================================
def main():
    parser = argparse.ArgumentParser(
        description="Tool Judge: Tribunal Cognitivo unificado para Literature Scout"
    )
    parser.add_argument(
        "--workspace_dir", required=True, help="Ruta de la sub-área (inicializada por tool_workspace.py)"
    )
    parser.add_argument(
        "--aduana_global_path", required=True, help="Ruta al archivo central aduana_global_cache.json"
    )
    parser.add_argument(
        "--approved_candidates_file",
        required=True,
        help="JSON temporal con candidatos aprobados por tool_aduana.py",
    )
    parser.add_argument(
        "--campo_estudio", required=True, help="Campo de estudio principal, ej: 'Robótica Geométrica'"
    )
    parser.add_argument("--banderas_rojas", required=True, help="Criterios de rechazo en inglés para el Juez")
    parser.add_argument("--notebook_ids", default="", help="IDs de NotebookLM separados por comas (opcional)")
    parser.add_argument(
        "--model", default=get_settings().ollama_model, help="Modelo Ollama (configurable via OLLAMA_MODEL)"
    )
    parser.add_argument(
        "--cuota",
        type=int,
        default=10,
        help="Número máximo de documentos aceptados antes de detener la inferencia",
    )

    args = parser.parse_args()

    # ── Parsear notebook_ids ──────────────────────────────────────────
    notebook_ids = (
        [nid.strip() for nid in args.notebook_ids.split(",") if nid.strip()] if args.notebook_ids else []
    )

    # ── Resolver rutas del workspace (coordinación con tool_workspace.py) ──
    ruta_memoria_local = os.path.join(args.workspace_dir, "memoria_local.json")
    ruta_dossier = os.path.join(args.workspace_dir, "dossier_investigacion.md")

    # ── Sub-área (nombre limpio para el Taxónomo) ─────────────────────
    subarea = os.path.basename(args.workspace_dir).replace("Busqueda_", "").replace("_", " ")

    # ── Cargar memorias ───────────────────────────────────────────────
    log(f"📂 [JUEZ] Workspace: {args.workspace_dir}")
    memoria_local = cargar_memoria(ruta_memoria_local)
    aduana_global = cargar_memoria(args.aduana_global_path)
    log(
        f"📂 [JUEZ] Memoria local: {len(memoria_local)} entradas | Aduana global: {len(aduana_global)} entradas"
    )

    # ── Cargar candidatos aprobados de tool_aduana.py ─────────────────
    if not os.path.exists(args.approved_candidates_file):
        log(f"❌ [JUEZ] Archivo de candidatos no encontrado: {args.approved_candidates_file}")
        print(json.dumps([]))
        sys.exit(1)

    try:
        with open(args.approved_candidates_file, "r", encoding="utf-8-sig") as f:
            candidatos = json.load(f)
    except Exception as e:
        log(f"❌ [JUEZ] Error al leer candidatos: {e}")
        print(json.dumps([]))
        sys.exit(1)

    log(f"📋 [JUEZ] {len(candidatos)} candidatos recibidos de tool_aduana.py")

    # ── Inicializar Oráculo ───────────────────────────────────────────
    oraculo = OraculoNotebookLM(notebook_ids)
    if oraculo.activo and notebook_ids:
        log(f"   ☁️ [ORÁCULO] Cuadernos vinculados: {len(notebook_ids)}")
    else:
        log("   ⚠️ [ORÁCULO] Operando sin cuadernos teóricos en la nube.")

    # ── Pre-calentar Ollama ───────────────────────────────────────────
    precargar_y_monitorear(args.model)

    # ── TRIBUNAL EN CASCADA ───────────────────────────────────────────
    papers_aceptados = []
    stats = {"aprobados": 0, "rechazados_juez": 0, "rechazados_auditor": 0}

    log(f"\n⚖️ [JUEZ] Iniciando tribunal para {len(candidatos)} candidatos...\n")

    for idx, paper in enumerate(candidatos):
        if stats["aprobados"] >= args.cuota:
            log(
                f"\n🛑 [JUEZ] Cuota máxima de {args.cuota} documentos alcanzada. Deteniendo inferencia tempranamente."
            )
            break

        id_g = paper.get("id", "")
        titulo = paper.get("titulo", "Sin Título")
        doi = paper.get("doi", "")

        log(f"\n{'─' * 60}")
        log(f"   [{idx + 1}/{len(candidatos)}] 🔬 Evaluando: {titulo[:70]}...")

        # Construir contexto XML para el prompt (estructura idéntica al original)
        contexto_xml = f"""<title>{titulo}</title>
<abstract>{paper.get("abstract", "")}</abstract>
<year>{paper.get("anio", "")}</year>
<venue>{paper.get("fuente_nombre", "")}</venue>
<publisher>{paper.get("editorial", "")}</publisher>
<type>{paper.get("tipo_doc", "")}</type>
<citations>{paper.get("citas", 0)}</citations>
<doi>{doi}</doi>
<keywords>{", ".join(paper.get("keywords", [])[:10])}</keywords>"""

        # ── AGENTE JUEZ ───────────────────────────────────────────────
        log(f"      🧠 [JUEZ] Evaluando con modelo '{args.model}'...")
        propuesta_juez, motivo_juez, snippet_guardado = agente_juez(
            titulo, contexto_xml, args.banderas_rojas, args.campo_estudio, args.model, oraculo, doi
        )
        log(f"      📋 [JUEZ] Propuesta: {propuesta_juez} | {motivo_juez[:100]}")

        if propuesta_juez == "Rechazar":
            # Persistencia inmediata — RECHAZO del Juez
            memoria_local[id_g] = {
                "estado": "Rechazado",
                "motivo": f"Juez: {motivo_juez}",
                "titulo": titulo,
                "doi": doi,
            }
            with open(ruta_dossier, "a", encoding="utf-8") as f:
                f.write(f"### 🔴 RECHAZADO: {titulo}\n* ❌ Juez: {motivo_juez}\n\n---\n")
            stats["rechazados_juez"] += 1
            log("      ❌ [JUEZ] Rechazado. Registrado en disco.")
            continue

        # ── AGENTE TAXÓNOMO ───────────────────────────────────────────
        log("      🗂️  [TAXÓNOMO] Clasificando prioridad...")
        prio, ajuste, prestigio = agente_taxonomo(
            paper, args.campo_estudio, subarea, args.model, contexto_xml
        )
        log(f"      📊 [TAXÓNOMO] {prio} | Eje B: {prestigio}")

        # ── AGENTE DE SEGUNDA REVISION ─────────────────────────────────────
        log("      ⚖️  [AUDITOR] Evaluando una segunda revisión...")
        veredicto_auditor, critica_auditor = agente_auditor(
            contexto_xml, propuesta_juez, args.banderas_rojas, args.campo_estudio, args.model
        )
        log(f"      📋 [AUDITOR] Veredicto: {veredicto_auditor} | {critica_auditor[:100]}")

        if veredicto_auditor == "Rechazado":
            # Persistencia inmediata — RECHAZO del Auditor
            memoria_local[id_g] = {
                "estado": "Rechazado",
                "motivo": f"Segunda revisión: {critica_auditor}",
                "titulo": titulo,
                "doi": doi,
            }
            with open(ruta_dossier, "a", encoding="utf-8") as f:
                f.write(f"### 🔴 RECHAZADO: {titulo}\n* ❌ Segunda revisión: {critica_auditor}\n\n---\n")
            stats["rechazados_auditor"] += 1
            log("      ❌ [AUDITOR] Rechazado. Registrado en disco.")
            continue

        # ── APROBADO — Persistencia inmediata ────────────────────────
        emoji_prio = (
            "🔥" if "CRITICAL" in prio else "⚡" if "HIGH" in prio else "🟡" if "MEDIUM" in prio else "⚪"
        )
        log(f"      ✅ APROBADO {emoji_prio} [{prio}]")

        # Guardar en memoria local con todos los datos
        memoria_local[id_g] = {
            "estado": "Aceptado",
            "titulo": titulo,
            "doi": doi,
            "anio": paper.get("anio"),
            "citas": paper.get("citas"),
            "prioridad": prio,
            "ajuste_estrategico": ajuste,
            "prestigio": prestigio,
            "motivo_juez": motivo_juez,
            "critica_auditor": critica_auditor,
            "metricas_premium": paper.get("metricas_premium", {}),
        }

        # Escribir bloque Markdown formateado en dossier
        agente_archivista(
            paper, motivo_juez, prio, ajuste, prestigio, critica_auditor, ruta_dossier, snippet_guardado
        )

        # Enriquecer el objeto paper con los datos del tribunal antes de añadirlo a la salida
        paper_enriquecido = dict(paper)
        paper_enriquecido.update(
            {
                "prioridad": prio,
                "ajuste_estrategico": ajuste,
                "prestigio": prestigio,
                "motivo_juez": motivo_juez,
                "critica_auditor": critica_auditor,
                "snippet_rayosx": snippet_guardado,
            }
        )
        papers_aceptados.append(paper_enriquecido)
        stats["aprobados"] += 1

    # ── Guardar memorias actualizadas ─────────────────────────────────
    guardar_memoria(ruta_memoria_local, memoria_local)

    # ── Resumen final a stderr ────────────────────────────────────────
    total = len(candidatos)
    log(f"\n{'=' * 60}")
    log("🏁 [JUEZ] TRIBUNAL COMPLETADO")
    log(f"   Total procesados        : {total}")
    log(f"   ✅ Aprobados finales    : {stats['aprobados']}")
    log(f"   ❌ Rechazados por Juez  : {stats['rechazados_juez']}")
    log(f"   ❌ Rechazados por Auditor: {stats['rechazados_auditor']}")
    log(f"{'=' * 60}")

    # ── OUTPUT FINAL: ÚNICAMENTE el JSON en stdout ────────────────────
    print(json.dumps(papers_aceptados))


if __name__ == "__main__":
    run_cli(main)
