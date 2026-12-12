# Day 5 - Memory, context engineering and graphs

Before each new group: `python module26_long_term_memory.py --reset`

| Module | Command | What to show |
|---|---|---|
| 25 Session memory | `python module25_session_memory.py`, then `--no-memory` | Recall and cached lookup vs forgetting |
| 26 Long-term memory | `python module26_long_term_memory.py`, then `--session 2` | New process recalls facts; password refused |
| 27 Dynamic context | `python module27_dynamic_context.py`, `--static`, `--budget 120` | Fewer tokens with dynamic context; trimming |
| 28 Benchmark | `python module28_memory_context_benchmark.py --library 40` | Enhanced beats baseline on quality and cost per correct answer |
| 29 Graph traversal | `python module29_graph_traversal.py --draw` | 7 queries; open `asset_graph.png` |
| 30 Graph + vector | `python module30_graph_and_vector.py` | Which retrieval path per question |
| Milestone | `python milestone_day5_check.py` | 11 checks + `milestone_day5_report.md` |

> Windows edition. From the top folder: `.venv\Scripts\Activate.ps1`, then `cd` into this folder. Setup and troubleshooting: `..\README.md`.

## Exercises (A files)

After each module, open its exercise file and complete the TODOs. Check your work offline with
`--check`; run it without `--check` to use your extension for real.

| Module | Exercise file | You add |
|---|---|---|
| 25 | `module25A_cache_ttl.py` | session memory whose cached results go stale, plus memory statistics. |
| 26 | `module26A_memory_hygiene.py` | stricter memory hygiene before anything is saved for future sessions. |
| 27 | `module27A_context_policy.py` | a smarter context-assembly policy. |
| 28 | `module28A_benchmark_checks.py` | richer automatic answer checks, and a new benchmark session. |
| 29 | `module29A_graph_extend.py` | add a new service to the IT-estate graph and write two new traversal queries. |
| 30 | `module30A_router_and_tool.py` | a new graph question type, and a keyword router that stops missing graph questions. |
