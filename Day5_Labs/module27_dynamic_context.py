"""Module 27: replace a fixed system prompt with context that is assembled dynamically,
before every model call, from the task so far.

Static:  one big system prompt written at the start: every instruction, every policy document,
         the user profile. Same text on every call, whether it is needed or not.
Dynamic: ContextAssembler rebuilds the context on every call from prioritized sections:
           1 core instructions            always
           2 phase instructions           from the task so far: plan -> compute -> answer
           3 live tool results            what this run has found (newest first)
           4 retrieved policy chunks      searched with the question + the latest step
           5 long-term memories           from Module 26's store, if it exists
           6 user profile                 lowest priority
         Sections are added in priority order; one that does not fit is trimmed to the space left.
         Each call sends ONLY the assembled context + the task (no growing message history).

Run:  python module27_dynamic_context.py            # dynamic context
      python module27_dynamic_context.py --static   # the same task with a fixed prompt
      python module27_dynamic_context.py --budget 250   # a tight budget: watch what gets cut
Files: common.py, rag_tool.py, module26_long_term_memory.py (optional memory), .env
"""
import json
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from common import get_llm
from rag_tool import DOCUMENTS, get_vector_db

BUDGET = int(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else 600   # tokens
TASK = ("I'm going to Tokyo for 3 nights. What is the most I can claim for the hotel, "
        "and what must I do if my laptop is stolen during the trip?")
PROFILE = "Employee: Asha Rao, Sales, based in Bengaluru, travels monthly, prefers short answers."


def tokens(text):
    return len(text) // 4                         # rough estimate: ~4 characters per token


# ---------------- tools ----------------
@tool
def search_policy(query: str) -> str:
    """Search company policies. Returns chunks with ids to cite, e.g. [travel_policy#1]."""
    hits = get_vector_db().similarity_search(query, k=2)
    return "\n".join(f"[{d.metadata['chunk_id']}] {d.page_content}" for d in hits)


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers, e.g. a nightly rate times the number of nights."""
    return a * b


TOOLS = {t.name: t for t in [search_policy, multiply]}

# ---------------- the static way: everything, fixed at the start ----------------
PHASES = {
    "plan": "Phase PLAN: split the question into parts and call search_policy for each part.",
    "compute": "Phase COMPUTE: you have policy facts. Use multiply for any totals before answering.",
    "answer": "Phase ANSWER: answer every part briefly, citing chunk ids like [travel_policy#1].",
}
CORE = "You are a company travel assistant. Use the tools. Plain text."
STATIC_PROMPT = "\n\n".join([CORE, *PHASES.values(),
                             "All company policies:\n" + "\n".join(d.page_content for d in DOCUMENTS),
                             "User profile: " + PROFILE])


# ---------------- the dynamic way ----------------
class ContextAssembler:
    def __init__(self, budget):
        self.budget = budget
        self.memory = None
        if Path("memory_store").exists():           # long-term memory from Module 26, if present
            from module26_long_term_memory import LongTermMemory
            self.memory = LongTermMemory()

    @staticmethod
    def phase(steps):
        """Work out where the task is, from the steps taken so far."""
        if not steps:
            return "plan"
        names = [s["tool"] for s in steps]
        if "search_policy" in names and "multiply" not in names:
            return "compute"
        return "answer"

    def build(self, question, steps):
        phase = self.phase(steps)
        latest = steps[-1]["args"] if steps else {}
        query = question + " " + " ".join(str(v) for v in latest.values())      # retrieval follows the task
        seen = " ".join(s["result"] for s in steps)
        chunks = [d for d in get_vector_db().similarity_search(query, k=2)
                  if f"[{d.metadata['chunk_id']}]" not in seen]                 # skip what we already have
        sections = [                                  # (priority, name, text) - lower number = more important
            (1, "core", CORE),
            (2, f"phase:{phase}", PHASES[phase]),
            (3, "tool results", "\n".join(f"- {s['tool']}({json.dumps(s['args'])}) -> {s['result']}"
                                          for s in reversed(steps))),
            (4, "retrieved policy", "\n".join(f"[{d.metadata['chunk_id']}] {d.page_content}" for d in chunks)),
            (5, "memories", "\n".join(d.page_content for d, _ in self.memory.recall(question)) if self.memory else ""),
            (6, "user profile", PROFILE),
        ]
        used, parts, report = 0, [], []
        for _, name, text in sorted(sections):
            if not text:
                continue
            cost, room = tokens(text), self.budget - used
            if cost > room:
                if room < 20:
                    report.append(f"{name}: CUT ({cost} tok)")
                    continue
                text = text[:room * 4] + " ...(trimmed)"          # keep the most important part
                report.append(f"{name}: TRIMMED {cost}->{tokens(text)}")
            else:
                report.append(f"{name} ({cost})")
            used += tokens(text)
            parts.append(f"## {name}\n{text}")
        return "\n\n".join(parts), used, report


def run(static):
    model = get_llm().bind_tools(list(TOOLS.values()))
    assembler = None if static else ContextAssembler(BUDGET)
    steps, totals = [], []
    history = []                                     # static mode only: the usual growing message list
    print(f"Mode: {'STATIC fixed prompt' if static else f'DYNAMIC context, budget {BUDGET} tokens'}")
    print(f"Task: {TASK}\n")
    for call_no in range(1, 8):
        if static:
            messages = [SystemMessage(STATIC_PROMPT), HumanMessage(TASK), *history]
            report = ["fixed prompt + full history"]
        else:
            system, _, report = assembler.build(TASK, steps)
            messages = [SystemMessage(system), HumanMessage(TASK)]   # rebuilt from scratch every call
        prompt = sum(tokens(str(m.content) + json.dumps(getattr(m, "tool_calls", []) or "")) for m in messages)
        totals.append(prompt)
        print(f"[call {call_no}] prompt {prompt} tok: {', '.join(report)}")
        reply = model.invoke(messages)
        history.append(reply)
        if not reply.tool_calls:
            print(f"\nAnswer: {reply.content}")
            break
        for c in reply.tool_calls:
            result = str(TOOLS[c["name"]].invoke(c["args"]))
            steps.append({"tool": c["name"], "args": c["args"], "result": " ".join(result.split())[:200]})
            history.append(ToolMessage(result, tool_call_id=c["id"]))
            print(f"   {c['name']}({json.dumps(c['args'])}) -> {' '.join(result.split())[:70]}")
    print(f"\nPrompt tokens per call: {totals} = {sum(totals)} in total over {len(totals)} model calls")


if __name__ == "__main__":
    run("--static" in sys.argv)
