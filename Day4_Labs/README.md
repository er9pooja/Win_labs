# Day 4 - Trust boundaries, coordination and MCP

| Module | Command | What to show |
|---|---|---|
| 19 Trust boundaries | `python module19_trust_boundary.py` then `python module19_trust_boundary.py --real` | Dangerous calls BLOCKED by scope/argument rules; with Azure, Prompt Shields filter the jailbreak |
| 20 Two-agent workflow | `cd module20_workflow; python wf_requester.py; cd ..` | `input_required`, approval step, shared task record, timeout of a silent peer |
| Milestone: A2A bus | `cd milestone_a2a; python milestone_check.py; cd ..` | PASS/FAIL checklist |
| 21 MCP basics | `cd module21_mcp; python mcp_client.py; cd ..` | Discovery, schemas, JSON-RPC call, clean error |
| 22 Retrieval over MCP | `cd module22_retrieval_mcp; python retrieval_mcp_client.py; cd ..` | Tool + resources + prompt, scoping, bearer tokens (401) |
| 23 Tool discovery | `cd module23_discovery; python discovering_agent.py; cd ..` | Allowlist, shadowing denied, run-time gate |

> Windows edition. From the top folder: `.venv\Scripts\Activate.ps1`, then `cd` into this folder. Setup and troubleshooting: `..\README.md`.

## Exercises (A files)

After each module, open its exercise file and complete the TODOs. Check your work offline with
`--check`; run it without `--check` to use your extension for real.

| Module | Exercise file | You add |
|---|---|---|
| 19 | `module19A_new_skill_and_dlp.py` | extend ops-agent's trust boundary with a new skill and a data-loss rule. |
| 20 | `module20_workflow/module20A_cost_centre.py` | one more round of back-and-forth in the hotel-claim workflow. |
| 21 | `module21_mcp/module21A_more_tools.py` | grow the MCP server - a second tool, a resource, and input validation. |
| 22 | `module22_retrieval_mcp/module22A_glossary_server.py` | build a second MCP server with all three primitives, scoped per caller. |
| 23 | `module23_discovery/module23A_poisoning_scan.py` | catch poisoned and changed tools at discovery time. |
