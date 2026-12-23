# Literature Scout

[English](README.md)

**Buscas un tema y aparecen cientos de artículos. ¿Cuáles merecen tu tiempo?**

Literature Scout hace la primera pasada por ti. Busca en [OpenAlex](https://openalex.org), y un modelo de lenguaje que funciona en tu propia computadora lee cada título y cada resumen. De cada artículo escribe si lo conservó o no, y por qué. Después tú lees las razones y decides.

```mermaid
flowchart LR
    A[Describes<br>lo que buscas] --> B[Búsqueda en<br>OpenAlex]
    B --> C{¿Parece una<br>fuente seria?}
    C -- sí --> D{¿Trata de<br>tu tema?}
    D -- sí --> E{¿Una segunda<br>revisión coincide?}
    E -- sí --> F[Lista con prioridades<br>y razones]
    C -- no --> G[Descartado,<br>con la razón]
    D -- no --> G
    E -- no --> G
```

Funciona en Windows, macOS y Linux, desde la terminal o desde un agente de IA.

## Pruébalo sin ninguna cuenta

Necesitas Python 3.10 o posterior y Git.

```powershell
# Windows
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

```sh
# macOS / Linux
git clone https://github.com/johnnyzxc5/literature-scout.git
cd literature-scout
sh scripts/bootstrap.sh
```

Esto instala todo dentro de la carpeta y ejecuta una demostración con un artículo inventado, que no se conecta a ningún servicio. Al terminar, abre `data/projects/Proyecto_Demo/Busqueda_Synthetic_literature/`: son los mismos archivos que deja una búsqueda real. Si ya tenías un archivo `.env`, lo conserva.

## Tu primera búsqueda real

Necesitas dos cosas, y las dos son tuyas: una [clave de OpenAlex](https://openalex.org/settings/api) y un modelo en [Ollama](https://ollama.com/download).

1. Escribe tu clave en el archivo `.env`, después de `OPENALEX_API_KEY=`.
2. Abre Ollama y descarga el modelo. El ejemplo usa Qwen3 8B, y puedes elegir otro que vaya bien en tu computadora.
3. Comprueba que todo está listo y busca:

```powershell
ollama pull qwen3:8b
.venv\Scripts\lit-scout.exe doctor --online
.venv\Scripts\lit-scout.exe run --project "Revision control" --search "Control geometrico" --query "structure preserving control" --start_year 2020 --end_year 2026 --cuota 5 --campo_estudio "Control geometrico" --banderas_rojas "Descarta aplicaciones de otros campos. Exige una contribucion clara de control."
```

En macOS y Linux escribe `.venv/bin/lit-scout`.

| Opción | Qué escribir |
|---|---|
| `--project`, `--search` | Dos nombres para tus carpetas: el proyecto y esta búsqueda |
| `--query` | Las palabras para OpenAlex, mejor en inglés |
| `--start_year`, `--end_year` | Los años |
| `--cuota` | Cuántos artículos quieres conservar como máximo |
| `--campo_estudio` | Tu campo. El modelo juzga como un revisor de ese campo |
| `--banderas_rojas` | Lo que hace que descartes un artículo. Cuanto más concreto, mejor |

El resultado queda en `data/projects/`. Empieza por `dossier_investigacion.md` y **lee también los descartados**: si ahí está un artículo que querías, la razón te dirá qué bandera roja era demasiado estricta. La [guía paso a paso](docs/first-search.md), en inglés, explica cada parte.

## Lo que no hace

* No lee el artículo completo. Decide con el título, el resumen y datos como el año, la revista y las citas. Si el resumen no es claro, puede pedir a Semantic Scholar un fragmento del texto.
* No lo mira todo. Si pides 5 artículos, examina 10 como máximo. Con `--target_candidates 40` examina hasta 40.
* Sus respuestas son sugerencias y puede equivocarse en los dos sentidos. La segunda revisión usa el mismo modelo, así que no es la opinión de otro experto.
* No es una revisión sistemática completa, como PRISMA. Puede ayudarte con el primer paso de una.

## Qué más puede hacer

* **Zotero:** guarda los artículos elegidos en tu biblioteca. Necesita `ZOTERO_LIBRARY_ID`, `ZOTERO_LIBRARY_TYPE` y `ZOTERO_API_KEY`, y que añadas `--zotero` cada vez.
* **NotebookLM:** consulta tus cuadernos cuando el modelo tiene una duda. Usa tu propia sesión mediante una biblioteca no oficial. Sus cookies nunca deben subirse al repositorio.
* **Agentes de IA:** incluye siete skills y nueve herramientas MCP de solo lectura.

Nunca escribe en tu Zotero ni en tu NotebookLM si no se lo pides en ese comando. Guardar tus claves no basta.

Si prefieres que lo instale tu agente, dile:

> Lee AGENTS.md y la skill install-literature-scout. Instala el proyecto, prueba la demostración sin conexión y ayúdame a configurar mis propias claves sin mostrarlas en el chat.

El [README principal](README.md) enlaza toda la documentación, que está en inglés. Licencia [MIT](LICENSE). Los modelos, los servicios y los datos externos tienen sus propias condiciones.
