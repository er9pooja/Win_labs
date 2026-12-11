"""Module 6A - YOUR TURN: make the RAG answer's citations trustworthy.

Module 6 asked the model to cite [1], [2] ... and kept the sources it cited. But models
sometimes cite a number that does not exist, or answer with no citation at all.
Add a guard that runs AFTER the model and BEFORE the user sees the answer:

  TODO 1  cited_numbers(answer): all citation numbers in the answer, e.g. "[1] ... [3][1]" -> [1, 3]
  TODO 2  invalid_citations(answer, n_sources): numbers that point to no source (0, or > n_sources)
  TODO 3  guard(answer, sources): - no citations at all            -> NOT_FOUND, []
                                  - any invalid citation           -> NOT_FOUND, []
                                  - otherwise the answer + the chunk ids it cited, in order

Run:    python module6A_citation_guard.py          (uses rag_tool.py and your Azure model)
Check:  python module6A_citation_guard.py --check  (offline)
"""
import re
import sys

NOT_FOUND = "I could not find this in the documents."


def cited_numbers(answer: str) -> list[int]:
    # TODO 1: find every [n] in the answer (re.findall(r"\[(\d+)\]", ...)), unique, sorted, as ints
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


def invalid_citations(answer: str, n_sources: int) -> list[int]:
    # TODO 2: the cited numbers that are < 1 or > n_sources
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def guard(answer: str, sources: list[str]) -> tuple[str, list[str]]:
    """sources = chunk ids in the order they were numbered in the context, e.g. ["travel_policy#1", ...]"""
    # TODO 3: apply the three rules in the docstring at the top of this file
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
        got = cited_numbers("Cap is 260 USD [1]. Report within 1 hour [3][1].")
        assert got == [1, 3], f"expected [1, 3], got {got}"
    _test(1, "cited_numbers finds unique citation numbers", t1)

    def t2():
        assert invalid_citations("A [1] B [4]", 3) == [4], "[4] with 3 sources is invalid"
        assert invalid_citations("A [0]", 3) == [0], "[0] is invalid"
        assert invalid_citations("A [2]", 3) == [], "[2] is fine"
    _test(2, "invalid_citations spots numbers with no source", t2)

    def t3():
        src = ["travel_policy#1", "security_policy#1"]
        assert guard("260 USD [1].", src) == ("260 USD [1].", ["travel_policy#1"])
        assert guard("260 USD, trust me.", src) == (NOT_FOUND, []), "no citation -> NOT_FOUND"
        assert guard("260 USD [5].", src) == (NOT_FOUND, []), "invalid citation -> NOT_FOUND"
        assert guard("A [2] B [1]", src)[1] == ["travel_policy#1", "security_policy#1"], "ids in number order"
    _test(3, "guard refuses uncited or wrongly cited answers", t3)
    _summary()


def main():
    from rag_tool import MAX_DISTANCE, get_chain, get_vector_db
    for q in ["What is the hotel limit in Tokyo?", "How fast must incidents be reported?",
              "What is the company's parental leave policy?"]:
        hits = [d for d, s in get_vector_db().similarity_search_with_score(q, k=3) if s <= MAX_DISTANCE]
        context = "\n\n".join(f"[{n}] ({d.metadata['chunk_id']}) {d.page_content}" for n, d in enumerate(hits, 1))
        raw = get_chain().invoke({"context": context, "question": q}) if hits else NOT_FOUND
        answer, cited = guard(raw, [d.metadata["chunk_id"] for d in hits])
        print(f"\nQ: {q}\n  model: {' '.join(raw.split())[:120]}\n  shown: {answer[:120]}\n  sources: {cited}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
