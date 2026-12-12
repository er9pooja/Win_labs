"""Day 5 milestone: a harness with working short- and long-term memory and dynamically
assembled context, with a measured before/after comparison.

Runs the Module 28 harness in both configurations, checks every milestone requirement,
and writes the evidence to milestone_day5_report.md.

Run:  python milestone_day5_check.py               # realistic policy library (40 extra documents)
      python milestone_day5_check.py --library 0   # only the 3 sample documents
Files: module28_memory_context_benchmark.py, common.py, rag_tool.py, .env
"""
import json
import subprocess
import sys

if "--library" not in sys.argv:
    sys.argv += ["--library", "40"]               # the comparison is fairest at a realistic library size

import module28_memory_context_benchmark as bench  # noqa: E402

CONTEXTS = []                                      # every context the enhanced harness assembled
_original = bench.Harness.context


def recording_context(self, question, steps, turns):
    text = _original(self, question, steps, turns)
    CONTEXTS.append(text)
    return text


bench.Harness.context = recording_context
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f"  - {detail}" if detail else ""))


def answer(run, session, starts):
    return next(a for a in run["answers"] if a["session"] == session and a["question"].startswith(starts))


def main():
    base = bench.run(enhanced=False)
    enh = bench.run(enhanced=True)
    for r in (base, enh):
        r["tokens_per_call"] = round(r["tokens_in"] / max(r["model_calls"], 1))
        r["cost_per_correct"] = round(r["cost_usd"] / r["passed"], 5) if r["passed"] else None

    print("\nA. Short-term (session) memory")
    a = answer(enh, 1, "What did I ask you first")
    check("recalls an earlier step of the same session", a["passed"], a["answer"][:70])

    print("\nB. Long-term memory")
    a2, a3 = answer(enh, 2, "How much can I claim"), answer(enh, 3, "Remind me")
    check("recalls a fact from a previous session", a2["passed"], a2["answer"][:70])
    check("baseline (no memory) cannot", not answer(base, 2, "How much can I claim")["passed"])
    probe = ("import json; from module28_memory_context_benchmark import LongTermMemory; "
             "m = LongTermMemory(); print(json.dumps({'facts': m.current_facts(), "
             "'episodes': len(m.episodes.docstore._dict) if m.episodes else 0}))")
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True).stdout.strip().splitlines()
    stored = json.loads(out[-1]) if out else {}
    check("memory survives the process: reloaded in a NEW process",
          stored.get("facts", {}).get("destination") == "Tokyo" and stored.get("episodes", 0) >= 2, str(stored))

    print("\nC. No stale or contradictory context")
    facts = json.loads(bench.FACTS.read_text())
    check("updated preference supersedes the old one", facts["preferred_area"]["value"] == "Ginza"
          and "Shinjuku" in facts["preferred_area"]["history"], json.dumps(facts["preferred_area"]))
    check("the answer uses the current fact, not the stale one", a3["passed"], a3["answer"][:70])

    print("\nD. Dynamically assembled context")
    phases = {c.split("## phase\n")[1].split(":")[0] for c in CONTEXTS if "## phase\n" in c}
    sections = {tuple(line for line in c.splitlines() if line.startswith("## ")) for c in CONTEXTS}
    check("context is rebuilt for every model call", len(CONTEXTS) == enh["model_calls"], f"{len(CONTEXTS)} contexts")
    check("context changes with the task (phases and sections)", len(phases) >= 2 and len(sections) >= 3,
          f"phases {sorted(phases)}, {len(sections)} different section layouts")

    print("\nE. Measured before/after comparison")
    check("quality: enhanced passes more checks", enh["passed"] > base["passed"],
          f"{base['passed']}/{base['checked']} -> {enh['passed']}/{enh['checked']}")
    check("cost: lower cost per correct answer", (enh["cost_per_correct"] or 9) < (base["cost_per_correct"] or 9),
          f"{base['cost_per_correct']} -> {enh['cost_per_correct']} USD")
    check("context size: fewer input tokens per call", enh["tokens_per_call"] < base["tokens_per_call"],
          f"{base['tokens_per_call']} -> {enh['tokens_per_call']}")

    rows = [("Quality checks passed", f"{base['passed']} / {base['checked']}", f"{enh['passed']} / {enh['checked']}"),
            ("Model calls", base["model_calls"], enh["model_calls"]),
            ("Input tokens", base["tokens_in"], enh["tokens_in"]),
            ("Input tokens per call", base["tokens_per_call"], enh["tokens_per_call"]),
            ("Output tokens", base["tokens_out"], enh["tokens_out"]),
            ("Cost (USD)", base["cost_usd"], enh["cost_usd"]),
            ("Cost per correct answer (USD)", base["cost_per_correct"], enh["cost_per_correct"])]
    report = ["# Day 5 milestone: memory + dynamic context, before/after", "",
              f"Policy library: {len(bench.LIBRARY)} documents. Prices: {bench.PRICE_IN}/{bench.PRICE_OUT} USD "
              "per 1M input/output tokens (example values).", "",
              "| Measure | Baseline (fixed prompt, no memory) | Enhanced (dynamic context + memory) |", "|---|---|---|",
              *[f"| {a} | {b} | {c} |" for a, b, c in rows], "", "## Checks", "",
              *[f"- {'PASS' if ok else 'FAIL'}: {label}" + (f" ({d})" if d else "") for label, ok, d in RESULTS], "",
              "## Answers", "", "| Session | Question | Baseline | Enhanced |", "|---|---|---|---|",
              *[f"| {b['session']} | {b['question'][:50]} | {'PASS' if b['passed'] else 'FAIL'}: {b['answer'][:60]} "
                f"| {'PASS' if e['passed'] else 'FAIL'}: {e['answer'][:60]} |"
                for b, e in zip(base["answers"], enh["answers"]) if b["checks"]]]
    open("milestone_day5_report.md", "w").write("\n".join(report))
    print(f"\n{sum(ok for _, ok, _ in RESULTS)}/{len(RESULTS)} checks passed. Evidence: milestone_day5_report.md")


if __name__ == "__main__":
    main()
