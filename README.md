# AI Engineering & Agentic AI Program - Windows Labs

Runs natively on Windows (VM or laptop) with VS Code and PowerShell. No Linux, WSL, Docker or NVIDIA OpenShell.

Not included (they need Linux sandboxes): Day 2 Modules 11-12, Day 3 Modules 13-16 and the Day 3 milestone,
Day 4 Module 24 and the MCP milestone. Teach those from the slides.

## Prerequisites

| Install | Command (PowerShell) | Needed for |
|---|---|---|
| Python 3.12 | `winget install -e --id Python.Python.3.12` | All labs |
| VS Code + Python extension | `winget install -e --id Microsoft.VisualStudioCode` | All labs |
| Memurai (Redis for Windows) | `winget install -e --id Memurai.MemuraiDeveloper` (as administrator) | Day 3 Module 18, Day 4 Module 20 + A2A milestone, Day 7 Module 42, Day 8 |

Once, so Python prints symbols such as `->` and currency signs: `setx PYTHONUTF8 1` (then open a new terminal).

## Setup (once, from this folder)

```powershell
cd C:\course\Windows_Labs                     # where you unzipped this folder
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt               # 10-20 minutes

py -3.12 -m venv proxyenv                      # LiteLLM proxy, Days 6-8 (separate on purpose)
proxyenv\Scripts\python -m pip install -r requirements-proxy.txt

Copy-Item .env.example .env
code .env                                      # fill in endpoint, key, deployment
```

One `.env` in this folder serves every lab: each lab looks for `.env` in its own folder, then in the parent folders.

If your deployment is not `gpt-5.2-1`, also change `model: openai/gpt-5.2-1` in `Day6_Labs\litellm_config.yaml`,
`Day6_Labs\milestone\litellm_config.yaml`, `Day7_Labs\litellm_config.yaml` and `Day8_Labs\litellm_config.yaml`.

In VS Code: **File -> Open Folder** -> this folder, then **F1 -> Python: Select Interpreter -> `.venv\Scripts\python.exe`**.

## Every session

```powershell
cd C:\course\Windows_Labs
.venv\Scripts\Activate.ps1                    # prompt starts with (.venv)
cd Day1_Labs                                   # change the day
python module1_first_call.py
```

The first Day 1 Module 5 or 6 run downloads the embedding model (about 130 MB) once.

## Day 1 - LLM foundations, tool calling, LangChain, RAG

| Module | Command | What to show |
|---|---|---|
| 1 First call | `python module1_first_call.py` | Vague vs precise prompt, token counts |
| 2 Structured output | `python module2_structured_output.py` | Validated object; failures show the reason and are retried |
| 3 Tool calling | `python module3_tool_calling.py` | Calculator used only for maths; "ignore the tool" still uses it |
| 4 Agent (Milestone 1) | `python module4_agent.py` | Two tools chained, typed answer, honest `not_found` |
| 5 Vector search | `python module5_simple.py` | 6 chunks, 384 dimensions, distances, grounded answer |
| 6 RAG with citations | `python module6_rag_citations.py` | `[1]` citations; "could not find" for parental leave |

## Day 2 - Retrieval evaluation and agent frameworks

| Module | Command | What to show |
|---|---|---|
| 7 Hybrid evaluation | `python module7_hybrid_eval.py` | Vector vs hybrid vs routed: Hit@1, Hit@3, MRR |
| 8 RAG agent | `python module8_rag_agent.py` | Agent decides when to search; no search for small talk |
| 9 LangGraph | `python module9_langgraph.py` | research -> write_email nodes with timings |
| 9 CrewAI | `python module9_crewai.py` | Same task as a crew; more calls and tokens |
| 10 Harness | `python module10_harness.py` | Loop with step limit, timeouts and a log |

## Day 3 - Agent-to-agent communication

| Module | Command | What to show |
|---|---|---|
| 17 A2A | `cd module17_a2a; python a2a_requester.py; cd ..` | Sync + async tasks, unknown skill rejected, bad signatures and replay rejected |
| 18 A2A bus (Memurai) | `cd module18_bus; python bus_planner.py; cd ..` | Routing by capability, redelivery, idempotency, dead-letter queue, backpressure |

## Day 4 - Trust boundaries, coordination and MCP

| Module | Command | What to show |
|---|---|---|
| 19 Trust boundaries | `python module19_trust_boundary.py` then `python module19_trust_boundary.py --real` | Dangerous calls BLOCKED by scope/argument rules; with Azure, Prompt Shields filter the jailbreak |
| 20 Two-agent workflow | `cd module20_workflow; python wf_requester.py; cd ..` | `input_required`, approval step, shared task record, timeout of a silent peer |
| Milestone: A2A bus | `cd milestone_a2a; python milestone_check.py; cd ..` | PASS/FAIL checklist |
| 21 MCP basics | `cd module21_mcp; python mcp_client.py; cd ..` | Discovery, schemas, JSON-RPC call, clean error |
| 22 Retrieval over MCP | `cd module22_retrieval_mcp; python retrieval_mcp_client.py; cd ..` | Tool + resources + prompt, scoping, bearer tokens (401) |
| 23 Tool discovery | `cd module23_discovery; python discovering_agent.py; cd ..` | Allowlist, shadowing denied, run-time gate |

## Day 5 - Memory, context engineering and graphs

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

## Day 6 - Multi-agent harness, LLM proxy, routing and budgets

Modules 31-32 run directly. Modules 33-36 need the proxy in a **second terminal** (Terminal -> New Terminal):

```powershell
cd Day6_Labs
Get-Content ..\.env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; Set-Item "env:$k" $v }
..\proxyenv\Scripts\litellm --config litellm_config.yaml --port 4000     # ready: Uvicorn running on http://0.0.0.0:4000
```

| Module | Command (first terminal) | What to show |
|---|---|---|
| 31 Multi-role harness | `python module31_multi_role_harness.py` | Planner -> specialists -> writer -> reviewer; revision limit; `[NEEDS HUMAN REVIEW]` when agents disagree |
| 32 Harness skeleton | `python module32_harness_skeleton.py` | Discover -> analyze -> validate -> report |
| 33 LLM proxy | `python module33_llm_proxy.py` | Calls through the proxy; wrong key -> 401 |
| 34 Routing | `python module34_model_routing.py` (try `--down harness-fast`) | Routing reason in `routing_log.jsonl`; fallback |
| 35 Budgets | `python module35_budgets.py`, then `--report` | Runaway agent cut off with 429; cost report |
| 36 + milestone | Proxy terminal: Ctrl+C, `cd milestone`, start the proxy again with `..\..\` instead of `..\` in both lines. First terminal: `cd milestone; python milestone_day6_check.py` | 14 checks + `milestone_day6_report.md` |

## Day 7 - Policy, human oversight, control plane, fleet scale

| Module | Command | What to show |
|---|---|---|
| 37 Policy engine | `python module37_policy_engine.py` | Policy tests, compromised model blocked, prover |
| 38 Human in the loop | `python module38_hitl.py` | Approval, escalation, expiry fails closed, no self-approval |
| 39 Control plane | `python module39_control_plane.py` | Registration, scoped credentials, revoke mid-run |
| 40 Monitoring + red team | `python module40_monitor_redteam.py --serve` | Dashboard at `http://127.0.0.1:8700/dashboard`; 5 bypass attempts blocked |
| Milestone | `python milestone_day7_check.py` | 18 checks + report + `dashboard.html` |
| 41 Fleet scale | Proxy started from `Day7_Labs` (same two lines as Day 6), then `python module41_fleet_scale.py --levels 5 25 100` | Admission cap, fleet budget, p95 latency |
| 42 Distributed (Memurai) | `python module42_distributed.py`, then `--no-idempotency` | Exactly-once with idempotency |

## Day 8 - Resilience, red-teaming and capstone

Start the proxy from `Day8_Labs` in a second terminal (same two lines as Day 6); Memurai is always running.

| Module | Command | What to show |
|---|---|---|
| 43 Chaos | `python module43_chaos.py --agents 20` | 7 safety checks under failures -> `chaos_report.json` |
| 44 Red team at scale | `python module44_redteam_scale.py` | Budget race and A2A spoofing found and fixed -> `findings.md` |
| Milestone | `python milestone_day8_check.py` | 14 checks -> `milestone_day8_report.md` |
| Regression suite | `python -m pytest tests -q` | 15 tests |
| 45 Capstone run | `python capstone\platform_run.py --agents 4 --inject-failure` | Whole platform end to end |
| 46 Acceptance | `python capstone\acceptance.py` | 13 components; the sandbox row shows WARN on Windows (simulated sandbox - no isolation) |
| 47 Evidence pack | `python capstone\evidence_pack.py` | Submission zip |
| 48 Demo | `python capstone\demo.py` | Scale-up, policy denial, injected failure, kill switch |

## Assignments

```powershell
cd Assignments\Day1
python a1_expense_extractor.py
```

## Troubleshooting (Windows)

| Error | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError` | Activate the venv: `.venv\Scripts\Activate.ps1` (from the top folder) |
| `UnicodeEncodeError` / `charmap codec` | `setx PYTHONUTF8 1`, then open a new terminal |
| `KeyError: 'AZURE_AI_ENDPOINT'` | `.env` missing in the top folder: `Copy-Item .env.example .env` and fill it in |
| `DeploymentNotFound` / 404 | `AZURE_AI_DEPLOYMENT` in `.env` must match Azure; endpoint ends with `/openai/v1/` |
| Proxy returns `DeploymentNotFound` | Change `model: openai/gpt-5.2-1` in that day's `litellm_config.yaml` to your deployment name |
| `ConnectionError ... 6379` | `Start-Service Memurai` (install: `winget install -e --id Memurai.MemuraiDeveloper`) |
| `Connection refused ... 4000` | Start the proxy in a second terminal (Day 6 section) |
| Port 4000 already in use | `Get-Process -Id (Get-NetTCPConnection -LocalPort 4000).OwningProcess \| Stop-Process` |
| Windows Firewall prompt for Python | Allow on **Private networks** (local ports only) |

## Module exercises ("A" files)

Every module has a companion exercise next to it, e.g. `Day1_Labs\module5A_filter_threshold.py` for Module 5.
It reuses the module's code and asks learners to add a feature (TODO 1, 2, 3). Full list: `EXERCISES.md`.

```powershell
cd Day1_Labs
python module5A_filter_threshold.py --check   # offline: each TODO shows PASS / NOT DONE / FAIL
python module5A_filter_threshold.py           # runs the learner's extension for real
```
Day 8 capstone exercises run from the Day 8 folder: `python capstone\module45A_integration_gaps.py --check`.
