"""Module 20: requester + specialist hand a task back and forth over the bus,
with one trace across both agents.

Start Redis:  Start-Service Memurai   (Memurai = Redis for Windows)
Run:          python wf_requester.py          (starts the specialist process itself)
"""
import subprocess
import sys
import time
import uuid

from wf_common import (KEYS, R, Envelope, TaskState, inbox, new_trace_id, print_trace, send,
                       set_state, span)
from a2a_schema import ALLOWED, TERMINAL

ME, PEER = "requester", "specialist"
UNRESPONSIVE_AFTER = 4                     # seconds without any update -> give up on the peer


def answer(question):
    """The requester's side of the conversation (here: simple rules; could be an LLM or a human)."""
    if "city" in question.lower():
        return {"city": "Tokyo"}
    if "approve" in question.lower():
        return {"approved": True}
    return {}


def run_workflow(title, inputs):
    print(f"\n=== {title} ===")
    trace_id, task_id = new_trace_id(), uuid.uuid4().hex
    last_id = R.xinfo_stream(inbox(ME))["last-generated-id"] if R.exists(inbox(ME)) else "0"
    state = TaskState.PROPOSED
    with span(ME, "workflow: hotel claim", trace_id, inputs=inputs) as (root, root_mark):
        with span(ME, "send task.propose", trace_id, root) as (sid, _):
            send(Envelope(task_id=task_id, sender=ME, recipient=PEER, kind="task.propose",
                          state=TaskState.PROPOSED, payload={"skill": "hotel_claim", "input": inputs}), trace_id, sid)
            set_state(task_id, ME, "proposed")
        last_heard = time.time()
        while state not in TERMINAL:
            if time.time() - last_heard > UNRESPONSIVE_AFTER:            # non-responsive peer
                with span(ME, "peer timeout", trace_id, root) as (_, mark):
                    mark("ERROR", f"no update from {PEER} for {UNRESPONSIVE_AFTER}s")
                set_state(task_id, ME, "failed", f"{PEER} unresponsive")
                print(f"  !! {PEER} stopped responding: task marked failed")
                state = TaskState.FAILED
                break
            for _, msgs in R.xread({inbox(ME): last_id}, block=500) or []:
                for last_id, fields in msgs:
                    env = Envelope.model_validate_json(fields["msg"])
                    if env.task_id != task_id or not env.verify(KEYS[env.sender]):
                        continue
                    last_heard = time.time()
                    with span(ME, f"receive {env.state.value}", trace_id, env.trace["parent_span_id"]) as (sid, mark):
                        if env.state not in ALLOWED.get(state, set()):      # lifecycle check
                            mark("WARNING", f"illegal move {state.value} -> {env.state.value}, ignored")
                            continue
                        state = env.state
                        detail = env.payload.get("question") or env.payload.get("result") or env.payload.get("error") or ""
                        print(f"  {PEER} -> {ME}: {state.value:<15} {detail}")
                        if state == TaskState.INPUT_REQUIRED:               # hand the task back
                            reply = answer(env.payload["question"])
                            print(f"  {ME} -> {PEER}: task.input       {reply}")
                            send(Envelope(task_id=task_id, sender=ME, recipient=PEER, kind="task.input",
                                          state=TaskState.IN_PROGRESS, payload=reply), trace_id, sid)
        root_mark("ERROR" if state == TaskState.FAILED else "DEFAULT", f"final state: {state.value}")
    print(f"\n  Shared task record a2a:task:{task_id[:8]}: {R.hgetall(f'a2a:task:{task_id}')}")
    print("  History: " + " | ".join(R.lrange(f"a2a:task:{task_id}:history", 0, -1)))
    time.sleep(0.5)                       # spans are written when they END: let the other agent finish
    print(f"\n  Cross-agent trace {trace_id[:12]}...:")
    print_trace(trace_id)


def main():
    for key in R.scan_iter("a2a:*"):
        R.delete(key)
    specialist = subprocess.Popen([sys.executable, "wf_specialist.py"])
    try:
        time.sleep(1.0)                                               # let it start listening
        run_workflow("1) Task handed back and forth until it completes", {"nights": 3})
        run_workflow("2) The specialist stops responding", {"nights": 2, "city": "London", "simulate_hang": True})
    finally:
        specialist.terminate()


if __name__ == "__main__":
    main()
