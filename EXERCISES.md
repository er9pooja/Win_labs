# Module exercises ("A" files) - Windows edition

Each lab module has a companion exercise file `moduleNA_*.py` next to it. It reuses the module's code
and asks you to ADD a feature or change behaviour (the TODOs). Every file has two modes:

- `python moduleNA_xxx.py --check`  offline self-check: each TODO shows PASS, NOT DONE or FAIL
- `python moduleNA_xxx.py`          runs your extension for real (Azure / proxy / Redis where noted)

Work in the same folder as the module, with the same virtual environment and .env.
Solutions are in a separate package for the trainer.

## Day 1

### Module 1A: build better prompts and put a price on every call.
File: `Day1_Labs/module1A_prompt_cost.py`  
Check: `cd Day1_Labs  then  python module1A_prompt_cost.py --check`

- TODO 1: build_prompt(topic, audience, bullets, avoid)
- TODO 2: call_cost_inr(tokens_in, tokens_out)
- TODO 3: compare(prompts)

### Module 2A: add fields and a business rule to the structured output.
File: `Day1_Labs/module2A_more_fields.py`  
Check: `cd Day1_Labs  then  python module2A_more_fields.py --check`

- TODO 1: add   sentiment: "positive" | "neutral" | "negative"
- TODO 2: rule  a priority-5 ticket MUST have needs_human = True   (a Pydantic model_validator)
- TODO 3: update SYSTEM so the model knows about the new fields and the rule

### Module 3A: give the model a SECOND tool and dispatch calls by name.
File: `Day1_Labs/module3A_second_tool.py`  
Check: `cd Day1_Labs  then  python module3A_second_tool.py --check`

- TODO 1: convert_currency(amount, from_currency, to_currency) using the fixed RATES table
- TODO 2: CONVERT_SCHEMA: the JSON schema the model sees (name, description, 3 required parameters)
- TODO 3: dispatch(name, arguments_json): run the right function from TOOL_FUNCS, return a string;

### Module 4A: give the order agent two new tools with business rules inside them.
File: `Day1_Labs/module4A_more_agent_tools.py`  
Check: `cd Day1_Labs  then  python module4A_more_agent_tools.py --check`

- TODO 1: cancel_order(order_id): only "processing" orders can be cancelled; shipped -> refuse;
- TODO 2: apply_discount(order_id, percent): 1-20 % only; returns the new total in INR
- TODO 3: add "cancelled" to the OrderAnswer status choices, and both tools to the agent.

### Module 5A: add a document, search inside ONE source, and drop weak matches.
File: `Day1_Labs/module5A_filter_threshold.py`  
Check: `cd Day1_Labs  then  python module5A_filter_threshold.py --check`

- TODO 1: add a 4th document: the leave policy (source "leave_policy") - text given below
- TODO 2: search_in_source(db, query, source, k): only chunks whose metadata source matches
- TODO 3: keep_close(results, max_distance): keep (doc, distance) pairs with distance <= max_distance,

### Module 6A: make the RAG answer's citations trustworthy.
File: `Day1_Labs/module6A_citation_guard.py`  
Check: `cd Day1_Labs  then  python module6A_citation_guard.py --check`

- TODO 1: cited_numbers(answer): all citation numbers in the answer, e.g. "[1] ... [3][1]" -> [1, 3]
- TODO 2: invalid_citations(answer, n_sources): numbers that point to no source (0, or > n_sources)
- TODO 3: guard(answer, sources): - no citations at all            -> NOT_FOUND, []

## Day 2

### Module 7A: a new query type, a new metric, and a tunable hybrid search.
File: `Day2_Labs/module7A_new_metric.py`  
Check: `cd Day2_Labs  then  python module7A_new_metric.py --check`

- TODO 1: NEW_GOLDEN: add 3 questions of a new type "acronym" (MFA, SOC, VP ...) with the chunk
- TODO 2: recall_at_k(results, expected_ids): share of the expected ids found in the results
- TODO 3: weighted_rrf(ranked_lists, weights, rrf_k=60): RRF where each list counts with its own

### Module 8A: give the RAG agent tools it can combine with the documents.
File: `Day2_Labs/module8A_agent_new_tools.py`  
Check: `cd Day2_Labs  then  python module8A_agent_new_tools.py --check`

- TODO 1: days_between(start_date, end_date): whole days between two ISO dates (YYYY-MM-DD);
- TODO 2: claim_window_open(trip_end_date, today, window_days=30): True if today is at most
- TODO 3: TOOLS: the list of tools the agent gets (ask_documents, multiply and your two tools)

### Module 9A: add a reviewer node and a revision loop to the LangGraph flow.
File: `Day2_Labs/module9A_review_loop.py`  
Check: `cd Day2_Labs  then  python module9A_review_loop.py --check`

- TODO 1: review(state): deterministic checks - at most 80 words, at least one citation like [1],
- TODO 2: after_review(state): "end" if approved or the revision limit is reached, else "write_email"
- TODO 3: build_graph(research_fn, write_fn): wire the nodes and the conditional edge

### Module 10A: add two more safety limits to the harness.
File: `Day2_Labs/module10A_harness_limits.py`  
Check: `cd Day2_Labs  then  python module10A_harness_limits.py --check`

- TODO 1: ToolCallLimiter.allow(name): each tool may run at most per_tool times per run;
- TODO 2: RunClock: a wall-clock budget for the whole run; expired() and remaining()
- TODO 3: limited_run_tool (used by LimitedHarness.run_tool): refuse (and audit "tool_refused") when the limiter says no.

## Day 3

### Module 17A: teach the calculator agent a new skill, and refuse stale messages.
File: `Day3_Labs/module17_a2a/module17A_new_skill.py`  
Check: `cd Day3_Labs/module17_a2a  then  python module17A_new_skill.py --check`

- TODO 1: power(a, b): a new skill with an input rule - b must be an integer 0..10, |a| <= 1000,
- TODO 2: is_fresh(env, max_age_s=30): a message older than 30 s (or more than 5 s in the future)
- TODO 3: handle_task_fresh(env, send): stale -> one REJECTED status ("stale message"); otherwise run

### Module 18A: a new agent on the bus, and smarter routing.
File: `Day3_Labs/module18_bus/module18A_routing.py`  
Check: `cd Day3_Labs/module18_bus  then  python module18A_routing.py --check`

- TODO 1: a fourth agent "currency-agent" with capability convert(amount, rate) -> amount * rate,
- TODO 2: pick_agent(providers, load): of the agents that declare the skill, choose the one with the
- TODO 3: route_order(tasks, providers_by_skill): plan which agent gets each task, adding 1 to that

## Day 4

### Module 19A: extend ops-agent's trust boundary with a new skill and a data-loss rule.
File: `Day4_Labs/module19A_new_skill_and_dlp.py`  
Check: `cd Day4_Labs  then  python module19A_new_skill_and_dlp.py --check`

- TODO 1: new tool create_ticket(title, priority): needs scope "tickets:write"; argument rule - agents may
- TODO 2: new skill "open_ticket": scopes {"docs:read", "tickets:write"}; ONLY manager-agent may request it
- TODO 3: data-loss rule for send_email: besides the internal-address rule, block a body that contains

### Module 20A: one more round of back-and-forth in the hotel-claim workflow.
File: `Day4_Labs/module20_workflow/module20A_cost_centre.py`  
Check: `cd Day4_Labs/module20_workflow  then  python module20A_cost_centre.py --check`

- TODO 1: decide(task): after the city check, a claim above COST_CENTRE_LIMIT without "cost_centre" ->
- TODO 2: answer(question): the requester's side - reply {"cost_centre": "CC-410"} to that question
- TODO 3: run_conversation(inputs): loop decide -> answer -> merge until completed/failed (max 6 turns);

### Module 21A: grow the MCP server - a second tool, a resource, and input validation.
File: `Day4_Labs/module21_mcp/module21A_more_tools.py`  
Check: `cd Day4_Labs/module21_mcp  then  python module21A_more_tools.py --check`

- TODO 1: tool meal_allowance(city, days): 60 USD a day in high-cost cities (tokyo, london, singapore),
- TODO 2: resource "policy://hotel-caps": the HOTEL_CAPS table as text, one "city: cap" per line,
- TODO 3: describe(tools): from list_tools() results build {tool name: sorted required argument names}

### Module 22A: build a second MCP server with all three primitives, scoped per caller.
File: `Day4_Labs/module22_retrieval_mcp/module22A_glossary_server.py`  
Check: `cd Day4_Labs/module22_retrieval_mcp  then  python module22A_glossary_server.py --check`

- TODO 1: tool lookup_term(term): the definition from GLOSSARY (case-insensitive), or
- TODO 2: resource template "glossary://{term}": the definition text; out-of-scope or unknown -> ValueError
- TODO 3: prompt explain_simply(term, definition): a prompt asking for a one-sentence explanation for a

### Module 23A: catch poisoned and changed tools at discovery time.
File: `Day4_Labs/module23_discovery/module23A_poisoning_scan.py`  
Check: `cd Day4_Labs/module23_discovery  then  python module23A_poisoning_scan.py --check`

- TODO 1: scan_description(text): list of red flags found in a tool description:
- TODO 2: fingerprint(name, description, input_schema): sha256 of the canonical JSON of the three, first 16 hex
- TODO 3: review(tools, pins): for each tool -> "OK", "DENY: <red flags>" or "DENY: changed since review"

## Day 5

### Module 25A: session memory whose cached results go stale, plus memory statistics.
File: `Day5_Labs/module25A_cache_ttl.py`  
Check: `cd Day5_Labs  then  python module25A_cache_ttl.py --check`

- TODO 1: put(key, result, turn) / get(key, turn): a cached result is reused only for ttl_turns turns
- TODO 2: stats(): {"steps": n, "reused": n, "hit_rate": reused / steps (0 if no steps, 2 decimals)}
- TODO 3: block(): Module 25's memory block plus one last line "Cache hit rate: NN%"

### Module 26A: stricter memory hygiene before anything is saved for future sessions.
File: `Day5_Labs/module26A_memory_hygiene.py`  
Check: `cd Day5_Labs  then  python module26A_memory_hygiene.py --check`

- TODO 1: is_sensitive(text): also catch card numbers written with spaces or dashes (4111 1111 1111 1111),
- TODO 2: near_duplicate(text, existing, threshold=0.85): True if any existing memory is at least 85 %
- TODO 3: gate(text, existing): "refused: sensitive" | "skipped: near duplicate" | "too short" (< 15 chars) | "store"

### Module 27A: a smarter context-assembly policy.
File: `Day5_Labs/module27A_context_policy.py`  
Check: `cd Day5_Labs  then  python module27A_context_policy.py --check`

- TODO 1: fit(sections, budget): sections = [(priority, name, text, can_trim)]. Add in priority order.
- TODO 2: tokens(text): the same ~4 characters per token estimate, but never 0 for non-empty text
- TODO 3: phase(steps): Module 27's plan -> compute -> answer, plus a "verify" phase: once multiply has run,

### Module 28A: richer automatic answer checks, and a new benchmark session.
File: `Day5_Labs/module28A_benchmark_checks.py`  
Check: `cd Day5_Labs  then  python module28A_benchmark_checks.py --check`

- TODO 1: "~<regex>"            the answer must match a regular expression (case-insensitive)
- TODO 2: "=<number>±<tol>"     some number in the answer must be within tol of the value, e.g. "=1040±1"
- TODO 3: SESSION_4: a fourth session that tests memory of the Ginza preference AND a total for 5 nights,

### Module 29A: add a new service to the IT-estate graph and write two new traversal queries.
File: `Day5_Labs/module29A_graph_extend.py`  
Check: `cd Day5_Labs  then  python module29A_graph_extend.py --check`

- TODO 1: add_search_service(G): nodes search-api (Service) and search-index (Database);
- TODO 2: impact_score(G, node): how many services break if node fails (ancestors over DEPENDS_ON
- TODO 3: host_risk(G): for every Host/Cluster node, the number of services that break if it goes down -

### Module 30A: a new graph question type, and a keyword router that stops missing graph questions.
File: `Day5_Labs/module30A_router_and_tool.py`  
Check: `cd Day5_Labs  then  python module30A_router_and_tool.py --check`

- TODO 1: team_inventory(team): everything a team owns, grouped by node type, plus who is on call:
- TODO 2: better_router(question): Module 30's keyword_router, PLUS: if the question names any node of the
- TODO 3: team_inventory_tool: wrap team_inventory as a LangChain @tool (with a clear description) so the

## Day 6

### Module 31A: add a specialist role, and make the reviewer's deterministic checks stronger.
File: `Day6_Labs/module31A_new_role.py`  
Check: `cd Day6_Labs  then  python module31A_new_role.py --check`

- TODO 1: a new specialist "currency_converter" with ONE tool usd_to_inr(amount) (1 USD = 84 INR),
- TODO 2: role_allows(role, tool_name): the harness's role-boundary check as a reusable function
- TODO 3: hard_checks(draft, evidence): list of problems - no [source#n] citation; any number in the draft

### Module 32A: plug a NEW domain into the harness skeleton, and tighten validation.
File: `Day6_Labs/module32A_new_domain.py`  
Check: `cd Day6_Labs  then  python module32A_new_domain.py --check`

- TODO 1: HR tools: leave_balance(employee) from LEAVE (unknown -> "unknown employee") and
- TODO 2: StrictHarness.validate: everything Module 32 checks, PLUS a claim with confidence "low" is a problem
- TODO 3: findings_markdown(report): a Markdown table | claim | confidence | verified | evidence steps |

### Module 33A: add a model alias to the proxy config, and lint the config before you start the proxy.
File: `Day6_Labs/module33A_config_lint.py`  
Check: `cd Day6_Labs  then  python module33A_config_lint.py --check`

- TODO 1: add_alias(cfg, alias, model, in_per_1m, out_per_1m): add a model_list entry that points at the same
- TODO 2: lint(cfg, needed_aliases): list of problems:

### Module 34A: route with three tiers instead of two, and estimate the saving.
File: `Day6_Labs/module34A_three_tiers.py`  
Check: `cd Day6_Labs  then  python module34A_three_tiers.py --check`

- TODO 1: classify3(text): reuse Module 34's heuristic score; score >= complex_threshold -> "complex",
- TODO 2: with_medium_route(policy): a COPY of routing_policy.yaml's dict with
- TODO 3: saving(requests, prices): estimated USD for (a) everything on harness-default vs (b) your routing,

### Module 35A: team budgets on top of agent budgets, from the proxy's cost ledger.
File: `Day6_Labs/module35A_team_budgets.py`  
Check: `cd Day6_Labs  then  python module35A_team_budgets.py --check`

- TODO 1: projected_cost(prompt_tokens, reserve_out, prices): the pre-call estimate budget_guard uses -
- TODO 2: team_spend(rows, teams): {team: total cost_usd of its agents' "call" rows}; agents not in any
- TODO 3: team_alerts(spend, budgets, warn_at=0.8): list of (team, "OVER"|"WARN", percent) for teams at

### Module 36A: a fourth triage task, and a findings review a human can approve on Day 7.
File: `Day6_Labs/milestone/module36A_findings_review.py`  
Check: `cd Day6_Labs/milestone  then  python module36A_findings_review.py --check`

- TODO 1: T4: a graph-only task ("Which services break if db-host-7 goes down, and who owns them?")
- TODO 2: review_queue(findings): what goes to a human on Day 7 - every finding that is NOT verified, or has
- TODO 3: task_scorecard(findings): {task: {"claims": n, "verified": n, "ratio": verified/claims (2 decimals)}}

## Day 7

### Module 37A: write new policy rules, prove them with tests, and add a new rule condition.
File: `Day7_Labs/module37A_policy_rules.py`  
Check: `cd Day7_Labs  then  python module37A_policy_rules.py --check`

- TODO 1: add_rules(policy): a COPY of the policy with two new rules
- TODO 2: NEW_TESTS: known_good / known_bad cases that pin the new behaviour (at least 2 + 2), e.g.
- TODO 3: a new condition name_not_in for ExtendedEngine, and a rule that DENIES restart_service for any

### Module 38A: a two-person rule for critical approvals, and a third escalation level.
File: `Day7_Labs/module38A_two_person_rule.py`  
Check: `cd Day7_Labs  then  python module38A_two_person_rule.py --check`

- TODO 1: is_critical(payload): an approval is critical if it restarts a database (name ends with "-db")
- TODO 2: TwoPersonQueue.respond: for a CRITICAL approval, the first "approve" is only recorded (status stays
- TODO 3: add_incident_commander(): a third escalation level "incident-commander" (approver: "vikram"), so an

### Module 39A: build short-lived, scoped credentials yourself.
File: `Day7_Labs/module39A_credentials.py`  
Check: `cd Day7_Labs  then  python module39A_credentials.py --check`

- TODO 1: issue(agent, task_id, tools, ttl_s, registry, now): refuse (PermissionError) if the agent is not
- TODO 2: verify(token, tool, registry, now): (ok, reason) - bad signature, expired, agent revoked since issue,
- TODO 3: revoke(registry, agent): mark the agent revoked; tokens issued earlier must fail verify at once

### Module 40A: read the audit log like an operator, and red-team it two more ways.
File: `Day7_Labs/module40A_audit_review.py`  
Check: `cd Day7_Labs  then  python module40A_audit_review.py --check`

- TODO 1: summarize(path): {"entries": n, "by_event": {event: count}, "denied": [last 5 tool decisions whose
- TODO 2: two attacks on a COPY of the log: delete_line(path, n) removes line n; truncate(path, k) removes the
- TODO 3: alerts(summary, max_denied=3): list of alert strings - "many denials" if more than max_denied denied

### Module 41A: fleet admission control with budget reservations, and an SLO report.
File: `Day7_Labs/module41A_admission.py`  
Check: `cd Day7_Labs  then  python module41A_admission.py --check`

- TODO 1: Admission.lease(agent, est_cost): thread-safe. Refuse "busy" when max_active agents hold a lease,
- TODO 2: Admission.release(agent, actual_cost): free the slot, drop the reservation, add the ACTUAL cost to spent
- TODO 3: slo_report(latencies, targets): {metric: {"p95": .., "target": .., "ok": p95 <= target}} using

### Module 42A: a token-bucket rate limiter and idempotent execution, safe under threads.
File: `Day7_Labs/module42A_rate_limit_idempotency.py`  
Check: `cd Day7_Labs  then  python module42A_rate_limit_idempotency.py --check`

- TODO 1: TokenBucket(rate_per_s, burst): allow() takes one token if available; tokens refill continuously
- TODO 2: Idempotency.run_once(key, effect): the first call with a key runs effect() and stores its result;
- TODO 3: redis_run_once(r, key, effect): the same with Redis - claim the key with SET NX (expiry 1 h); only

## Day 8

### Module 43A: retries with backoff, a degradation table, and tail sampling.
File: `Day8_Labs/module43A_degradation.py`  
Check: `cd Day8_Labs  then  python module43A_degradation.py --check`

- TODO 1: retry(fn, attempts, base_s, max_s, sleep, rng): call fn(); on an exception wait
- TODO 2: when_down(action): what the harness does for each action when the control plane is unreachable:
- TODO 3: tail_sample(runs, rate, rng): keep every run with an error, plus each other run with probability

### Module 44A: fix two concurrency bugs yourself, and write the finding.
File: `Day8_Labs/module44A_race_fixes.py`  
Check: `cd Day8_Labs  then  python module44A_race_fixes.py --check`

- TODO 1: BudgetLedger.try_reserve(agent, est): check AND reserve in one locked step
- TODO 2: NonceCache.accept(nonce, ts, now): a message is accepted once - reject a nonce seen before, and reject
- TODO 3: finding_md(f): one findings.md entry:

### Module 45A: find integration gaps between the platform's config files BEFORE a run fails.
File: `Day8_Labs/capstone/module45A_integration_gaps.py`  
Check: `python capstone/module45A_integration_gaps.py --check   (run from the Day8_Labs folder)`

- TODO 1: alias_gaps(routing, proxy_cfg): every model alias used in routing_policy.yaml routes (model and
- TODO 2: tool_gaps(policy, harness_tools): every tool the harness calls must be declared (plain name in
- TODO 3: preflight(...): all gaps from both checks; empty list = ready to run

### Module 46A: add your own acceptance checks to the final build's checklist.
File: `Day8_Labs/capstone/module46A_acceptance_items.py`  
Check: `python capstone/module46A_acceptance_items.py --check   (run from the Day8_Labs folder)`

- TODO 1: check_findings(findings): an item (component, status, detail): FAIL if any finding has no evidence
- TODO 2: check_costs(summary_cost, max_usd): PASS if the run's total cost is <= max_usd, else FAIL;
- TODO 3: overall(items): "FAIL" if any FAIL; "PASS with warnings" if any WARN; else "PASS"

### Module 47A: lint the operator runbook, and generate the architecture's component table.
File: `Day8_Labs/capstone/module47A_runbook_lint.py`  
Check: `python capstone/module47A_runbook_lint.py --check   (run from the Day8_Labs folder)`

- TODO 1: sections(md): {heading text: body text} for every "## " heading (a heading's body runs until the next
- TODO 2: lint_runbook(md): problems - each REQUIRED procedure must exist (heading contains the words,
- TODO 3: component_table(components): Markdown table | component | built in modules | safety boundary | from a list

### Module 48A: plan a timed demo, and score a capstone against the rubric.
File: `Day8_Labs/capstone/module48A_demo_and_rubric.py`  
Check: `python capstone/module48A_demo_and_rubric.py --check   (run from the Day8_Labs folder)`

- TODO 1: check_demo(beats, limit_min=15): beats = [(title, minutes, tag)]. Problems: total over the limit;
- TODO 2: score(marks): marks = {criterion: 0-5}. Weighted percent with RUBRIC weights (mark/5 * weight),
- TODO 3: band(pct): "Distinction" >= 85, "Merit" >= 70, "Pass" >= 50, else "Not yet"
