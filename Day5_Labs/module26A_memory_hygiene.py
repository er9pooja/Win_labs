"""Module 26A - YOUR TURN: stricter memory hygiene before anything is saved for future sessions.

Module 26 refused memories that looked like secrets (one regex) and skipped exact duplicates. Long-term
memory is read back into prompts for months, so add three more gates in front of LongTermMemory.add():

  TODO 1  is_sensitive(text): also catch card numbers written with spaces or dashes (4111 1111 1111 1111),
          email addresses, Indian mobile numbers (+91 98765 43210 / 9876543210), and the words
          password / api key / secret / token / OTP
  TODO 2  near_duplicate(text, existing, threshold=0.85): True if any existing memory is at least 85 %
          similar (difflib.SequenceMatcher ratio on lower-case text) - "prefers Shinjuku hotels" vs
          "Prefers hotels in Shinjuku." should not be stored twice
  TODO 3  gate(text, existing): "refused: sensitive" | "skipped: near duplicate" | "too short" (< 15 chars) | "store"

Run:    python module26A_memory_hygiene.py          (runs the gate over a sample of candidate memories)
Check:  python module26A_memory_hygiene.py --check  (offline)
Then:   call gate() at the top of LongTermMemory.add() in module26_long_term_memory.py
"""
import difflib
import re
import sys

PATTERNS = [
    re.compile(r"\b(?:\d[ -]?){15}\d\b"),                              # card number, with or without separators
    # TODO 1: add patterns for e-mail, Indian mobile numbers and the secret words
]


def is_sensitive(text: str) -> bool:
    return any(p.search(text) for p in PATTERNS)


def near_duplicate(text: str, existing: list[str], threshold: float = 0.85) -> bool:
    # TODO 2
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def gate(text: str, existing: list[str]) -> str:
    # TODO 3: order: sensitive -> too short -> near duplicate -> store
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
        assert is_sensitive("card 4111 1111 1111 1111"), "card with spaces (given pattern)"
        if not is_sensitive("mail me at asha.rao@northwind.example"):
            raise NotImplementedError
        assert is_sensitive("call +91 98765 43210") and is_sensitive("my number is 9876543210"), "mobile numbers"
        assert is_sensitive("the OTP is 4471") and is_sensitive("API key abc"), "secret words"
        assert not is_sensitive("User prefers hotels near Shinjuku station"), "a normal preference is fine"
    _test(1, "is_sensitive catches e-mail, phone and secret words", t1)

    def t2():
        old = ["User prefers hotels near Shinjuku station."]
        assert near_duplicate("user prefers hotels near shinjuku station", old), "same fact, different case"
        assert not near_duplicate("User's trip to Tokyo is in March", old)
    _test(2, "near_duplicate spots almost identical memories", t2)

    def t3():
        old = ["User prefers hotels near Shinjuku station."]
        assert gate("My password is hunter2", old) == "refused: sensitive"
        assert gate("ok thanks", old) == "too short"
        assert gate("User prefers hotels near Shinjuku station", old) == "skipped: near duplicate"
        assert gate("User now prefers Ginza over Shinjuku", old) == "store"
    _test(3, "gate decides store / skip / refuse", t3)
    _summary()


def main():
    existing = []
    for text in ["I'm planning a business trip to Tokyo in March.", "I prefer hotels near Shinjuku station.",
                 "i prefer hotels near shinjuku station", "My corporate card is 4111-1111-1111-1111",
                 "Reach me on +91 98765 43210", "thanks!", "Actually I now prefer staying in Ginza."]:
        verdict = gate(text, existing)
        if verdict == "store":
            existing.append(text)
        print(f"{verdict:<24} {text}")
    print(f"\nStored: {existing}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
