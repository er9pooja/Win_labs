"""Module 7A - YOUR TURN: a new query type, a new metric, and a tunable hybrid search.

Module 7 compared vector, hybrid (RRF) and routed search with Hit@1, Hit@3 and MRR.
Extend the evaluation:

  TODO 1  NEW_GOLDEN: add 3 questions of a new type "acronym" (MFA, SOC, VP ...) with the chunk
          id each one should retrieve (ids are listed in CHUNK_IDS)
  TODO 2  recall_at_k(results, expected_ids): share of the expected ids found in the results
          (a question may have MORE than one correct chunk)
  TODO 3  weighted_rrf(ranked_lists, weights, rrf_k=60): RRF where each list counts with its own
          weight, e.g. BM25 x 2 and vector x 1 for identifier-heavy questions

Run:    python module7A_new_metric.py          (runs Module 7 first, then scores your additions)
Check:  python module7A_new_metric.py --check  (offline)
"""
import sys

CHUNK_IDS = ["security#1", "security#2", "travel#1", "travel#2", "travel#3", "faq#1", "faq#2",
             "runbook#ERR-5010", "runbook#ERR-5011", "runbook#ERR-5012", "runbook#ERR-5013", "runbook#ERR-5020",
             "runbook#ERR-5021", "runbook#ERR-5022", "runbook#ERR-5030", "runbook#ERR-5031", "runbook#ERR-5032"]

NEW_GOLDEN = [
    # TODO 1: add 3 items like {"q": "Is MFA required?", "expected": "security#2", "type": "acronym"}
]


def recall_at_k(results: list[str], expected_ids: list[str]) -> float:
    # TODO 2: fraction of expected_ids that appear in results (0.0 - 1.0); empty expected -> 0.0
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def weighted_rrf(ranked_lists: list[list[str]], weights: list[float], k: int = 3, rrf_k: int = 60) -> list[str]:
    # TODO 3: score[id] += weight / (rrf_k + rank) for every list (rank starts at 1);
    #         return the top k ids, highest score first. Ties: the id seen first wins.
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
        if not NEW_GOLDEN:
            raise NotImplementedError
        assert len(NEW_GOLDEN) >= 3, "add at least 3 questions"
        assert all(g["type"] == "acronym" for g in NEW_GOLDEN), 'type must be "acronym"'
        bad = [g["expected"] for g in NEW_GOLDEN if g["expected"] not in CHUNK_IDS]
        assert not bad, f"unknown chunk ids {bad}"
    _test(1, "3 acronym questions with valid expected ids", t1)

    def t2():
        assert recall_at_k(["a", "b", "c"], ["a", "x"]) == 0.5, "1 of 2 expected found -> 0.5"
        assert recall_at_k(["a"], ["a"]) == 1.0
        assert recall_at_k(["a"], []) == 0.0
    _test(2, "recall_at_k for several correct chunks", t2)

    def t3():
        assert weighted_rrf([["x", "y"], ["y", "z"]], [1, 1], k=1) == ["y"], "equal weights: y is in both lists"
        assert weighted_rrf([["x"], ["z"]], [1, 1], k=1) == ["x"], "tie: the id seen first wins"
        assert weighted_rrf([["x"], ["z"]], [1, 5], k=1) == ["z"], "vector weight 5: its top hit z wins"
        assert len(weighted_rrf([["x", "y"], ["y", "z"]], [1, 1], k=3)) == 3
    _test(3, "weighted_rrf lets one retriever count more", t3)
    _summary()


def main():
    print("Running Module 7 first (builds the indexes and prints its table) ...\n")
    import module7_hybrid_eval as m7
    print("\n================ your additions ================")
    for name, search in [("A vector", m7.vector_search), ("B hybrid", m7.hybrid_search), ("C routed", m7.routed_search)]:
        h1, h3, mrr = m7.evaluate(search, NEW_GOLDEN)
        print(f"{name:<10} acronym questions  Hit@1 {h1:.2f}  Hit@3 {h3:.2f}  MRR {mrr:.2f}")
    for w in ([1, 1], [2, 1], [1, 2]):
        search = lambda q, k=3: weighted_rrf([m7.bm25_search(q, 6), m7.vector_search(q, 6)], w, k)
        h1, h3, mrr = m7.evaluate(search, m7.golden + NEW_GOLDEN)
        print(f"weighted RRF bm25 x{w[0]} / vector x{w[1]}:  Hit@1 {h1:.2f}  Hit@3 {h3:.2f}  MRR {mrr:.2f}")
    print("\nRecall@3 for a two-answer question:",
          recall_at_k(m7.hybrid_search("hotel cap and expense deadline", 3), ["travel#1", "travel#2"]))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
