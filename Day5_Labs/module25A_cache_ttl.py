"""Module 25A - YOUR TURN: session memory whose cached results go stale, plus memory statistics.

Module 25 cached every result of a stable tool for the whole session. But "stable" is relative: a policy
lookup cached at turn 1 may be outdated by turn 20. Extend SessionMemory:

  TODO 1  put(key, result, turn) / get(key, turn): a cached result is reused only for ttl_turns turns
          after it was stored; older -> None (the tool runs again and the entry is refreshed)
  TODO 2  stats(): {"steps": n, "reused": n, "hit_rate": reused / steps (0 if no steps, 2 decimals)}
  TODO 3  block(): Module 25's memory block plus one last line "Cache hit rate: NN%"

Run:    python module25A_cache_ttl.py          (Module 25's session with ttl_turns=2: watch turn 5 re-run the lookup)
Check:  python module25A_cache_ttl.py --check  (offline)
"""
import json
import sys

from module25_session_memory import SESSION, TOOLS, CACHEABLE, Harness, SessionMemory


class SessionMemoryTTL(SessionMemory):
    def __init__(self, ttl_turns=2):
        super().__init__()
        self.ttl = ttl_turns
        self.stored_at = {}                       # cache key -> turn it was stored

    def put(self, key, result, turn):
        # TODO 1a: store result in self.cache and the turn in self.stored_at
        raise NotImplementedError("TODO 1a")   # <- replace this line with your code

    def get(self, key, turn):
        # TODO 1b: return the cached result if key is cached and turn - stored_at <= ttl, else None
        raise NotImplementedError("TODO 1b")   # <- replace this line with your code

    def stats(self):
        # TODO 2
        raise NotImplementedError("TODO 2")   # <- replace this line with your code

    def block(self):
        # TODO 3: super().block() + "\nCache hit rate: NN%"   (NN = hit_rate * 100, no decimals)
        raise NotImplementedError("TODO 3")   # <- replace this line with your code


class HarnessTTL(Harness):
    """Module 25's harness, using get/put so cached results expire."""

    def __init__(self, ttl_turns=2):
        super().__init__(use_memory=True)
        self.memory = SessionMemoryTTL(ttl_turns)

    def run_tool(self, turn, call):
        name, args, m = call["name"], call["args"], self.memory
        if name == "remember":
            m.notes[args["key"]] = args["value"]
        if name in CACHEABLE and (hit := m.get(m.key(name, args), turn)) is not None:
            m.record(turn, name, args, hit, from_cache=True)
            print(f"   {name}({json.dumps(args)[:60]}) -> reused from session memory")
            return hit
        result = str(TOOLS[name].invoke(args)) if name in TOOLS else "unknown tool"
        self.executions += name != "remember"
        if name in CACHEABLE:
            m.put(m.key(name, args), result, turn)
        m.record(turn, name, args, result)
        print(f"   {name}({json.dumps(args)[:60]}) -> {' '.join(result.split())[:70]}")
        return result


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
        m = SessionMemoryTTL(ttl_turns=2)
        m.put("ask:tokyo", "260 USD", turn=1)
        assert m.get("ask:tokyo", turn=3) == "260 USD", "2 turns later: still fresh"
        assert m.get("ask:tokyo", turn=4) is None, "3 turns later: stale"
        assert m.get("ask:london", turn=1) is None, "never cached"
        m.put("ask:tokyo", "260 USD", turn=4)
        assert m.get("ask:tokyo", turn=5) == "260 USD", "refreshed entry is fresh again"
    _test(1, "cached results expire after ttl_turns", t1)

    def t2():
        m = SessionMemoryTTL()
        assert m.stats() == {"steps": 0, "reused": 0, "hit_rate": 0}
        m.record(1, "multiply", {"a": 1, "b": 2}, "2")
        m.record(2, "multiply", {"a": 1, "b": 2}, "2", from_cache=True)
        m.record(3, "current_time", {}, "10:00")
        assert m.stats() == {"steps": 3, "reused": 1, "hit_rate": 0.33}, f"got {m.stats()}"
    _test(2, "stats counts reuse", t2)

    def t3():
        m = SessionMemoryTTL()
        m.record(1, "multiply", {"a": 1, "b": 2}, "2")
        m.record(2, "multiply", {"a": 1, "b": 2}, "2", from_cache=True)
        b = m.block()
        assert b.startswith("Session memory") and b.endswith("Cache hit rate: 50%"), f"got last line {b.splitlines()[-1]!r}"
    _test(3, "block() shows the hit rate", t3)
    _summary()


def main():
    h = HarnessTTL(ttl_turns=2)
    for turn, question in enumerate(SESSION, start=1):
        print(f"\n[turn {turn}] {question}\n   answer: {h.ask(turn, question)}")
    print(f"\nTool executions: {h.executions}   memory stats: {h.memory.stats()}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
