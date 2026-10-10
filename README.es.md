# Literature Scout

**Un kit de investigación bibliográfica para personas y agentes de IA.** Busca artículos con OpenAlex, enriquece los metadatos con Semantic Scholar y evalúa candidatos con tu propio modelo de Ollama. Puedes exportar a Zotero y consultar tus cuadernos de NotebookLM.

Incluye herramientas de terminal, nueve herramientas MCP, siete skills, documentación e instalación para Windows, macOS y Linux. Cada usuario configura sus propias credenciales. La interfaz es CLI/MCP.

## Instalación en Windows

```powershell
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

En macOS/Linux usa `sh scripts/bootstrap.sh`. El instalador crea `.venv` y `.env`, instala las integraciones y ejecuta una demostración con datos ficticios. Conserva cualquier `.env` existente. No inicia sesiones ni descarga modelos.

## Configuración y primera búsqueda

Rellena `OPENALEX_API_KEY` en tu `.env`. Instala [Ollama](https://ollama.com/download), ejecútalo y descarga el modelo que hayas elegido en `OLLAMA_MODEL`. Puedes cambiarlo según tu hardware.

```powershell
ollama pull qwen3:8b
.venv\Scripts\lit-scout.exe doctor --online
.venv\Scripts\lit-scout.exe run --project "Revision control" --search "Control geometrico" --query "structure preserving control" --start_year 2020 --end_year 2026 --cuota 5 --campo_estudio "Control geometrico"
```

Los resultados, las decisiones sugeridas y el dossier quedan en `data/projects/`. Revisa las decisiones del modelo: se basan en metadatos recuperados y no sustituyen una revisión científica ni implementan por sí solas una revisión sistemática completa.

Zotero requiere tu `ZOTERO_LIBRARY_ID`, `ZOTERO_LIBRARY_TYPE` y `ZOTERO_API_KEY`, además de `--zotero`. NotebookLM es opcional y usa tu propia sesión mediante una biblioteca no oficial. Sus cookies nunca deben subirse al repositorio. No necesitas las cuentas del autor.

## Uso con un agente

Puedes pedirle:

> Lee AGENTS.md y la skill install-literature-scout. Instala el proyecto, prueba la demostración sin conexión y ayúdame a configurar mis propias claves sin mostrarlas en el chat.

Las skills están en `.agents/skills/`. Las [instrucciones de agentes](docs/agents.md) explican cómo instalarlas para otros entornos. La [documentación principal](README.md) incluye ejemplos, arquitectura, configuración MCP y detalles de las integraciones.

Licencia [MIT](LICENSE). Los modelos, servicios y conjuntos de datos externos mantienen sus propias condiciones.
