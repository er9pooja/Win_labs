"""Module 20A - YOUR TURN: one more round of back-and-forth in the hotel-claim workflow.

In Module 20 the specialist asks the requester for the city, then for approval above 500 USD.
Finance now also needs a cost centre on every claim above 300 USD. The specialist's decision logic is
written below as one pure function (the same rules as wf_specialist.work), so you can extend and test it:

  TODO 1  decide(task): after the city check, a claim above COST_CENTRE_LIMIT without "cost_centre" ->
          ask "Which cost centre should this claim be charged to?" (state input-required)
  TODO 2  answer(question): the requester's side - reply {"cost_centre": "CC-410"} to that question
          (keep the existing city and approval answers)
  TODO 3  run_conversation(inputs): loop decide -> answer -> merge until completed/failed (max 6 turns);
          return the list of questions asked and the final decision

Run:    python module20A_cost_centre.py          (prints the conversation for three claims)
Check:  python module20A_cost_centre.py --check  (offline)
Then:   copy your rule into wf_specialist.work() and the answer into wf_requester.answer(), and run
        python wf_requester.py to see the extra round in the cross-agent trace (needs Redis).
"""
import sys

RATES = {"tokyo": 260, "london": 260, "singapore": 260}
AUTO_APPROVE_LIMIT = 500
COST_CENTRE_LIMIT = 300


def decide(task: dict) -> dict:
    """Returns {"state": "input-required", "question": ...} | {"state": "completed", "result": ...} | failed."""
    if "city" not in task:
        return {"state": "input-required", "question": "Which city are you staying in?"}
    amount = RATES.get(task["city"].lower(), 180) * task["nights"]
    # TODO 1: the cost-centre question goes here (before the approval check)
    raise NotImplementedError("TODO 1")   # <- replace this line with your code
    if amount > AUTO_APPROVE_LIMIT and "approved" not in task:
        return {"state": "input-required",
                "question": f"Claim is {amount} USD, above the {AUTO_APPROVE_LIMIT} USD auto-approval limit. Approve?"}
    if task.get("approved") is False:
        return {"state": "failed", "error": "claim not approved"}
    cc = f", cost centre {task['cost_centre']}" if "cost_centre" in task else ""
    return {"state": "completed", "result": f"Claim filed: {amount} USD for {task['nights']} nights in {task['city']}{cc}"}


def answer(question: str) -> dict:
    if "city" in question.lower():
        return {"city": "Tokyo"}
    # TODO 2: reply to the cost-centre question with {"cost_centre": "CC-410"}
    raise NotImplementedError("TODO 2")   # <- replace this line with your code
    if "approve" in question.lower():
        return {"approved": True}
    return {}


def run_conversation(inputs: dict, max_turns: int = 6) -> tuple[list[str], dict]:
    # TODO 3: task = dict(inputs); repeat: d = decide(task); if input-required -> record the question,
    #         task.update(answer(question)); else return (questions, d). After max_turns -> failed "too many turns"
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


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
        d = decide({"city": "Tokyo", "nights": 2})                    # 520 USD
        if "cost centre" not in d.get("question", ""):
            raise NotImplementedError
        assert decide({"city": "Pune", "nights": 1})["state"] == "completed", "180 USD needs no cost centre"
        assert "Approve" in decide({"city": "Tokyo", "nights": 2, "cost_centre": "CC-1"})["question"]
    _test(1, "specialist asks for a cost centre above 300 USD", t1)

    def t2():
        assert answer("Which cost centre should this claim be charged to?") == {"cost_centre": "CC-410"}
        assert answer("Which city are you staying in?") == {"city": "Tokyo"}
    _test(2, "requester answers the new question", t2)

    def t3():
        qs, final = run_conversation({"nights": 3})
        assert len(qs) == 3, f"city, cost centre, approval expected - got {qs}"
        assert final["state"] == "completed" and "CC-410" in final["result"], f"got {final}"
        qs, final = run_conversation({"nights": 1, "city": "Pune"})
        assert qs == [] and final["state"] == "completed"
    _test(3, "run_conversation drives the task to completion", t3)
    _summary()


def main():
    for inputs in [{"nights": 3}, {"nights": 1, "city": "Pune"}, {"nights": 2, "city": "London"}]:
        print(f"\nclaim {inputs}")
        qs, final = run_conversation(inputs)
        for q in qs:
            print(f"  specialist asks: {q}\n  requester:       {answer(q)}")
        print(f"  -> {final}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
