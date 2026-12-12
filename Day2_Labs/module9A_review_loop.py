"""Module 9A - YOUR TURN: add a reviewer node and a revision loop to the LangGraph flow.

Module 9's graph was a straight line: START -> research -> write_email -> END.
Nothing checked the email. Add a reviewer and let the graph loop back:

    START -> research -> write_email -> review --approved--------------> END
                              ^           |
                              +-- revise -+   (at most MAX_REVISIONS times, then END anyway)

  TODO 1  review(state): deterministic checks - at most 80 words, at least one citation like [1],
          no "I think"/"probably". Returns approved, feedback (what to fix), revisions (+1 if rejected)
  TODO 2  after_review(state): "end" if approved or the revision limit is reached, else "write_email"
  TODO 3  build_graph(research_fn, write_fn): wire the nodes and the conditional edge

Run:    python module9A_review_loop.py          (Azure + rag_tool.py)
Check:  python module9A_review_loop.py --check  (offline: fake research and writer)
"""
import re
import sys
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

MAX_REVISIONS = 2
HEDGES = ("i think", "probably", "maybe")


class State(TypedDict, total=False):
    question: str
    research: str
    sources: list
    email: str
    approved: bool
    feedback: str
    revisions: int


def review(state: State) -> dict:
    # TODO 1: collect problems: > 80 words; no [n] citation (re.search(r"\[\d+\]", email));
    #         any word from HEDGES (case-insensitive). Return
    #         {"approved": not problems, "feedback": "; ".join(problems),
    #          "revisions": revisions + (0 if approved else 1)}     (revisions starts at 0 if missing)
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


def after_review(state: State) -> str:
    # TODO 2: "end" when approved, or when revisions >= MAX_REVISIONS; otherwise "write_email"
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def build_graph(research_fn, write_fn):
    builder = StateGraph(State)
    # TODO 3: add nodes "research", "write_email", "review"; edges START->research->write_email->review;
    #         then builder.add_conditional_edges("review", after_review, {"write_email": "write_email", "end": END})
    raise NotImplementedError("TODO 3")   # <- replace this line with your code
    return builder.compile()


# ---------------- real nodes (Azure) ----------------
def research(state):
    from rag_tool import rag_answer
    r = rag_answer(state["question"])
    return {"research": r["answer"], "sources": r["sources"]}


def write_email(state):
    from common import get_llm
    fix = f"\nA reviewer rejected the last draft: {state['feedback']}. Fix exactly that." if state.get("feedback") else ""
    prompt = ("Write a short, friendly email (max 80 words, plain text) answering the employee. Use only the "
              f"research notes and keep the citation numbers.{fix}\n\nQuestion: {state['question']}\n"
              f"Research notes: {state['research']}")
    return {"email": get_llm().invoke(prompt).content}


# ---------------- self-check helper (no need to change anything below this line) ----------------
_RESULTS = []


def _test(todo, what, fn):
    """Run one check. NotImplementedError = you have not started this TODO yet."""
    try:
        fn()
        status = "PASS"
    except NotImplementedError:
        status = "NOT DONE"
    except AssertionError as e:
        status = "FAIL: " + (str(e).splitlines()[0] if str(e) else "a check did not hold")
    except Exception as e:
        status = f"ERROR: {type(e).__name__}: " + (str(e).splitlines() or [""])[0][:200]
    _RESULTS.append(status == "PASS")
    print(f"  [{status.split(':')[0]:<8}] TODO {todo:<3} {what}" + (f"\n             {status}" if ":" in status else ""))


def _summary():
    done = sum(_RESULTS)
    print(f"\n{done}/{len(_RESULTS)} checks pass." + ("  All done - well done!" if done == len(_RESULTS)
                                                     else "  Finish the TODOs marked NOT DONE / FAIL."))
    raise SystemExit(0 if done == len(_RESULTS) else 1)
# ---------------------------------------------------------------------------------------------------


def check():
    print("Self-check (offline)\n")
    good = "Hi Asha, the Tokyo hotel cap is 260 USD per night [1]. Regards, HR"

    def t1():
        assert review({"email": good})["approved"] is True, "a short cited email must be approved"
        r = review({"email": "I think the cap is 260 USD.", "revisions": 0})
        assert r["approved"] is False and r["revisions"] == 1, "hedged, uncited email -> rejected, revisions 1"
        assert "citation" in r["feedback"], "feedback should mention the missing citation"
        assert review({"email": ("word " * 90) + "[1]"})["approved"] is False, "91 words -> rejected"
    _test(1, "review checks length, citation and hedging", t1)

    def t2():
        assert after_review({"approved": True, "revisions": 0}) == "end"
        assert after_review({"approved": False, "revisions": 1}) == "write_email"
        assert after_review({"approved": False, "revisions": MAX_REVISIONS}) == "end", "stop at the limit"
    _test(2, "after_review loops back until approved or out of revisions", t2)

    def t3():
        drafts = iter(["I think it's probably fine.", good])
        g = build_graph(lambda s: {"research": "cap 260 [1]", "sources": ["travel_policy#1"]},
                        lambda s: {"email": next(drafts)})
        nodes = [n for u in g.stream({"question": "q"}, stream_mode="updates") for n in u]
        assert nodes == ["research", "write_email", "review", "write_email", "review"], f"got path {nodes}"
    _test(3, "graph revises once, then ends approved", t3)
    _summary()


def main():
    graph = build_graph(research, write_email)
    question = "I'm travelling to Tokyo. What is the hotel limit?"
    for update in graph.stream({"question": question}, stream_mode="updates"):
        for node, changes in update.items():
            print(f"\n[{node}] " + "  ".join(f"{k}={str(v)[:90]!r}" for k, v in changes.items()))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
