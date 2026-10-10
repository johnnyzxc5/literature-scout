import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.config import get_settings, redact
from tools.common import run_cli

import os
import sys
import json
import time
import argparse
import requests
import urllib.parse

# =====================================================================
# 🔑 CREDENCIALES Y CONSTANTES
# =====================================================================
SEMANTIC_API_KEY = get_settings().semantic_key
OPENALEX_API_KEY = get_settings().openalex_key

MAX_PAGES = 10  # Límite de seguridad: máximo de páginas a consultar
TARGET_CANDIDATES = 50  # Umbral mínimo de candidatos para romper el bucle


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


# =====================================================================
# 🌐 CONSTRUCCIÓN DE URL (lógica idéntica a scout_openalex.py)
# =====================================================================
def construir_url_busqueda(termino_expandido, tipo_busqueda, anio_inicio, anio_fin, modo_busqueda, pagina=1):
    """Motor de construcción de URL con paginación tradicional para preservar la Relevancia."""
    url_base = "https://api.openalex.org/works"
    busqueda_url = urllib.parse.quote(termino_expandido)
    filtros = []

    if tipo_busqueda == "Libros":
        filtros.append("type:book|book-chapter")
    elif tipo_busqueda == "Reviews":
        filtros.append("type:review")
    else:
        filtros.append("type:article|preprint|dissertation")

    filtros.append(f"publication_year:{anio_inicio}-{anio_fin}")
    filtro_str = ",".join(filtros)

    campos_select = (
        "id,title,cited_by_count,publication_year,type,primary_location,"
        "authorships,doi,topics,keywords,abstract_inverted_index,"
        "open_access,funders,referenced_works"
    )

    parametro_busqueda = "search.semantic" if modo_busqueda == "Semantica" else "search"
    limite_paginas = 50 if modo_busqueda == "Semantica" else 100

    return (
        f"{url_base}?{parametro_busqueda}={busqueda_url}"
        f"&filter={filtro_str}&select={campos_select}"
        f"&api_key={OPENALEX_API_KEY}&page={pagina}&per_page={limite_paginas}"
    )


# =====================================================================
# 🌍 FETCH DE UNA PÁGINA DE OPENALEX
# =====================================================================
def fetch_pagina_openalex(url, pagina):
    """Realiza la petición HTTP con reintentos exponenciales. Retorna (datos_json | None, es_vacio)."""
    for intento in range(5):
        try:
            respuesta = requests.get(url, timeout=20)
            if respuesta.status_code == 200:
                return respuesta.json(), False
            elif respuesta.status_code in [429, 500, 502, 503, 504]:
                delay = 2**intento
                log(f"   ⚠️ [OALEX] API saturada ({respuesta.status_code}). Reintentando en {delay}s...")
                time.sleep(delay)
                continue
            else:
                log(
                    f"   🛑 [OALEX] Error Fatal de OpenAlex (Status {respuesta.status_code}): {respuesta.text}"
                )
                return None, True
        except Exception as e:
            if intento == 4:
                log(f"   🛑 [OALEX] Excepción persistente tras 5 intentos: {e}")
                return None, True
            time.sleep(2**intento)
    return None, True


# =====================================================================
# 🔍 PROCESAMIENTO DE UNA PÁGINA (filtrado + extracción de candidatos)
# =====================================================================
def procesar_pagina(
    resultados_crudos, tipo_busqueda, citas_minimas, memoria_local, aduana_global, reevaluar_rechazados
):
    """
    Aplica el filtrado asimétrico fiel a scout_openalex.py usando los historiales
    cargados desde memoria_local.json y aduana_global_cache.json.

    Reglas de descarte estricto:
    1. ID en aduana_global con estado 'Aduana_Rechazado' → descarte inmediato (salvo reevaluar).
    2. ID en memoria_local con estado 'Aceptado' → descarte (ya procesado).
    3. ID en memoria_local con estado 'Rechazado' → descarte SOLO si reevaluar_rechazados es False.
    4. Filtro asimétrico nativo: citas < mínimas si no es preprint.
    5. El rango de años solicitado también aplica a los preprints.
    """
    candidatos_nuevos = []
    descartados = {
        "historial_rechazado": 0,
        "bypass_local_aceptado": 0,
        "citas": 0,
        "preprint": 0,
        "aduana_rechazados": 0,
    }

    for paper in resultados_crudos:
        id_g = paper.get("id")

        # --- Filtro Global: aduana rechazada ---
        entrada_global = aduana_global.get(id_g, {})
        if entrada_global.get("estado") == "Aduana_Rechazado":
            if not reevaluar_rechazados:
                descartados["aduana_rechazados"] += 1
                continue

        # --- Filtro Local: memoria de esta sub-área ---
        entrada_local = memoria_local.get(id_g, {})
        estado_local = entrada_local.get("estado")
        if estado_local == "Aceptado":
            descartados["bypass_local_aceptado"] += 1
            continue
        if estado_local == "Rechazado" and not reevaluar_rechazados:
            descartados["historial_rechazado"] += 1
            continue

        # --- Filtro asimétrico nativo (idéntico a scout_openalex.py) ---
        citas = paper.get("cited_by_count") or 0
        tipo_doc = paper.get("type") or "article"

        if tipo_busqueda in ["Papers", "Reviews"] and tipo_doc != "preprint" and citas < citas_minimas:
            descartados["citas"] += 1
            continue
        # --- Extracción de campos (llaves idénticas al dict de scout_openalex.py) ---
        doi_original = paper.get("doi") or ""
        source = (paper.get("primary_location") or {}).get("source") or {}
        fuente_nombre = source.get("display_name") or "Fuente Desconocida"
        fuente_tipo = source.get("type") or "unknown"
        instituciones = list(
            set(
                [
                    inst.get("display_name")
                    for auth in paper.get("authorships") or []
                    for inst in auth.get("institutions") or []
                    if inst.get("display_name")
                ]
            )
        )

        abstract_raw = paper.get("abstract_inverted_index") or {}
        positions = [(position, word) for word, indices in abstract_raw.items() for position in indices]
        abstract_limpio = " ".join(word for _, word in sorted(positions))

        kw_list = [k.get("display_name") for k in paper.get("keywords") or [] if k.get("display_name")]
        top_list = [t.get("display_name") for t in paper.get("topics") or [] if t.get("display_name")]
        keywords_completos = list(dict.fromkeys(kw_list + top_list))

        if not abstract_limpio:
            abstract_limpio = f"[ÍNDICE SINTÉTICO] Temas: {', '.join(keywords_completos[:15]) if keywords_completos else 'Datos no disponibles'}."

        candidatos_nuevos.append(
            {
                "id": id_g,
                "titulo": paper.get("title") or "Sin Título",
                "autores": [
                    a.get("author", {}).get("display_name") or "" for a in paper.get("authorships") or []
                ],
                "anio": paper.get("publication_year") or 0,
                "doi": doi_original,
                "abstract": abstract_limpio,
                "citas": citas,
                "tipo_doc": tipo_doc,
                "fuente_tipo": fuente_tipo,
                "issns": [str(i).replace("-", "").strip() for i in source.get("issn") or []],
                "impacto_oa": (source.get("summary_stats") or {}).get("2yr_mean_citedness") or 0.0,
                "fuente_nombre": fuente_nombre,
                "editorial": source.get("host_organization_name") or "Editorial Desconocida",
                "instituciones": instituciones,
                "fondos": list(
                    set([f.get("display_name") for f in paper.get("funders") or [] if f.get("display_name")])
                ),
                "keywords": keywords_completos,
                "referencias_raw_ids": paper.get("referenced_works") or [],
                # Variables preparadas para la Cinta Transportadora
                "rescate_semantic": False,
                "rescate_fallido": "[ÍNDICE SINTÉTICO]" in abstract_limpio,
                "referencias_dois": [],
                "metricas_premium": {},
            }
        )

    t_desc = sum(descartados.values())
    if t_desc > 0:
        log(
            f"   ✂️ [FILTRO PREVIO]: {t_desc} eliminados "
            f"(Citas: {descartados['citas']}, Historial Rechazos: {descartados['historial_rechazado']}, "
            f"Bypass Aceptados: {descartados['bypass_local_aceptado']}, "
            f"Basura Previa: {descartados['aduana_rechazados']}, Preprints Antiguos: {descartados['preprint']})"
        )

    return candidatos_nuevos


# =====================================================================
# 📦 ENRIQUECIMIENTO SEMÁNTICO EN LOTE (POST-BATCH)
# =====================================================================
def cosechar_premium_semantic_batch(lista_dois, api_key=""):
    """Llamada Masiva POST Batch: obtiene Abstract, Métricas Premium y TLDR en una sola petición."""
    if not lista_dois:
        return {}

    dois_formateados = []
    for doi in lista_dois:
        clean_doi = doi.lower().replace("https://doi.org/", "").replace("http://doi.org/", "").strip()
        dois_formateados.append(f"DOI:{clean_doi}")

    url = (
        "https://api.semanticscholar.org/graph/v1/paper/batch"
        "?fields=abstract,venue,journal,authors.affiliations,influentialCitationCount,tldr"
    )
    headers = {"x-api-key": api_key} if api_key else {}
    resultados_batch = {}

    try:
        res = requests.post(url, headers=headers, json={"ids": dois_formateados}, timeout=30)
        if res.status_code == 200:
            data = res.json()
            for index, paper_s2 in enumerate(data):
                doi_original_dict = lista_dois[index].lower()
                if not paper_s2:
                    continue

                abstract = paper_s2.get("abstract") or ""
                venue = paper_s2.get("venue") or ""
                journal = paper_s2.get("journal") or {}
                journal_name = journal.get("name", "") if isinstance(journal, dict) else ""
                fuente = journal_name if journal_name else venue

                afiliaciones = []
                for author in paper_s2.get("authors", []):
                    for affil in author.get("affiliations", []):
                        if affil:
                            afiliaciones.append(affil)

                resultados_batch[doi_original_dict] = {
                    "abstract": abstract,
                    "fuente": fuente,
                    "afiliaciones": list(set(afiliaciones)),
                    "influentialCitationCount": paper_s2.get("influentialCitationCount", 0),
                    "citationVelocity": 0,
                    "tldr": paper_s2.get("tldr", {}).get("text", "") if paper_s2.get("tldr") else "",
                }
        else:
            log(f"      ⚠️ [SST] Error API Lotes (Batch): Status {res.status_code} - {res.text}")
    except Exception as e:
        log(f"      ⚠️ [SST] Excepción en llamada masiva por lotes: {e}")

    return resultados_batch


def fusionar_datos_premium(candidatos, batch_data):
    """Inyecta los datos de Semantic Scholar en cada candidato donde sea relevante."""
    for paper in candidatos:
        doi_key = (paper.get("doi") or "").lower()
        datos_s2 = batch_data.get(doi_key)
        if not datos_s2:
            continue

        # Reemplazar abstract vacío o sintético
        abstract_s2 = datos_s2.get("abstract", "")
        if abstract_s2 and (not paper["abstract"] or "[ÍNDICE SINTÉTICO]" in paper["abstract"]):
            paper["abstract"] = abstract_s2
            paper["rescate_semantic"] = True
            paper["rescate_fallido"] = False

        # Enriquecer fuente_nombre si estaba vacía
        if datos_s2.get("fuente") and paper["fuente_nombre"] == "Fuente Desconocida":
            paper["fuente_nombre"] = datos_s2["fuente"]

        # Fusionar instituciones con afiliaciones de S2
        if datos_s2.get("afiliaciones"):
            paper["instituciones"] = list(set(paper["instituciones"] + datos_s2["afiliaciones"]))

        # Métricas premium
        paper["metricas_premium"] = {
            "influentialCitationCount": datos_s2.get("influentialCitationCount", 0),
            "citationVelocity": datos_s2.get("citationVelocity", 0),
            "tldr": datos_s2.get("tldr", ""),
        }

    return candidatos


# =====================================================================
# 🚀 FUNCIÓN PRINCIPAL
# =====================================================================
def main():
    parser = argparse.ArgumentParser(
        description="Scout Tool: Buscador autónomo de candidatos para Literature Scout"
    )
    parser.add_argument(
        "--workspace_dir",
        required=True,
        help="Ruta física de la sub-área, ej: ./Proyectos/Proyecto_X/Busqueda_Y",
    )
    parser.add_argument(
        "--aduana_global_path", required=True, help="Ruta al archivo aduana_global_cache.json"
    )
    parser.add_argument("--query", required=True, help="Términos o tema de búsqueda")
    parser.add_argument("--start_year", required=True, help="Año de inicio (ej: 2020)")
    parser.add_argument("--end_year", required=True, help="Año de fin (ej: 2026)")
    parser.add_argument("--min_citations", required=True, type=int, help="Mínimo de citas exigido")
    parser.add_argument(
        "--doc_type", required=True, choices=["Papers", "Libros", "Reviews"], help="Tipo de documento"
    )
    parser.add_argument("--mode", required=True, choices=["Semantica", "Exacta"], help="Motor de búsqueda")
    parser.add_argument(
        "--reevaluate_local", required=True, help="True o False: dar segunda oportunidad a rechazados locales"
    )
    parser.add_argument(
        "--target_candidates", type=int, default=50, help="Umbral mínimo de candidatos para romper el bucle"
    )
    parser.add_argument(
        "--max_pages", type=int, default=10, help="Límite de seguridad: máximo de páginas a consultar"
    )

    args = parser.parse_args()
    if not OPENALEX_API_KEY:
        raise ValueError("Set OPENALEX_API_KEY in your own .env before searching")
    if args.target_candidates <= 0 or args.max_pages <= 0 or args.min_citations < 0:
        parser.error("target_candidates/max_pages must be positive and min_citations nonnegative")
    if int(args.start_year) > int(args.end_year):
        parser.error("start_year must not exceed end_year")

    # Parsear el booleano de reevaluación
    reevaluar_rechazados = args.reevaluate_local.strip().lower() in ("true", "1", "yes")
    target_candidates = args.target_candidates
    max_pages = args.max_pages

    # ----------------------------------------------------------------
    # 📂 CARGAR MEMORIAS
    # ----------------------------------------------------------------
    ruta_memoria_local = os.path.join(args.workspace_dir, "memoria_local.json")
    memoria_local = cargar_memoria(ruta_memoria_local)
    aduana_global = cargar_memoria(args.aduana_global_path)

    log(f"📂 [SCOUT] Workspace: {args.workspace_dir}")
    log(f"📂 [SCOUT] Memoria local cargada: {len(memoria_local)} entradas")
    log(f"📂 [SCOUT] Aduana global cargada: {len(aduana_global)} entradas")
    log(
        f"🔍 [SCOUT] Query: '{args.query}' | Tipo: {args.doc_type} | Modo: {args.mode} | Años: {args.start_year}-{args.end_year} | Citas mín.: {args.min_citations} | Candidatos Obj.: {target_candidates} | Páginas Max: {max_pages}"
    )

    # ----------------------------------------------------------------
    # 🔄 BUCLE DE AUTOPAGINACIÓN
    # ----------------------------------------------------------------
    candidatos_acumulados = []
    pagina_actual = 1

    while True:
        # Condición de parada C: límite máximo de páginas
        if pagina_actual > max_pages:
            log(f"🛑 [SCOUT] Límite de seguridad alcanzado ({max_pages} páginas). Deteniendo.")
            break

        url = construir_url_busqueda(
            args.query, args.doc_type, args.start_year, args.end_year, args.mode, pagina_actual
        )

        log(
            f"\n🌍 [SCOUT] Desplegando en OpenAlex (Motor: {args.mode}): '{args.query[:60]}...' (Página {pagina_actual})..."
        )
        datos, es_error_fatal = fetch_pagina_openalex(url, pagina_actual)

        # Condición de parada B (error fatal o sin resultados)
        if es_error_fatal or datos is None:
            log(f"🛑 [SCOUT] Sin datos válidos en página {pagina_actual}. Deteniendo.")
            raise RuntimeError("OpenAlex request failed; search is incomplete")

        resultados_crudos = datos.get("results", [])

        if pagina_actual == 1:
            total_oa = datos.get("meta", {}).get("count", 0)
            log(
                f"   📊 [ESTADÍSTICA]: OpenAlex reporta un total de {total_oa} documentos para esta consulta."
            )

        # Condición de parada B (página vacía)
        if not resultados_crudos:
            log(f"   📭 [SCOUT] Página {pagina_actual} vacía. OpenAlex agotado para esta consulta.")
            break

        nuevos = procesar_pagina(
            resultados_crudos,
            args.doc_type,
            args.min_citations,
            memoria_local,
            aduana_global,
            reevaluar_rechazados,
        )
        seen = {paper["id"] for paper in candidatos_acumulados}
        candidatos_acumulados.extend(
            paper for paper in nuevos if paper["id"] not in seen and not seen.add(paper["id"])
        )

        log(
            f"   ✅ [SCOUT] Página {pagina_actual}: +{len(nuevos)} candidatos → Total acumulado: {len(candidatos_acumulados)}"
        )

        # Condición de parada A: umbral de candidatos alcanzado
        if len(candidatos_acumulados) >= target_candidates:
            candidatos_acumulados = candidatos_acumulados[:target_candidates]
            log(
                f"🎯 [SCOUT] Umbral de {target_candidates} candidatos alcanzado. Truncando a {target_candidates} y deteniendo paginación."
            )
            break

        pagina_actual += 1
        time.sleep(1.0 if args.mode == "Semantica" else 0.5)  # Rate limit: semantic=1 req/seg

    # ----------------------------------------------------------------
    # 📦 ENRIQUECIMIENTO SEMÁNTICO EN LOTE (POST-BATCH)
    # ----------------------------------------------------------------
    if candidatos_acumulados:
        log(
            f"\n🧬 [SCOUT] Iniciando enriquecimiento semántico en lote para {len(candidatos_acumulados)} candidatos..."
        )
        dois_para_batch = [p["doi"] for p in candidatos_acumulados if p.get("doi")]

        if dois_para_batch and SEMANTIC_API_KEY:
            batch_data = cosechar_premium_semantic_batch(dois_para_batch, SEMANTIC_API_KEY)
            candidatos_acumulados = fusionar_datos_premium(candidatos_acumulados, batch_data)
            rescatados = sum(1 for p in candidatos_acumulados if p.get("rescate_semantic"))
            log(
                f"   ✅ [BATCH] Enriquecimiento completado. Abstracts rescatados: {rescatados}/{len(dois_para_batch)}"
            )
        else:
            log("   ⚠️ [BATCH] No DOI or SEMANTIC_SCHOLAR_API_KEY; skipping optional enrichment.")
    else:
        log("   ⚠️ [SCOUT] Sin candidatos acumulados. No hay nada que enriquecer.")

    log(f"\n🏁 [SCOUT] Finalizado. Total de candidatos entregados: {len(candidatos_acumulados)}")

    # ----------------------------------------------------------------
    # 📤 OUTPUT FINAL: ÚNICAMENTE el JSON en stdout
    # ----------------------------------------------------------------
    print(json.dumps(candidatos_acumulados))


if __name__ == "__main__":
    run_cli(main)
