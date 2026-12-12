"""Module 28A - YOUR TURN: richer automatic answer checks, and a new benchmark session.

Module 28's check() understood two expectation types: "x" (must appear) and "!x" (must not be given as the
current value). Real answers vary ("1,040 USD", "USD 1040.00", "about 1040"), so add:

  TODO 1  "~<regex>"            the answer must match a regular expression (case-insensitive)
  TODO 2  "=<number>±<tol>"     some number in the answer must be within tol of the value, e.g. "=1040±1"
                                (commas removed first, decimals allowed)
  TODO 3  SESSION_4: a fourth session that tests memory of the Ginza preference AND a total for 5 nights,
          using your new expectation types

Run:    python module28A_benchmark_checks.py          (Module 28's benchmark with your checker + session)
Check:  python module28A_benchmark_checks.py --check  (offline)
"""
import re
import sys

from module28_memory_context_benchmark import check as base_check


def check_answer(answer: str, expectations: list[str]) -> tuple[bool, list[str]]:
    plain, fails = [], []
    text = re.sub(r"(?<=\d),(?=\d{3})", "", answer)
    for e in expectations:
        if e.startswith("~"):
            # TODO 1: fail if re.search(e[1:], answer, re.I) finds nothing
            raise NotImplementedError("TODO 1")   # <- replace this line with your code
            continue
        if e.startswith("="):
            # TODO 2: value, tol = the two numbers in "=1040±1"; numbers = all numbers in text;
            #         fail if none of them is within tol of value
            raise NotImplementedError("TODO 2")   # <- replace this line with your code
            continue
        plain.append(e)
    ok, base_fails = base_check(answer, plain)            # "x" and "!x" stay with Module 28's check
    fails += base_fails
    return not fails, fails


SESSION_4 = [
    # TODO 3: one or two (question, expectations) pairs, e.g.
    #   ("I'm extending my trip: how much can I claim for 5 nights?", ["=1300±1"]),
    #   ("And remind me which area I like?", ["~ginza", "!Shinjuku"])
]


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
        if check_answer("You prefer Ginza.", ["~nowhere"])[0]:
            raise NotImplementedError
        assert check_answer("You prefer Ginza.", ["~\\bginza\\b"])[0] is True
        assert check_answer("You prefer Shinjuku.", ["~ginza"]) == (False, ["~ginza"])
    _test(1, "~regex expectations", t1)

    def t2():
        if check_answer("Total 5 USD", ["=1040±1"])[0]:
            raise NotImplementedError
        assert check_answer("That is 1,040 USD in total.", ["=1040±1"])[0] is True, "commas removed"
        assert check_answer("About USD 1039.50", ["=1040±1"])[0] is True, "decimals, within 1"
        assert check_answer("That is 1,300 USD", ["=1040±1"])[0] is False
    _test(2, "=number±tolerance expectations", t2)

    def t3():
        if not SESSION_4:
            raise NotImplementedError
        exps = [e for _, es in SESSION_4 for e in es]
        assert any(e.startswith("~") for e in exps) and any(e.startswith("=") for e in exps), "use both new types"
        assert any("1300" in e for e in exps), "5 nights x 260 = 1300"
    _test(3, "SESSION_4 uses the new expectation types", t3)
    _summary()


def main():
    import module28_memory_context_benchmark as m28
    m28.check = check_answer                              # the benchmark now uses your checker
    m28.SCENARIO.append(SESSION_4)
    print("Running Module 28 with your checker and a 4th session ...\n")
    m28.main()


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
