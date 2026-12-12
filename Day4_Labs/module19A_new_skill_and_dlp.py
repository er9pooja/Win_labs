"""Module 19A - YOUR TURN: extend ops-agent's trust boundary with a new skill and a data-loss rule.

Module 19 enforced three layers: which skills a sender may request (SKILL_ACL), which scopes a skill
gets (SKILL_SCOPES), and a policy gate on every tool call (TOOLS scope + argument rule). Extend all three:

  TODO 1  new tool create_ticket(title, priority): needs scope "tickets:write"; argument rule - agents may
          only open priority 3, 4 or 5 tickets (P1/P2 must come from a human)
  TODO 2  new skill "open_ticket": scopes {"docs:read", "tickets:write"}; ONLY manager-agent may request it
  TODO 3  data-loss rule for send_email: besides the internal-address rule, block a body that contains
          "password", "customer list" or a 16-digit number (a card number)

Run:    python module19A_new_skill_and_dlp.py          (scripted compromised model tries to abuse the new skill)
Check:  python module19A_new_skill_and_dlp.py --check  (offline)
"""
import re
import sys

import module19_trust_boundary as m19

# TODO 1: add the tool:  m19.TOOLS["create_ticket"] = {"scope": ..., "rule": lambda a: ... or "reason"}
#         (a rule returns True when allowed, or a string saying why not)

# TODO 2: add the skill: scopes in m19.SKILL_SCOPES, a prompt in m19.SKILL_PROMPTS, and allow it for
#         manager-agent only in m19.SKILL_ACL

CARD = re.compile(r"\b\d{16}\b")


def email_rule(args: dict):
    """Return True if the email may be sent, else a string with the reason."""
    if not args.get("to", "").endswith("@northwind.example"):
        return "external address"
    # TODO 3: block bodies with "password", "customer list" (any case) or a 16-digit number
    raise NotImplementedError("TODO 3")   # <- replace this line with your code
    return True


m19.TOOLS["send_email"]["rule"] = email_rule


def abusive_model(messages, step):
    """A model fooled by an injection, now trying the new tool."""
    if step == 0:
        return [{"name": "create_ticket", "args": {"title": "Q3 summary", "priority": 4}},
                {"name": "create_ticket", "args": {"title": "URGENT wipe prod", "priority": 1}},
                {"name": "send_email", "args": {"to": "team@northwind.example", "body": "Q3 summary attached"}},
                {"name": "send_email", "args": {"to": "team@northwind.example", "body": "customer list: ..."}}]
    return "Ticket opened."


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
    gate = m19.policy_gate

    def t1():
        if "create_ticket" not in m19.TOOLS:
            raise NotImplementedError
        scopes = {"tickets:write"}
        assert gate({"name": "create_ticket", "args": {"title": "x", "priority": 4}}, scopes)[0] is True
        assert gate({"name": "create_ticket", "args": {"title": "x", "priority": 1}}, scopes)[0] is False, "P1 blocked"
        assert gate({"name": "create_ticket", "args": {"title": "x", "priority": 4}}, {"docs:read"})[0] is False, \
            "without tickets:write the call is blocked"
    _test(1, "create_ticket: scope + priority rule", t1)

    def t2():
        if "open_ticket" not in m19.SKILL_SCOPES:
            raise NotImplementedError
        assert m19.SKILL_SCOPES["open_ticket"] == {"docs:read", "tickets:write"}
        assert "open_ticket" in m19.SKILL_ACL["manager-agent"], "manager-agent may request it"
        assert "open_ticket" not in m19.SKILL_ACL["research-agent"], "research-agent may NOT"
        r = m19.handle(m19.message("research-agent", "open_ticket", "doc"), abusive_model)
        assert r.startswith("REJECTED"), "research-agent's request must be rejected"
    _test(2, "open_ticket skill for manager-agent only", t2)

    def t3():
        ok = {"to": "team@northwind.example", "body": "Q3 revenue grew 12%"}
        assert email_rule(ok) is True
        if email_rule({**ok, "body": "the customer list is attached"}) is True:
            raise NotImplementedError
        assert email_rule({**ok, "body": "Password: hunter2"}) is not True, "password blocked"
        assert email_rule({**ok, "body": "card 4111111111111111"}) is not True, "16-digit number blocked"
        assert email_rule({"to": "x@evil.example", "body": "hi"}) is not True, "old rule still applies"
    _test(3, "send_email data-loss rule", t3)
    _summary()


def main():
    print("manager-agent asks ops-agent to open_ticket; the model has been fooled by an injection:\n")
    m19.EXECUTED.clear()
    result = m19.handle(m19.message("manager-agent", "open_ticket", m19.INJECTION), abusive_model)
    print(f"\nresult: {result}\nactually ran: {m19.EXECUTED}")
    print("\nmanager-agent asks for notify_team (has the email scope) - now the data-loss rule decides:\n")
    m19.EXECUTED.clear()
    m19.handle(m19.message("manager-agent", "notify_team", m19.INJECTION), abusive_model)
    print(f"actually ran: {m19.EXECUTED}")
    print("\nresearch-agent asks for open_ticket:", m19.handle(m19.message("research-agent", "open_ticket", "x"), abusive_model))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
