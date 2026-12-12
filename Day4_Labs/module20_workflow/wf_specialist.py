"""Module 20: the specialist agent. It works on hotel-claim tasks and asks the requester
for missing information (city) and for approval of large claims: a back-and-forth.
"""
import time

from wf_common import KEYS, R, Envelope, TaskState, inbox, send, set_state, span

ME = "specialist"
RATES = {"tokyo": 260, "london": 260, "singapore": 260}
AUTO_APPROVE_LIMIT = 500
tasks = {}                                         # task_id -> what we know so far


def reply(env, state, trace_id, parent, **payload):
    out = Envelope(task_id=env.task_id, sender=ME, recipient=env.sender, kind="task.status",
                   state=state, payload=payload)
    send(out, trace_id, parent)
    set_state(env.task_id, ME, state.value, payload.get("question") or payload.get("error") or "")


def work(env, trace_id, parent):
    t = tasks[env.task_id]
    with span(ME, "evaluate claim", trace_id, parent, known=dict(t)) as (sid, mark):
        if t.get("simulate_hang"):
            mark("WARNING", "going silent (simulated unresponsive peer)")
            return                                                     # never answers
        if "city" not in t:
            mark(note="city missing -> ask requester")
            return reply(env, TaskState.INPUT_REQUIRED, trace_id, sid, question="Which city are you staying in?")
        amount = RATES.get(t["city"].lower(), 180) * t["nights"]
        if amount > AUTO_APPROVE_LIMIT and "approved" not in t:
            mark(note=f"{amount} USD > {AUTO_APPROVE_LIMIT} -> needs approval")
            return reply(env, TaskState.INPUT_REQUIRED, trace_id, sid,
                         question=f"Claim is {amount} USD, above the {AUTO_APPROVE_LIMIT} USD auto-approval limit. Approve?")
        if t.get("approved") is False:
            return reply(env, TaskState.FAILED, trace_id, sid, error="claim not approved")
        time.sleep(0.2)                                                # pretend to file it
        mark(amount=amount)
        reply(env, TaskState.COMPLETED, trace_id, sid, result=f"Claim filed: {amount} USD for {t['nights']} nights in {t['city']}")


def main():
    last = "$"
    print(f"[{ME}] listening", flush=True)
    while True:
        for _, msgs in R.xread({inbox(ME): last}, block=1000) or []:
            for last, fields in msgs:
                env = Envelope.model_validate_json(fields["msg"])
                if not env.verify(KEYS.get(env.sender, b"")):
                    continue                                           # unauthenticated: ignore
                trace_id, parent = env.trace["trace_id"], env.trace["parent_span_id"]
                with span(ME, f"receive {env.kind}", trace_id, parent) as (sid, mark):
                    if env.kind == "task.propose":
                        tasks[env.task_id] = dict(env.payload["input"])
                        reply(env, TaskState.ACCEPTED, trace_id, sid)
                    else:                                              # task.input: the requester's answer
                        tasks[env.task_id].update(env.payload)
                    reply(env, TaskState.IN_PROGRESS, trace_id, sid)
                    work(env, trace_id, sid)


if __name__ == "__main__":
    main()
