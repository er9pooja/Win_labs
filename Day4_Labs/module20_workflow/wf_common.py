"""Module 20: bus, shared task state and cross-agent tracing used by both agents.

Tracing: every message carries {"trace_id", "parent_span_id"}. Each agent opens its spans
under that parent, so both processes add to ONE trace. Spans go to the Redis stream
a2a:spans (and to Langfuse too, if LANGFUSE_* keys are set).
"""
import json
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

import redis

from a2a_schema import Envelope, TaskState  # noqa: F401

R = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=6379, decode_responses=True)
KEYS = {"requester": b"requester-demo-secret", "specialist": b"specialist-demo-secret"}

lf = None
if os.getenv("LANGFUSE_PUBLIC_KEY"):
    from dotenv import load_dotenv
    load_dotenv()
    from langfuse import get_client
    lf = get_client()


def inbox(agent):
    return f"a2a:inbox:{agent}"


def send(env: Envelope, trace_id, parent_span_id):
    env.trace = {"trace_id": trace_id, "parent_span_id": parent_span_id}   # propagate the trace
    R.xadd(inbox(env.recipient), {"msg": env.sign(KEYS[env.sender]).model_dump_json()})


def new_trace_id():
    return lf.create_trace_id() if lf else uuid.uuid4().hex                # 32 hex characters


@contextmanager
def span(agent, name, trace_id, parent_id=None, **attrs):
    """One step of work by one agent, recorded under the shared trace."""
    cm = (lf.start_as_current_observation(name=f"{agent}:{name}", input=attrs or None,
                                          trace_context={"trace_id": trace_id, "parent_span_id": parent_id}
                                          if parent_id else {"trace_id": trace_id})
          if lf else None)
    obs = cm.__enter__() if cm else None
    rec = {"trace_id": trace_id, "span_id": obs.id if obs else uuid.uuid4().hex[:16], "parent_id": parent_id,
           "agent": agent, "name": name, "attrs": attrs, "level": "DEFAULT", "note": "", "start": time.time()}

    def mark(level="DEFAULT", note="", **more):
        rec["level"], rec["note"] = level, note
        rec["attrs"].update(more)
        if obs:
            obs.update(level=level, status_message=note or None, output=more or None)
    try:
        yield rec["span_id"], mark
    except Exception as e:
        mark("ERROR", repr(e)[:120])
        raise
    finally:
        rec["end"] = time.time()
        R.xadd("a2a:spans", {"span": json.dumps(rec, default=str)})
        if cm:
            cm.__exit__(None, None, None)


# ---------- shared task state (one record both agents can read) ----------
def set_state(task_id, agent, state, note=""):
    key = f"a2a:task:{task_id}"
    R.hset(key, mapping={"state": state, "updated_by": agent,
                         "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    R.rpush(f"{key}:history", f"{agent}: {state}" + (f" ({note})" if note else ""))


def print_trace(trace_id):
    """All spans of one trace, from BOTH agents, in time order, indented by parent."""
    spans = [json.loads(f["span"]) for _, f in R.xrange("a2a:spans")]
    spans = sorted((s for s in spans if s["trace_id"] == trace_id), key=lambda s: s["start"])
    by_id = {s["span_id"]: s for s in spans}
    t0 = spans[0]["start"] if spans else 0
    for s in spans:
        depth, p = 0, s["parent_id"]
        while p in by_id:
            depth, p = depth + 1, by_id[p]["parent_id"]
        flag = {"ERROR": "  <-- ERROR", "WARNING": "  <-- WARNING"}.get(s["level"], "")
        print(f"  {s['start'] - t0:5.2f}s  {'  ' * min(depth, 8)}[{s['agent']:<10}] {s['name']:<24}"
              f"{s['end'] - s['start']:5.2f}s{flag}" + (f"  {s['note']}" if s["note"] else ""))
