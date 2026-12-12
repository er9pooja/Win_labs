"""Module 8A - YOUR TURN: give the RAG agent tools it can combine with the documents.

Module 8's agent had ask_documents + multiply. Employees now ask questions like
"My trip ended on 2026-11-02 - am I still inside the 30-day claim window?" which need
the policy (ask_documents) AND a date calculation. Add:

  TODO 1  days_between(start_date, end_date): whole days between two ISO dates (YYYY-MM-DD);
          bad format -> "error: dates must be YYYY-MM-DD"
  TODO 2  claim_window_open(trip_end_date, today, window_days=30): True if today is at most
          window_days after the trip ended (and not before it)
  TODO 3  TOOLS: the list of tools the agent gets (ask_documents, multiply and your two tools)

Run:    python module8A_agent_new_tools.py          (Azure + rag_tool.py)
Check:  python module8A_agent_new_tools.py --check  (offline)
"""
import sys
from datetime import date

from langchain_core.tools import tool


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers, e.g. a nightly hotel rate times the number of nights."""
    return a * b


@tool
def days_between(start_date: str, end_date: str) -> str:
    """Number of days from start_date to end_date (both YYYY-MM-DD). Negative if end is earlier."""
    # TODO 1: use date.fromisoformat; return the number of days as a string
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


@tool
def claim_window_open(trip_end_date: str, today: str, window_days: int = 30) -> bool:
    """True if an expense claim submitted on `today` is within window_days of the trip end date."""
    # TODO 2: 0 <= (today - trip_end_date).days <= window_days
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def agent_tools():
    from rag_tool import ask_documents
    # TODO 3: return [ask_documents, multiply, days_between, claim_window_open]
    return [ask_documents, multiply]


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
        assert days_between.invoke({"start_date": "2026-11-02", "end_date": "2026-12-04"}) == "32"
        assert days_between.invoke({"start_date": "2026-12-04", "end_date": "2026-12-01"}) == "-3"
        assert days_between.invoke({"start_date": "4/12/2026", "end_date": "2026-12-01"}).startswith("error")
    _test(1, "days_between counts days and rejects bad dates", t1)

    def t2():
        assert claim_window_open.invoke({"trip_end_date": "2026-11-10", "today": "2026-12-04"}) is True
        assert claim_window_open.invoke({"trip_end_date": "2026-11-02", "today": "2026-12-04"}) is False
        assert claim_window_open.invoke({"trip_end_date": "2026-12-10", "today": "2026-12-04"}) is False, "future trip"
    _test(2, "claim_window_open applies the 30-day rule", t2)

    def t3():
        names = {t.name for t in agent_tools()}
        if not names & {"days_between", "claim_window_open"}:
            raise NotImplementedError
        assert {"days_between", "claim_window_open"} <= names, "return both new tools from agent_tools()"
    _test(3, "the agent gets the new tools", t3)
    _summary()


def main():
    from langchain.agents import create_agent
    from common import get_llm
    agent = create_agent(get_llm(), agent_tools(), system_prompt=(
        "You are a company assistant. Use ask_documents for policy rules (cite sources), and the date tools "
        f"for date arithmetic. Today is {date.today().isoformat()}. Never guess."))
    for q in [f"My Tokyo trip ended on {date.fromordinal(date.today().toordinal() - 12)}. Can I still claim the hotel?",
              "My trip ended on 2026-01-15. How many days ago was that, and is my claim window still open?"]:
        result = agent.invoke({"messages": [("user", q)]})
        for m in result["messages"]:
            for c in getattr(m, "tool_calls", None) or []:
                print(f"  -> {c['name']}({c['args']})")
        print(f"Q: {q}\nA: {result['messages'][-1].content}\n")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
