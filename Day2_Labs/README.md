# Day 2 - Retrieval evaluation and agent frameworks

| Module | Command | What to show |
|---|---|---|
| 7 Hybrid evaluation | `python module7_hybrid_eval.py` | Vector vs hybrid vs routed: Hit@1, Hit@3, MRR |
| 8 RAG agent | `python module8_rag_agent.py` | Agent decides when to search; no search for small talk |
| 9 LangGraph | `python module9_langgraph.py` | research -> write_email nodes with timings |
| 9 CrewAI | `python module9_crewai.py` | Same task as a crew; more calls and tokens |
| 10 Harness | `python module10_harness.py` | Loop with step limit, timeouts and a log |

> Windows edition. From the top folder: `.venv\Scripts\Activate.ps1`, then `cd` into this folder. Setup and troubleshooting: `..\README.md`.

## Exercises (A files)

After each module, open its exercise file and complete the TODOs. Check your work offline with
`--check`; run it without `--check` to use your extension for real.

| Module | Exercise file | You add |
|---|---|---|
| 7 | `module7A_new_metric.py` | a new query type, a new metric, and a tunable hybrid search. |
| 8 | `module8A_agent_new_tools.py` | give the RAG agent tools it can combine with the documents. |
| 9 | `module9A_review_loop.py` | add a reviewer node and a revision loop to the LangGraph flow. |
| 10 | `module10A_harness_limits.py` | add two more safety limits to the harness. |
