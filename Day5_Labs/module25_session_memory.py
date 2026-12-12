"""Module 25: session memory for the harness, so an agent remembers its own earlier steps
within ONE run (short-term memory; nothing is kept after the run ends).

SessionMemory has three parts:
  steps   structured log of every tool call: turn, tool, arguments, result   (episodic)
  cache   results of STABLE tools, reused instead of re-running them         (key-value)
          volatile tools (e.g. the current time) are never cached: re-derived every time
  notes   facts the agent chooses to keep, via the `remember` tool           (key-value)

The raw chat history is trimmed to the last turn (a tight context budget). The memory block
the harness adds to every model call is what lets the agent still know what it did earlier.

Run:  python module25_session_memory.py              # with session memory
      python module25_session_memory.py --no-memory  # same session, no memory: watch it forget
Files: common.py, rag_tool.py (from earlier labs), .env
"""
import json
import sys
import uuid
from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from common import get_llm
from rag_tool import ask_documents

KEEP_TURNS = 1                     # raw history kept: only the previous question + answer


# ---------------- tools ----------------
@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@tool
def current_time() -> str:
    """The current local time."""
    return datetime.now().strftime("%H:%M:%S")


@tool
def remember(key: str, value: str) -> str:
    """Save a fact to session memory so you can use it later in this session."""
    return "saved"                 # the harness stores it (see run_tool)


TOOLS = {t.name: t for t in [ask_documents, multiply, current_time, remember]}
CACHEABLE = {"ask_documents", "multiply"}      # stable: worth remembering
# current_time is volatile -> never cached, always re-derived


# ---------------- session memory ----------------
class SessionMemory:
    def __init__(self):
        self.run_id = uuid.uuid4().hex[:8]
        self.steps, self.cache, self.notes = [], {}, {}

    @staticmethod
    def key(name, args):
        return f"{name}:{json.dumps(args, sort_keys=True)}"

    def record(self, turn, name, args, result, from_cache=False):
        self.steps.append({"step": len(self.steps) + 1, "turn": turn, "tool": name, "args": args,
                           "result": " ".join(str(result).split())[:160], "from_cache": from_cache})

    def block(self):
        """Compact summary added to every model call (instead of the full raw history)."""
        lines = [f"Session memory (run {self.run_id}). Steps you already took:"]
        for s in self.steps:
            lines.append(f"  {s['step']}. [turn {s['turn']}] {s['tool']}({json.dumps(s['args'])}) -> {s['result']}"
                         + ("  (reused from memory)" if s["from_cache"] else ""))
        if not self.steps:
            lines.append("  (none yet)")
        lines.append("Notes: " + (json.dumps(self.notes) if self.notes else "(none)"))
        return "\n".join(lines)


# ---------------- harness ----------------
class Harness:
    def __init__(self, use_memory=True):
        self.memory = SessionMemory() if use_memory else None
        self.model = get_llm().bind_tools(list(TOOLS.values()))
        self.history = []                          # completed turns: (question, answer)
        self.executions = 0                        # tool runs that really happened

    def run_tool(self, turn, call):
        name, args = call["name"], call["args"]
        m = self.memory
        if m and name == "remember":
            m.notes[args["key"]] = args["value"]
        if m and name in CACHEABLE and m.key(name, args) in m.cache:
            result = m.cache[m.key(name, args)]
            m.record(turn, name, args, result, from_cache=True)
            print(f"   {name}({json.dumps(args)[:60]}) -> reused from session memory")
            return result
        result = str(TOOLS[name].invoke(args)) if name in TOOLS else "unknown tool"
        self.executions += name != "remember"
        if m:
            if name in CACHEABLE:
                m.cache[m.key(name, args)] = result
            m.record(turn, name, args, result)
        print(f"   {name}({json.dumps(args)[:60]}) -> {' '.join(result.split())[:70]}")
        return result

    def ask(self, turn, question):
        messages = [SystemMessage("You are a company assistant. Use the tools. Answer briefly in plain text. "
                                  "Use session memory, if given, instead of repeating work.")]
        if self.memory:
            messages.append(SystemMessage(self.memory.block()))
        for q, a in self.history[-KEEP_TURNS:]:        # tight context budget: only the last turn
            messages += [HumanMessage(q), AIMessage(a)]
        messages.append(HumanMessage(question))
        for _ in range(6):
            reply = self.model.invoke(messages)
            messages.append(reply)
            if not reply.tool_calls:
                self.history.append((question, reply.content))
                return reply.content
            for call in reply.tool_calls:
                messages.append(ToolMessage(self.run_tool(turn, call), tool_call_id=call["id"]))
        return "(step limit)"


SESSION = [
    "What is the hotel limit per night in Tokyo?",
    "Remember that limit as tokyo_cap. What is the total for 4 nights?",
    "What time is it?",
    "Which tools did you use in this session, in order? And what was the very first question about?",
    "What is the hotel limit per night in Tokyo again?",
]


def main():
    use_memory = "--no-memory" not in sys.argv
    h = Harness(use_memory)
    print(f"Session memory: {'ON' if use_memory else 'OFF'}   (raw history kept: last {KEEP_TURNS} turn)")
    for turn, question in enumerate(SESSION, start=1):
        print(f"\n[turn {turn}] {question}")
        print(f"   answer: {h.ask(turn, question)}")
    print(f"\nTool executions that really ran: {h.executions}")
    if h.memory:
        reused = sum(s["from_cache"] for s in h.memory.steps)
        print(f"Steps reused from memory: {reused}.  Notes: {h.memory.notes}")
        print("\nFinal memory block:\n" + h.memory.block())


if __name__ == "__main__":
    main()
