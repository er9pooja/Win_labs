"""Module 2A - YOUR TURN: add fields and a business rule to the structured output.

Module 2 turned a ticket into TicketTriage(category, priority, summary) with a retry loop.
Your support lead now wants two more fields and one rule:

  TODO 1  add   sentiment: "positive" | "neutral" | "negative"
                needs_human: bool
  TODO 2  rule  a priority-5 ticket MUST have needs_human = True   (a Pydantic model_validator)
  TODO 3  update SYSTEM so the model knows about the new fields and the rule

The retry loop from Module 2 is unchanged: if the model breaks your rule, the validation
error goes back to it and it corrects itself.

Run:    python module2A_more_fields.py          (Azure)
Check:  python module2A_more_fields.py --check  (offline)
"""
import sys
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator


class TicketTriage(BaseModel):
    category: Literal["billing", "technical", "account", "other"]
    priority: int = Field(ge=1, le=5)
    summary: str = Field(max_length=120)
    # TODO 1: add the two new fields here

    # TODO 2: add a model_validator(mode="after") that raises ValueError when priority == 5
    #         and needs_human is not True. Return self otherwise.


SYSTEM = ('Triage the support ticket. Reply ONLY with JSON: '
          '{"category": "billing" | "technical" | "account" | "other", '
          '"priority": integer 1-5 (5 = most urgent), "summary": "at most 120 characters"}')
# TODO 3: rewrite SYSTEM so it also asks for "sentiment" (positive|neutral|negative) and
#         "needs_human" (true|false), and states the rule: priority 5 -> needs_human true.


def triage(ticket, max_retries=3):
    from common import get_client
    client, model = get_client()
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ticket}]
    for attempt in range(1, max_retries + 1):
        raw = client.chat.completions.create(model=model, messages=messages,
                                             response_format={"type": "json_object"}).choices[0].message.content
        try:
            return TicketTriage.model_validate_json(raw)
        except ValidationError as e:
            print(f"  attempt {attempt}: invalid -> {e.errors(include_url=False)[0]['msg']}")
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": f"Fix this JSON. Errors: {e.errors(include_url=False)}"}]
    raise RuntimeError("no valid TicketTriage")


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
    good = {"category": "technical", "priority": 2, "summary": "kubectl timeout"}

    def t1():
        fields = TicketTriage.model_fields
        if "sentiment" not in fields and "needs_human" not in fields:
            raise NotImplementedError
        assert "sentiment" in fields and "needs_human" in fields, "add both fields"
        TicketTriage(**good, sentiment="neutral", needs_human=False)
        try:
            TicketTriage(**good, sentiment="angry", needs_human=False)
            raise AssertionError("sentiment 'angry' should be rejected")
        except ValidationError:
            pass
    _test(1, "sentiment and needs_human fields exist and are validated", t1)

    def t2():
        if "needs_human" not in TicketTriage.model_fields:
            raise NotImplementedError
        urgent = {**good, "priority": 5, "sentiment": "negative"}
        TicketTriage(**urgent, needs_human=True)
        try:
            TicketTriage(**urgent, needs_human=False)
            raise AssertionError("priority 5 with needs_human=false must fail validation")
        except ValidationError:
            pass
    _test(2, "priority 5 requires needs_human = true", t2)

    def t3():
        if "sentiment" not in SYSTEM:
            raise NotImplementedError
        assert "needs_human" in SYSTEM, "SYSTEM must mention both new fields"
        assert "5" in SYSTEM.split("needs_human")[-1] or "priority 5" in SYSTEM, "state the priority-5 rule in SYSTEM"
    _test(3, "SYSTEM prompt describes the new fields and the rule", t3)
    _summary()


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        for t in ["Production lab VMs for 40 students are all down before class!",
                  "Thanks, the new billing page is great. Can I get a GST invoice?"]:
            print(t, "\n  ->", triage(t).model_dump())
