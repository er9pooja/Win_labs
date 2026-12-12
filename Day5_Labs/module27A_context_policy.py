"""Module 27A - YOUR TURN: a smarter context-assembly policy.

Module 27's ContextAssembler adds sections in priority order and TRIMS the one that does not fit.
Trimming a policy chunk mid-sentence can drop the exact number the model needs. Write a new fitting
policy, and a new task phase:

  TODO 1  fit(sections, budget): sections = [(priority, name, text, can_trim)]. Add in priority order.
          A section that does not fit is DROPPED if can_trim is False, or trimmed at a sentence end
          (". ") if can_trim is True. Return (kept [(name, text)], report [str]) - report says
          "name: kept" | "name: trimmed" | "name: dropped"
  TODO 2  tokens(text): the same ~4 characters per token estimate, but never 0 for non-empty text
  TODO 3  phase(steps): Module 27's plan -> compute -> answer, plus a "verify" phase: once multiply has run,
          if no step after it was search_policy, the phase is "verify" (re-check the number against the policy)

Run:    python module27A_context_policy.py          (shows your fit() on Module 27's sections at 3 budgets)
Check:  python module27A_context_policy.py --check  (offline)
"""
import sys


def tokens(text: str) -> int:
    # TODO 2
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def fit(sections: list[tuple], budget: int) -> tuple[list, list]:
    # TODO 1: sort by priority; skip empty text; trimming keeps whole sentences only
    #         (text[: text.rfind(". ", 0, room_chars) + 1]); if nothing whole fits -> dropped
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


def phase(steps: list[dict]) -> str:
    names = [s["tool"] for s in steps]
    if not names:
        return "plan"
    if "search_policy" in names and "multiply" not in names:
        return "compute"
    # TODO 3: "verify" when multiply ran and no search_policy came after the LAST multiply
    raise NotImplementedError("TODO 3")   # <- replace this line with your code
    return "answer"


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
    policy = "Hotel cap is 260 USD in Tokyo. Claims within 30 days. Receipts over 25 USD."

    def t1():
        secs = [(1, "core", "x" * 40, False), (4, "policy", policy, True), (6, "profile", "y" * 200, False)]
        kept, rep = fit(secs, budget=20)
        assert rep == ["core: kept", "policy: trimmed", "profile: dropped"], f"got {rep}"
        assert dict(kept)["policy"] == "Hotel cap is 260 USD in Tokyo.", f"trim at a sentence end, got {dict(kept)['policy']!r}"
        kept, rep = fit(secs, budget=1000)
        assert rep == ["core: kept", "policy: kept", "profile: kept"]
    _test(1, "fit keeps, trims at sentence ends, or drops", t1)

    def t2():
        assert tokens("") == 0 and tokens("hi") == 1 and tokens("x" * 40) == 10
    _test(2, "tokens never returns 0 for real text", t2)

    def t3():
        s = lambda *names: [{"tool": n} for n in names]
        assert phase([]) == "plan" and phase(s("search_policy")) == "compute"
        assert phase(s("search_policy", "multiply")) == "verify", "multiply just ran -> verify"
        assert phase(s("search_policy", "multiply", "search_policy")) == "answer", "verified -> answer"
    _test(3, "phase adds a verify step after computing", t3)
    _summary()


def main():
    from module27_dynamic_context import CORE, PHASES, PROFILE
    from rag_tool import DOCUMENTS
    sections = [(1, "core", CORE, False), (2, "phase", PHASES["plan"], False),
                (4, "retrieved policy", " ".join(d.page_content for d in DOCUMENTS), True),
                (6, "user profile", PROFILE, False)]
    for budget in (400, 120, 60):
        kept, report = fit(sections, budget)
        print(f"budget {budget:>4}: {', '.join(report)}   ({sum(tokens(t) for _, t in kept)} tokens used)")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
