"""Module 30A - YOUR TURN: a new graph question type, and a keyword router that stops missing graph questions.

In Module 30 the agent chose between search_documents (text) and graph_query (relationships), and the
simple keyword router missed "Who looks after billing-db?" because no keyword gave it away.

  TODO 1  team_inventory(team): everything a team owns, grouped by node type, plus who is on call:
          {"team": .., "owns": {"Service": [...], "Database": [...]}, "on_call": [...]}; unknown team -> {"error": ...}
  TODO 2  better_router(question): Module 30's keyword_router, PLUS: if the question names any node of the
          graph (case-insensitive, e.g. "billing-db", "ERR-5003"), add graph_query - and if none of
          TEXT_WORDS is in it, drop search_documents (it was only the fallback). Must score 7/7 on QUESTIONS
  TODO 3  team_inventory_tool: wrap team_inventory as a LangChain @tool (with a clear description) so the
          agent can call it; agent_tools() returns the three tools

Run:    python module30A_router_and_tool.py          (router scores + an agent run with the new tool, Azure)
Check:  python module30A_router_and_tool.py --check  (offline)
"""
import json
import sys

from langchain_core.tools import tool

from module29_graph_traversal import G, NODES
from module30_graph_and_vector import QUESTIONS, TEXT_WORDS, graph_query, keyword_router, search_documents


def team_inventory(team: str) -> dict:
    # TODO 1: owned = nodes u with an edge u -OWNED_BY-> team; on_call = nodes p with p -ON_CALL_FOR-> team
    #         sort every list
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


def better_router(question: str) -> set:
    # TODO 2
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


# TODO 3: @tool def team_inventory_tool(team: str) -> str: """<description>"""  return json.dumps(team_inventory(team))


def agent_tools():
    return [search_documents, graph_query] + ([team_inventory_tool] if "team_inventory_tool" in globals() else [])


def score(router):
    return sum(router(q) == needed for q, needed in QUESTIONS)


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

    def t1():
        r = team_inventory("Billing Team")
        assert r["owns"] == {"Database": ["billing-db"], "Service": ["billing-api", "notification-svc"]}, f"got {r}"
        assert r["on_call"] == ["Ravi (on call)"]
        assert "error" in team_inventory("Marketing")
    _test(1, "team_inventory groups owned nodes and on-call", t1)

    def t2():
        s = score(better_router)
        assert s == len(QUESTIONS), f"better_router scores {s}/{len(QUESTIONS)} (keyword_router: {score(keyword_router)})"
        assert better_router("What is the hotel limit per night in Tokyo?") == {"search_documents"}
    _test(2, "better_router scores 7/7", t2)

    def t3():
        if "team_inventory_tool" not in globals():
            raise NotImplementedError
        out = json.loads(team_inventory_tool.invoke({"team": "Platform Ops"}))
        assert "tracking-api" in out["owns"]["Service"]
        assert len(team_inventory_tool.description) > 40, "write a description the model can use"
    _test(3, "team_inventory_tool wraps it for the agent", t3)
    _summary()


def main():
    print(f"Router scores: keyword_router {score(keyword_router)}/{len(QUESTIONS)}, "
          f"better_router {score(better_router)}/{len(QUESTIONS)}\n")
    from langchain.agents import create_agent
    from common import get_llm
    agent = create_agent(get_llm(), agent_tools(), system_prompt="IT operations assistant. Use the tools. Plain text.")
    q = "What does the Billing Team own, who is on call, and what does the runbook say about ERR-5003?"
    result = agent.invoke({"messages": [("user", q)]})
    for m in result["messages"]:
        for c in getattr(m, "tool_calls", None) or []:
            print(f"  -> {c['name']}({c['args']})")
    print(f"\nQ: {q}\nA: {result['messages'][-1].content}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
