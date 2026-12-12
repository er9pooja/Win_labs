"""Module 17A - YOUR TURN: teach the calculator agent a new skill, and refuse stale messages.

Module 17's worker offers multiply, divide and ask_llm, and rejects bad signatures and replays.
Two improvements:

  TODO 1  power(a, b): a new skill with an input rule - b must be an integer 0..10, |a| <= 1000,
          otherwise raise ValueError (the lifecycle turns that into a FAILED task). Register it in SKILLS.
  TODO 2  is_fresh(env, max_age_s=30): a message older than 30 s (or more than 5 s in the future)
          is stale. Replay protection only remembers ids since the worker started; age limits close the gap.
  TODO 3  handle_task_fresh(env, send): stale -> one REJECTED status ("stale message"); otherwise run
          Module 17's handle_task unchanged

Run:    python module17A_new_skill.py          (drives the worker's lifecycle in-process and prints each task)
Check:  python module17A_new_skill.py --check  (offline)
"""
import asyncio
import sys
import uuid
from datetime import datetime, timedelta, timezone

import a2a_worker
from a2a_schema import AGENT_KEYS, Envelope, TaskRequest, TaskState, TaskUpdate


async def power(a: float, b: int):
    # TODO 1a: validate (b int 0..10, abs(a) <= 1000) -> ValueError; then return a ** b
    raise NotImplementedError("TODO 1a")   # <- replace this line with your code

# TODO 1b: register the skill:  a2a_worker.SKILLS["power"] = power


def is_fresh(env: Envelope, max_age_s: float = 30, now=None) -> bool:
    # TODO 2: age = now - env.sent_at (now defaults to datetime.now(timezone.utc));
    #         fresh if -5 <= age.total_seconds() <= max_age_s
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


async def handle_task_fresh(env: Envelope, send):
    # TODO 3: if not is_fresh(env): send ONE signed task.status REJECTED with error "stale message" and return.
    #         Otherwise: await a2a_worker.handle_task(env, send)
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


def propose(skill, sent_at=None, **inputs):
    env = Envelope(task_id=uuid.uuid4().hex, sender="planner", recipient="calculator", kind="task.propose",
                   state=TaskState.PROPOSED, payload=TaskRequest(skill=skill, input=inputs).model_dump())
    if sent_at:
        env.sent_at = sent_at
    return env.sign(AGENT_KEYS["planner"])


async def run_one(env):
    states = []

    async def send(reply):
        states.append((reply.state.value, reply.payload.get("result") if reply.payload.get("result") is not None
                       else reply.payload.get("error")))
    await handle_task_fresh(env, send)
    return states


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
        if "power" not in a2a_worker.SKILLS:
            raise NotImplementedError
        assert asyncio.run(power(2, 10)) == 1024
        for a, b in [(2, 11), (2, 2.5), (5000, 2)]:
            try:
                asyncio.run(power(a, b))
                raise AssertionError(f"power({a}, {b}) must raise ValueError")
            except ValueError:
                pass
    _test(1, "power skill registered, with input rules", t1)

    def t2():
        env = propose("multiply", a=1, b=2)
        assert is_fresh(env) is True
        assert is_fresh(env, now=env.sent_at + timedelta(seconds=31)) is False, "31 s old -> stale"
        assert is_fresh(env, now=env.sent_at - timedelta(seconds=60)) is False, "60 s in the future -> stale"
    _test(2, "is_fresh rejects old and future-dated messages", t2)

    def t3():
        old = propose("multiply", sent_at=datetime.now(timezone.utc) - timedelta(minutes=5), a=2, b=3)
        assert asyncio.run(run_one(old)) == [("rejected", "stale message")], "stale -> one REJECTED"
        states = [s for s, _ in asyncio.run(run_one(propose("multiply", a=2, b=3)))]
        assert states == ["accepted", "in_progress", "completed"], f"fresh task lifecycle, got {states}"
    _test(3, "handle_task_fresh rejects stale messages, runs fresh ones", t3)
    _summary()


def main():
    tests = [("power 2^8", propose("power", a=2, b=8)),
             ("power 2^50 (rule)", propose("power", a=2, b=50)),
             ("multiply, sent 5 min ago", propose("multiply", sent_at=datetime.now(timezone.utc) - timedelta(minutes=5), a=2, b=3)),
             ("multiply, fresh", propose("multiply", a=260, b=3))]
    for title, env in tests:
        print(f"{title:<28} " + " -> ".join(f"{s}" + (f" ({x})" if x is not None else "") for s, x in asyncio.run(run_one(env))))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
