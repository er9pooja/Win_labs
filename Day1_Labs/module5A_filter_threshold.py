"""Module 5A - YOUR TURN: add a document, search inside ONE source, and drop weak matches.

Module 5 indexed three documents in FAISS and returned the top 2 chunks for a question.
Real users need more control:

  TODO 1  add a 4th document: the leave policy (source "leave_policy") - text given below
  TODO 2  search_in_source(db, query, source, k): only chunks whose metadata source matches
          (FAISS similarity_search_with_score supports filter={"source": ...})
  TODO 3  keep_close(results, max_distance): keep (doc, distance) pairs with distance <= max_distance,
          so an unrelated question returns NOTHING instead of the "least bad" chunk

Run:    python module5A_filter_threshold.py          (real bge-small embeddings, downloads once)
Check:  python module5A_filter_threshold.py --check  (offline, fake embeddings)
"""
import sys
import warnings

warnings.filterwarnings("ignore", message=".*langchain-community.*")
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

LEAVE_TEXT = ("Employees get 24 days of paid leave per year. Up to 8 unused days can be carried "
              "into the next year. Parental leave is 26 weeks for the primary caregiver.")

docs = [
    Document(page_content="Report any security incident to the SOC within 1 hour using the #sec-incident "
                          "channel or extension 4400. Passwords must be at least 14 characters and MFA is mandatory.",
             metadata={"source": "security_policy"}),
    Document(page_content="Hotel stays are capped at 180 USD per night, or 260 USD in high-cost cities such as "
                          "London, Singapore and Tokyo. Submit expense claims within 30 days of the trip.",
             metadata={"source": "travel_policy"}),
    Document(page_content="If logs show ERR-5003 (database connection pool exhausted), restart the tracking-api "
                          "pods one at a time. For ERR-4012, enable the cached-tracking fallback flag.",
             metadata={"source": "incident_runbook"}),
    # TODO 1: add the leave policy here: Document(page_content=LEAVE_TEXT, metadata={"source": "leave_policy"})
]


def build_index(embeddings):
    chunks = RecursiveCharacterTextSplitter(chunk_size=120, chunk_overlap=20).split_documents(docs)
    return FAISS.from_documents(chunks, embeddings)


def search_in_source(db, query, source, k=2):
    # TODO 2: return db.similarity_search_with_score(...) limited to chunks from `source`
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def keep_close(results, max_distance=1.0):
    # TODO 3: return only the (doc, distance) pairs whose distance is <= max_distance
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
    from langchain_core.embeddings import DeterministicFakeEmbedding
    print("Self-check (offline, fake embeddings)\n")

    def t1():
        sources = {d.metadata["source"] for d in docs}
        if "leave_policy" not in sources:
            raise NotImplementedError
        assert any("24 days" in d.page_content for d in docs), "use LEAVE_TEXT as the content"
    _test(1, "leave_policy document added", t1)

    db = build_index(DeterministicFakeEmbedding(size=64))

    def t2():
        hits = search_in_source(db, "hotel limit", "travel_policy", k=3)
        assert hits, "expected travel_policy chunks"
        assert all(d.metadata["source"] == "travel_policy" for d, _ in hits), "only travel_policy chunks allowed"
    _test(2, "search_in_source returns chunks of one source only", t2)

    def t3():
        a, b = Document(page_content="a"), Document(page_content="b")
        assert keep_close([(a, 0.4), (b, 1.3)], max_distance=1.0) == [(a, 0.4)], "drop distance 1.3"
        assert keep_close([(b, 1.3)], max_distance=1.0) == [], "nothing close -> empty list"
    _test(3, "keep_close drops weak matches", t3)
    _summary()


def main():
    from langchain_huggingface import HuggingFaceEmbeddings
    emb = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5", model_kwargs={"device": "cpu"},
                                encode_kwargs={"normalize_embeddings": True})
    db = build_index(emb)
    print("Vectors:", db.index.ntotal)
    for q, source in [("How many leave days can I carry over?", "leave_policy"),
                      ("How many leave days can I carry over?", "travel_policy"),
                      ("What is the hotel limit in Tokyo?", "travel_policy")]:
        print(f"\nQ: {q}   [source={source}]")
        hits = search_in_source(db, q, source)
        for doc, d in hits:
            print(f"  {d:.3f}  {doc.page_content[:80]}")
        print(f"  kept (distance <= 0.9): {len(keep_close(hits, 0.9))} of {len(hits)}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
