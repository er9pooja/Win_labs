"""Module 10A - YOUR TURN: add two more safety limits to the harness.

Module 10's harness has a step limit, timeouts, a retry budget and a kill switch. Two gaps remain:
an agent can call the SAME tool again and again inside its step budget, and a run has no overall
time limit. Add:

  TODO 1  ToolCallLimiter.allow(name): each tool may run at most per_tool times per run;
          tools listed in `unlimited` are never limited
  TODO 2  RunClock: a wall-clock budget for the whole run; expired() and remaining()
  TODO 3  limited_run_tool (used by LimitedHarness.run_tool): refuse (and audit "tool_refused") when the limiter says no.
          (Given: when the clock expires the run stops like a kill switch, audited as "time_limit".)

Run:    python module10A_harness_limits.py          (Module 10 harness + your limits, Azure)
Check:  python module10A_harness_limits.py --check  (offline)
"""
import sys
import time


class ToolCallLimiter:
    def __init__(self, per_tool=2, unlimited=()):
        self.per_tool, self.unlimited, self.counts = per_tool, set(unlimited), {}

    def allow(self, name: str) -> bool:
        # TODO 1: count the call; return False once a (limited) tool goes over per_tool
        raise NotImplementedError("TODO 1")   # <- replace this line with your code


class RunClock:
    def __init__(self, budget_s: float, now=time.monotonic):
        self.budget, self.now = budget_s, now
        self.start = now()

    def remaining(self) -> float:
        # TODO 2a: seconds left (never below 0)
        raise NotImplementedError("TODO 2a")   # <- replace this line with your code

    def expired(self) -> bool:
        # TODO 2b: True when no time is left
        raise NotImplementedError("TODO 2b")   # <- replace this line with your code


def limited_run_tool(harness, call, base_run_tool):
    """harness has .limiter and .audit(event, **data); base_run_tool(call) is Module 10's run_tool."""
    # TODO 3: if not harness.limiter.allow(call["name"]): harness.audit("tool_refused", tool=..., reason=...)
    #         and return "Error: tool '<name>' called too often in this run (limit N)."
    #         otherwise return base_run_tool(call)
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


def make_limited_harness():
    """Built only for a real run: Module 10's Harness needs the model and the RAG index."""
    from module10_harness import Harness

    class LimitedHarness(Harness):
        def __init__(self, *a, per_tool=2, run_budget_s=90, **kw):
            super().__init__(*a, **kw)
            self.limiter, self.clock = ToolCallLimiter(per_tool), RunClock(run_budget_s)

        def killed(self):                       # checked before every step and tool call
            if self.clock.expired():
                self.audit("time_limit", budget_s=self.clock.budget)
                return True
            return super().killed()

        def run_tool(self, call):
            return limited_run_tool(self, call, super().run_tool)

    return LimitedHarness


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
        lim = ToolCallLimiter(per_tool=2, unlimited={"multiply"})
        assert [lim.allow("ask_documents") for _ in range(3)] == [True, True, False], "3rd call refused"
        assert all(lim.allow("multiply") for _ in range(5)), "unlimited tools are never refused"
    _test(1, "ToolCallLimiter refuses a tool after per_tool calls", t1)

    def t2():
        t = [100.0]
        clock = RunClock(10, now=lambda: t[0])
        assert clock.remaining() == 10 and not clock.expired()
        t[0] = 107
        assert clock.remaining() == 3
        t[0] = 130
        assert clock.remaining() == 0 and clock.expired(), "after the budget: 0 left, expired"
    _test(2, "RunClock tracks the run's time budget", t2)

    def t3():
        class FakeHarness:
            limiter, events = ToolCallLimiter(per_tool=1), []

            def audit(self, event, **data):
                self.events.append(event)
        h = FakeHarness()
        call = {"name": "ask_documents", "args": {}}
        assert limited_run_tool(h, call, lambda c: "result") == "result", "1st call runs the tool"
        second = limited_run_tool(h, call, lambda c: "result")
        assert second.startswith("Error") and "too often" in second, f"2nd call must be refused, got {second!r}"
        assert h.events == ["tool_refused"], 'audit the refusal as "tool_refused"'
    _test(3, "limited_run_tool refuses over-used tools and audits it", t3)
    _summary()


def main():
    Harness = make_limited_harness()
    q = ("Look up the hotel cap for Tokyo, London and Singapore one city at a time, "
         "then the expense deadline, then multiply the Tokyo cap by 3.")
    result = Harness(max_steps=8, per_tool=2, run_budget_s=120).run(q)
    print(f"\nstatus: {result['status']}  steps: {result['steps']}\n{result['answer']}")
    print("Look for tool_refused / time_limit in audit.jsonl")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
