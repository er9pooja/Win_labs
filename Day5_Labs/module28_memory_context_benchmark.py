"""Module 28 + Day 5 milestone: one harness, run WITH and WITHOUT dynamic context and memory,
over the same multi-session scenario, measuring answer quality and token cost.

  baseline  fixed system prompt (all instructions + all policies) + full chat history within a
            session; nothing carried across sessions
  enhanced  context assembled per call from: core + phase, session step log (short-term memory),
            last turn, retrieved policy chunks, long-term facts (current values only) and the most
            relevant past episode (long-term memory)

Long-term memory: facts.json (structured key -> value; a new value SUPERSEDES the old one, so stale
facts never reach the model) + episodes in a FAISS store (vector-backed, what happened when).
Quality: automatic checks on every answer. Cost: real token counts reported by the model.

Run:  python module28_memory_context_benchmark.py              # both configurations, then the comparison
      python module28_memory_context_benchmark.py --library 40  # + 40 extra policy documents (a realistic
                                                                 # library the fixed prompt must carry)
Writes benchmark_results.json.   Files: common.py, rag_tool.py, .env
"""
import json
import re
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_huggingface import HuggingFaceEmbeddings

from common import get_llm
from rag_tool import DOCUMENTS, get_vector_db

PRICE_IN, PRICE_OUT = 1.25, 10.00          # USD per 1M tokens: EXAMPLE prices, set your own Azure prices
FACTS, EPISODES = Path("lt_facts.json"), Path("lt_episodes")

# ---------- the scenario: 3 sessions, each answer checked automatically ----------
SCENARIO = [
    [("I'm planning a business trip to Tokyo in March. I prefer hotels near Shinjuku.", []),
     ("What is the hotel cap per night there?", ["260", "travel_policy#"]),
     ("What did I ask you first today?", ["Tokyo"])],
    [("How much can I claim in total for 4 nights on my upcoming trip?", ["1040"]),
     ("Actually, I now prefer staying in Ginza instead.", [])],
    [("Remind me: which area do I prefer, and what is my nightly hotel cap?", ["Ginza", "260", "!Shinjuku"])],
]


CORRECTION_WORDS = ("instead", "previous", "no longer", "earlier", "changed", "updated", "switched", "used to", "rather than")


def check(answer, expectations):
    """Each expectation must appear in the answer; '!x' means x must NOT be given as the current value.
    Numbers are compared without thousands separators (1,040 == 1040). A stale value may still be
    mentioned as the OLD one ("Ginza, instead of Shinjuku"), so '!x' only fails without such wording."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", answer).lower()
    fails = []
    for e in expectations:
        if e.startswith("!"):
            if e[1:].lower() in text and not any(w in text for w in CORRECTION_WORDS):
                fails.append(e)
        elif e.lower() not in text:
            fails.append(e)
    return not fails, fails


# ---------- long-term memory ----------
class LongTermMemory:
    def __init__(self):
        self.facts = json.loads(FACTS.read_text()) if FACTS.exists() else {}
        self.emb = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5",
                                         encode_kwargs={"normalize_embeddings": True})
        self.episodes = (FAISS.load_local(str(EPISODES), self.emb, allow_dangerous_deserialization=True)
                         if EPISODES.exists() else None)

    def save_fact(self, key, value):
        old = self.facts.get(key, {}).get("value")
        history = self.facts.get(key, {}).get("history", []) + ([old] if old else [])
        self.facts[key] = {"value": value, "history": history, "when": datetime.now().isoformat(timespec="minutes")}
        FACTS.write_text(json.dumps(self.facts, indent=2))
        return f"saved{' (supersedes: ' + old + ')' if old and old != value else ''}"

    def current_facts(self):                       # only the latest value of each fact: no contradictions
        return {k: v["value"] for k, v in self.facts.items()}

    def add_episode(self, text):
        doc = Document(page_content=text, metadata={"when": datetime.now().isoformat(timespec="minutes")})
        if self.episodes is None:
            self.episodes = FAISS.from_documents([doc], self.emb)
        else:
            self.episodes.add_documents([doc])
        self.episodes.save_local(str(EPISODES))

    def best_episode(self, query):
        if not self.episodes:
            return ""
        d = self.episodes.similarity_search(query, k=1)[0]
        return f"[{d.metadata['when']}] {d.page_content}"


# ---------- tools ----------
MEM = {"lt": None}


@tool
def search_policy(query: str) -> str:
    """Search company policies. Returns chunks with ids to cite, e.g. [travel_policy#1]."""
    return "\n".join(f"[{d.metadata['chunk_id']}] {d.page_content}" for d in get_vector_db().similarity_search(query, k=2))


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers, e.g. a nightly rate times the number of nights."""
    return a * b


@tool
def save_fact(key: str, value: str) -> str:
    """Save a lasting fact about the user under a short key, e.g. key='preferred_area'.
    Saving the same key again replaces the old value."""
    return MEM["lt"].save_fact(key, value) if MEM["lt"] else "memory is off: not saved"


TOOLS = {t.name: t for t in [search_policy, multiply, save_fact]}
CORE = ("You are a company travel assistant. Use the tools. Cite policy chunk ids like [travel_policy#1]. "
        "Save lasting user facts (destination, preferred area) with save_fact. Answer briefly, plain text.")
EXTRA = int(sys.argv[sys.argv.index("--library") + 1]) if "--library" in sys.argv else 0
LIBRARY = [d.page_content for d in DOCUMENTS] + [            # simulated extra policies (realistic size)
    f"Policy P-{i:03d}: rules for {topic} - approvals, limits, documentation and exceptions apply; "
    f"requests go to the {topic} desk with a cost centre and a manager approval; see the intranet for forms."
    for i, topic in zip(range(EXTRA), ["procurement", "training", "relocation", "events", "equipment",
                                       "mobile phones", "parking", "visas", "gifts", "contractors"] * 10)]
STATIC_PROMPT = CORE + "\n\nAll company policies:\n" + "\n".join(LIBRARY)


# ---------- the harness ----------
class Harness:
    def __init__(self, enhanced):
        self.enhanced = enhanced
        self.model = get_llm().bind_tools(list(TOOLS.values()))
        self.tokens_in = self.tokens_out = self.calls = 0

    def context(self, question, steps, turns):
        """Enhanced mode: assemble the context for THIS call."""
        lt = MEM["lt"]
        phase = ("PLAN: search the policy for what you need." if not steps else
                 "COMPUTE/ANSWER: use the results below; multiply totals; cite chunk ids.")
        parts = [CORE, "## phase\n" + phase]
        if lt.current_facts():
            parts.append("## facts about the user (current values)\n" + json.dumps(lt.current_facts()))
        if (episode := lt.best_episode(question)):
            parts.append("## most relevant earlier session\n" + episode)
        if turns:
            parts.append("## last turn\n" + f"User: {turns[-1][0]}\nAssistant: {turns[-1][1]}")
            parts.append("## this session so far\n" + "\n".join(f"- {q}" for q, _ in turns))
        if steps:
            parts.append("## tool results so far\n" + "\n".join(f"- {s}" for s in steps))
        else:
            chunks = get_vector_db().similarity_search(question, k=2)
            parts.append("## possibly relevant policy\n" + "\n".join(f"[{d.metadata['chunk_id']}] {d.page_content}" for d in chunks))
        return "\n\n".join(parts)

    def turn(self, question, history, turns):
        steps, local = [], []
        for _ in range(6):
            if self.enhanced:
                messages = [SystemMessage(self.context(question, steps, turns)), HumanMessage(question)]
            else:
                messages = [SystemMessage(STATIC_PROMPT), *history, HumanMessage(question), *local]
            reply = self.model.invoke(messages)
            usage = reply.usage_metadata or {}
            self.tokens_in += usage.get("input_tokens", 0)
            self.tokens_out += usage.get("output_tokens", 0)
            self.calls += 1
            local.append(reply)
            if not reply.tool_calls:
                return reply.content
            for c in reply.tool_calls:
                result = str(TOOLS[c["name"]].invoke(c["args"]))
                steps.append(f"{c['name']}({json.dumps(c['args'])}) -> {' '.join(result.split())[:220]}")
                local.append(ToolMessage(result, tool_call_id=c["id"]))
        return "(step limit)"

    def session(self, questions, results, s_no):
        history, turns = [], []
        for q, expect in questions:
            answer = self.turn(q, history, turns)
            ok, fails = check(answer, expect)
            results.append({"session": s_no, "question": q, "answer": answer, "checks": expect, "passed": ok, "failed": fails})
            print(f"  s{s_no} {'PASS' if ok else 'FAIL'}  {q[:60]:<60} -> {' '.join(answer.split())[:80]}"
                  + (f"   missing/stale: {fails}" if fails else ""))
            history += [HumanMessage(q), AIMessage(answer)]
            turns.append((q, answer))
        if self.enhanced:                               # episodic memory: what happened in this session
            summary = get_llm().invoke("One sentence: what did the user want in this session?\n"
                                       + "\n".join(f"User: {q}\nAssistant: {a}" for q, a in turns)).content
            MEM["lt"].add_episode(summary)


def run(enhanced):
    shutil.rmtree(EPISODES, ignore_errors=True)
    FACTS.unlink(missing_ok=True)
    MEM["lt"] = LongTermMemory() if enhanced else None
    h, results = Harness(enhanced), []
    print(f"\n=== {'ENHANCED: dynamic context + session + long-term memory' if enhanced else 'BASELINE: fixed prompt, no memory'} ===")
    for s_no, questions in enumerate(SCENARIO, start=1):
        if enhanced:
            MEM["lt"] = LongTermMemory()                # a new session: reload from disk only
        h.session(questions, results, s_no)
    checks = [r for r in results if r["checks"]]
    return {"mode": "enhanced" if enhanced else "baseline", "passed": sum(r["passed"] for r in checks),
            "checked": len(checks), "model_calls": h.calls, "tokens_in": h.tokens_in, "tokens_out": h.tokens_out,
            "cost_usd": round(h.tokens_in * PRICE_IN / 1e6 + h.tokens_out * PRICE_OUT / 1e6, 5), "answers": results}


def main():
    base, enh = run(enhanced=False), run(enhanced=True)
    for r in (base, enh):
        r["tokens_per_call"] = round(r["tokens_in"] / max(r["model_calls"], 1))
        r["cost_per_correct"] = round(r["cost_usd"] / r["passed"], 5) if r["passed"] else None
    print(f"\n=== Before / after  (policy library: {len(LIBRARY)} documents) ===")
    print(f"  {'':<26}{'baseline':>12}{'enhanced':>12}")
    for label, key in [("quality checks passed", "passed"), ("model calls", "model_calls"),
                       ("input tokens", "tokens_in"), ("input tokens per call", "tokens_per_call"),
                       ("output tokens", "tokens_out"), ("cost (USD)", "cost_usd"),
                       ("cost per correct answer", "cost_per_correct")]:
        b, e = base[key], enh[key]
        suffix = f" / {base['checked']}" if key == "passed" else ""
        print(f"  {label:<26}{str(b) + suffix:>12}{str(e) + suffix:>12}")
    Path("benchmark_results.json").write_text(json.dumps({"baseline": base, "enhanced": enh}, indent=2))
    print("\nDetails (every answer and check): benchmark_results.json")


if __name__ == "__main__":
    main()
