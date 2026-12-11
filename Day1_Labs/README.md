# Day 1 - LLM foundations, tool calling, LangChain, RAG

| Module | Command | What to show |
|---|---|---|
| 1 First call | `python module1_first_call.py` | Vague vs precise prompt, token counts |
| 2 Structured output | `python module2_structured_output.py` | Validated object; failures show the reason and are retried |
| 3 Tool calling | `python module3_tool_calling.py` | Calculator used only for maths; "ignore the tool" still uses it |
| 4 Agent (Milestone 1) | `python module4_agent.py` | Two tools chained, typed answer, honest `not_found` |
| 5 Vector search | `python module5_simple.py` | 6 chunks, 384 dimensions, distances, grounded answer |
| 6 RAG with citations | `python module6_rag_citations.py` | `[1]` citations; "could not find" for parental leave |

> Windows edition. From the top folder: `.venv\Scripts\Activate.ps1`, then `cd` into this folder. Setup and troubleshooting: `..\README.md`.

## Exercises (A files)

After each module, open its exercise file and complete the TODOs. Check your work offline with
`--check`; run it without `--check` to use your extension for real.

| Module | Exercise file | You add |
|---|---|---|
| 1 | `module1A_prompt_cost.py` | build better prompts and put a price on every call. |
| 2 | `module2A_more_fields.py` | add fields and a business rule to the structured output. |
| 3 | `module3A_second_tool.py` | give the model a SECOND tool and dispatch calls by name. |
| 4 | `module4A_more_agent_tools.py` | give the order agent two new tools with business rules inside them. |
| 5 | `module5A_filter_threshold.py` | add a document, search inside ONE source, and drop weak matches. |
| 6 | `module6A_citation_guard.py` | make the RAG answer's citations trustworthy. |
