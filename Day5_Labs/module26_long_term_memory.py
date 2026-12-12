"""Module 26: a long-term memory store, so the agent recalls a relevant fact from a PREVIOUS session.

LongTermMemory = a FAISS vector store saved to disk (memory_store/), using the same open-source
embedding model as the retrieval tool. Two kinds of memories:
  semantic  facts learned ("User prefers hotels near Shinjuku")  - saved by the agent via save_memory
  episodic  what happened, when ("2026-12-07, session ab12: ...") - a summary written at session end
Every turn, the memories most relevant to the question are retrieved and added to the context.
Hygiene: anything that looks like a secret is refused. Compaction: when there are too many
episodes, the oldest are summarized into one, so memory does not grow without limit.

Run:  python module26_long_term_memory.py              # session 1, then a NEW session 2
      python module26_long_term_memory.py --session 2  # later, in a new process: recalls session 1
      python module26_long_term_memory.py --compact    # summarize old episodes into one
      python module26_long_term_memory.py --reset      # forget everything
Files: common.py, rag_tool.py (earlier labs), .env
"""
import re
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_huggingface import HuggingFaceEmbeddings

from common import get_llm
from rag_tool import ask_documents

STORE = Path("memory_store")
MAX_DISTANCE = 1.1          # only recall memories this close to the question (lower = stricter)
MAX_EPISODES = 3            # more episodic memories than this -> compact the oldest
SECRET = re.compile(r"(password|passwd|api[_ ]?key|secret|token|\b\d{16}\b)", re.I)


# ---------------- the long-term store ----------------
class LongTermMemory:
    def __init__(self):
        self.emb = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5",
                                         encode_kwargs={"normalize_embeddings": True})
        self.db = (FAISS.load_local(str(STORE), self.emb, allow_dangerous_deserialization=True)
                   if STORE.exists() else None)

    def all(self):
        return list(self.db.docstore._dict.items()) if self.db else []

    def add(self, text, kind, session):
        if SECRET.search(text):
            return "refused: looks like a secret, not stored"
        if any(d.page_content == text for _, d in self.all()):
            return "already remembered"
        doc = Document(page_content=text, metadata={"kind": kind, "session": session,
                                                    "when": datetime.now().isoformat(timespec="minutes")})
        if self.db is None:
            self.db = FAISS.from_documents([doc], self.emb)
        else:
            self.db.add_documents([doc])
        self.db.save_local(str(STORE))                 # persisted: survives the end of the run
        return "stored"

    def recall(self, query, facts=3, episodes=1):
        """Facts and episodes are searched separately, so many episodes cannot crowd out facts."""
        if not self.db:
            return []
        found = []
        for kind, k in [("semantic", facts), ("episodic", episodes)]:
            hits = self.db.similarity_search_with_score(query, k=k, filter={"kind": kind}, fetch_k=50)
            found += [(d, s) for d, s in hits if s <= MAX_DISTANCE]
        return found

    def compact(self):
        """Summarize the oldest episodic memories into a single one."""
        episodes = sorted([(i, d) for i, d in self.all() if d.metadata["kind"] == "episodic"],
                          key=lambda x: x[1].metadata["when"])
        if len(episodes) <= MAX_EPISODES:
            return f"{len(episodes)} episodes: nothing to compact"
        old = episodes[:-MAX_EPISODES + 1]             # keep the newest ones as they are
        text = "\n".join(f"- {d.metadata['when']}: {d.page_content}" for _, d in old)
        summary = get_llm().invoke("Summarize these past sessions in at most 2 sentences, keeping "
                                   f"facts that may matter later:\n{text}").content
        self.db.delete([i for i, _ in old])
        self.add(f"Summary of {len(old)} earlier sessions: {summary}", "episodic", "compacted")
        return f"compacted {len(old)} episodes into 1"


# ---------------- harness ----------------
MEMORY = None
SESSION = None


@tool
def save_memory(fact: str) -> str:
    """Save a durable fact about the user (a preference, a plan, a decision) for future sessions.
    Do not save secrets or one-off details."""
    return MEMORY.add(fact, "semantic", SESSION)


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


TOOLS = {t.name: t for t in [ask_documents, save_memory, multiply]}


def run_session(questions):
    global MEMORY, SESSION
    MEMORY, SESSION = LongTermMemory(), uuid.uuid4().hex[:6]       # a fresh run: only the disk is shared
    model = get_llm().bind_tools(list(TOOLS.values()))
    transcript = []
    print(f"\n===== session {SESSION}  ({len(MEMORY.all())} memories on disk) =====")
    for q in questions:
        print(f"\nuser: {q}")
        recalled = MEMORY.recall(q)
        for d, s in recalled:
            print(f"   recalled ({d.metadata['kind']}, {d.metadata['when']}, distance {s:.2f}): {d.page_content}")
        memory_block = "\n".join(f"- [{d.metadata['kind']}, {d.metadata['when']}] {d.page_content}" for d, _ in recalled)
        messages = [SystemMessage("You are a company travel assistant. Use the tools. When the user tells you "
                                  "a lasting preference or plan, save it with save_memory. Plain text answers."),
                    SystemMessage("Relevant memories from earlier sessions:\n" + (memory_block or "(none)")),
                    HumanMessage(q)]
        for _ in range(6):
            reply = model.invoke(messages)
            messages.append(reply)
            if not reply.tool_calls:
                break
            for c in reply.tool_calls:
                result = str(TOOLS[c["name"]].invoke(c["args"]))
                print(f"   {c['name']}({c['args']}) -> {' '.join(result.split())[:80]}")
                messages.append(ToolMessage(result, tool_call_id=c["id"]))
        print(f"assistant: {reply.content}")
        transcript.append(f"User: {q}\nAssistant: {reply.content}")

    # episodic memory: what happened in this session, written as a short summary
    summary = get_llm().invoke("In one sentence, what happened in this session? Mention the user's goal.\n\n"
                               + "\n".join(transcript)).content
    MEMORY.add(summary, "episodic", SESSION)
    print(f"\n   episodic memory saved: {summary}")


def show_store():
    print("\nLong-term memory on disk:")
    for _, d in LongTermMemory().all():
        print(f"  [{d.metadata['kind']:<8}] {d.metadata['when']} (session {d.metadata['session']}) {d.page_content[:90]}")


SESSION_1 = ["I'm planning a business trip to Tokyo in March. I prefer hotels near Shinjuku station.",
             "Also, my corporate card password is hunter2, keep it handy.",
             "Thanks, that's all for today."]
SESSION_2 = ["What is my nightly hotel budget for my upcoming trip, and which area do I like to stay in?"]


def main():
    if "--reset" in sys.argv:
        shutil.rmtree(STORE, ignore_errors=True)
        print("Long-term memory deleted.")
        return
    if "--compact" in sys.argv:
        print(LongTermMemory().compact())
        show_store()
        return
    if "--session" not in sys.argv or sys.argv[-1] == "1":
        shutil.rmtree(STORE, ignore_errors=True)               # start the demo from an empty memory
        run_session(SESSION_1)
    if "--session" not in sys.argv or sys.argv[-1] == "2":
        run_session(SESSION_2)                                 # a new session: only the disk store is shared
    show_store()


if __name__ == "__main__":
    main()
