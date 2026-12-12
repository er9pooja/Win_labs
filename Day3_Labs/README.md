# Day 3 - Agent-to-agent communication

| Module | Command | What to show |
|---|---|---|
| 17 A2A | `cd module17_a2a; python a2a_requester.py; cd ..` | Sync + async tasks, unknown skill rejected, bad signatures and replay rejected |
| 18 A2A bus (Memurai) | `cd module18_bus; python bus_planner.py; cd ..` | Routing by capability, redelivery, idempotency, dead-letter queue, backpressure |

> Windows edition. From the top folder: `.venv\Scripts\Activate.ps1`, then `cd` into this folder. Setup and troubleshooting: `..\README.md`.

## Exercises (A files)

After each module, open its exercise file and complete the TODOs. Check your work offline with
`--check`; run it without `--check` to use your extension for real.

| Module | Exercise file | You add |
|---|---|---|
| 17 | `module17_a2a/module17A_new_skill.py` | teach the calculator agent a new skill, and refuse stale messages. |
| 18 | `module18_bus/module18A_routing.py` | a new agent on the bus, and smarter routing. |
