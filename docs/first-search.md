# Your first search, step by step

We will look for papers about this question: *what can a robot arm do when one of its motors fails?*

Before you start, follow the [installation](../README.md#try-it-without-any-account) and check that `lit-scout doctor --online` answers `ready`.

## 1. Describe what you want

You talk to two readers, and each one needs something different.

**OpenAlex** looks for words. Give it the words that would be in the title of a good paper:

```text
fault tolerant control robot manipulator
```

**The model** reads. Tell it what you would tell a colleague who is helping you: what your field is, and what makes a paper useless for you. The program calls these reasons *banderas rojas*, red flags:

```text
Exclude papers that only detect the failure and do not control the robot.
Exclude mobile robots and drones.
```

Good red flags are specific. *Exclude bad papers* does not help anybody.

## 2. Run it

Everything goes in one line. The options with Spanish names come from the first version of the program.

```sh
lit-scout run --project "Robot failures" --search "Weak motors" --query "fault tolerant control robot manipulator" --start_year 2018 --end_year 2026 --cuota 5 --campo_estudio "Robot control" --banderas_rojas "Exclude papers that only detect the failure and do not control the robot. Exclude mobile robots and drones."
```

| Option | What to write |
|---|---|
| `--project`, `--search` | Two names for your folders: the project, and this search inside it |
| `--query` | The words for OpenAlex |
| `--start_year`, `--end_year` | The years |
| `--cuota` | How many papers you want to keep, at most |
| `--campo_estudio` | Your field. The model judges the papers as a reviewer of this field |
| `--banderas_rojas` | What makes you discard a paper |

`lit-scout run --help` lists the rest.

## 3. What happens inside

1. **Search.** It asks OpenAlex and takes the first results that you have not seen before.
2. **Is it a serious source?** The model looks at the journal, the publisher, the institutions and the abstract, and discards what looks like spam or a predatory journal. It does not judge the topic yet. In the files, this step is called *aduana*, customs.
3. **Is it about your topic?** The model reads the title and the abstract with your red flags at hand. If the abstract is not clear, it can ask Semantic Scholar for a fragment of the text, or ask your NotebookLM notebooks if you connected them.
4. **How important is it for you?** It gives each paper a reading priority.
5. **Second review.** The same model reads the paper again with the first decision in front of it, and it can reject it.

It stops when it has as many papers as you asked for, or when it has examined all the candidates.

## 4. Read the result

Open the file `dossier_investigacion.md` in `data/projects/Proyecto_Robot_failures/Busqueda_Weak_motors/`. Each paper has a block like this one. The paper is invented, and the format is the real one:

```text
### 🟢 ACEPTADO: Slowing down a robot arm when a motor fails
* **Autores:** A. Example, B. Example et al. | **Año:** 2024
* **Procedencia:** Example University
* **Métricas Premium:** 12 citas totales | 2 Citas Influyentes | Velocidad: 4
* **Prioridad de Lectura:** HIGH PRIORITY
    * *Ajuste Estratégico (Eje A):* Crucial: it treats the same failure.
    * *Prestigio Científico (Eje B):* STANDARD ACADEMIC
* **Análisis Juez:** The controller changes the plan when a motor gets weaker, which is the topic of the search.
* **Auditor:** The abstract describes a controller and a test with a failure.
* **URL/DOI:** https://doi.org/10.0000/example-1
```

| In the file | It means |
|---|---|
| 🟢 ACEPTADO / 🔴 RECHAZADO | Kept / discarded |
| Prioridad de Lectura | Which ones to read first: critical, high, medium or low |
| Ajuste Estratégico | How well it fits your search |
| Prestigio Científico | What the model thinks of the journal, the institutions and the citations. It is not a measure of quality |
| Análisis Juez | Why it kept the paper, or why not |
| Auditor | What the second review said |

Begin with the reasons and not with the priorities. **Read the discarded ones too.** If a paper that you wanted is there, the reason will tell you which of your red flags was too strict.

If an abstract was not available, the program gives the model a list of topics instead. It marks those cases with `[ÍNDICE SINTÉTICO]` in `scout_candidatos.json`. Do not trust them much, because the model has seen almost nothing of the paper.

## 5. Search again

A first search is almost never the good one. Change the words or the red flags and run it again:

* **It remembers.** A paper that it already kept or discarded in this search does not come back. To give the discarded ones a second chance, add `--reevaluate_local True`.
* **It can look further.** By default it examines twice as many papers as you want to keep, so with `--cuota 5` it examines 10. With `--target_candidates 40` it examines up to 40. It reads three pages of results, and `--max_pages` changes that.
* **It can search by meaning.** With `--mode Semantica`, OpenAlex looks for texts with a similar meaning and not for the same words.
* **It takes time.** Your computer reads the papers one by one. Start with a few.

## 6. Decide

For each paper that matters, open it and read it. The model has read an abstract, and it can sound very sure and be wrong.

When you are happy with the list, `judge_final.json` has it in a format for other programs, and `--zotero` can send it to your library. [Tools and files](tools.md) describes every file.
