"""A2A milestone: the shared bus layer.

  a2a:registry / a2a:alive:<agent>   discovery: who is on the bus and what they declare
  a2a:tasks:<capability>             one stream per capability (consumer group "workers")
  a2a:results:<agent>                replies to one requester
  a2a:task:<id> (+ :history)         shared task record: lifecycle tracking
  a2a:audit                          every accept / reject / policy decision
"""
import json
import os
from datetime import datetime, timezone

import redis

from a2a_schema import ALLOWED, TERMINAL, Envelope, TaskRequest, TaskState, TaskUpdate  # noqa: F401

R = redis.Redis(host=os.getenv("REDIS_HOST", "localhost"), port=6379, decode_responses=True)
GROUP = "workers"

# Identities: every agent signs with its own key (production: secrets manager / public-key signatures)
KEYS = {"planner": b"planner-key", "intern-agent": b"intern-key",
        "math-agent": b"math-key", "ops-agent": b"ops-key"}

# Message-level authorization: which sender may request which skill
SKILL_ACL = {"planner": {"multiply", "summarize", "notify_team"},
             "intern-agent": {"multiply"}}


def audit(agent, event, **data):
    R.xadd("a2a:audit", {"entry": json.dumps({"agent": agent, "event": event, **data}, default=str)})


# ---------- discovery ----------
def register(name, capabilities):
    R.hset("a2a:registry", name, json.dumps(capabilities))
    R.set(f"a2a:alive:{name}", 1, ex=5)


def discover(capability=None):
    out = {}
    for name, caps in R.hgetall("a2a:registry").items():
        caps = json.loads(caps)
        if R.exists(f"a2a:alive:{name}") and (capability is None or capability in caps):
            out[name] = caps
    return out


# ---------- messaging ----------
def publish(stream, env: Envelope, key: bytes | None):
    if key is not None:
        env.sign(key)
    R.xadd(stream, {"msg": env.model_dump_json()})


def task_stream(capability):
    return f"a2a:tasks:{capability}"


def result_stream(agent):
    return f"a2a:results:{agent}"


# ---------- lifecycle tracking (shared task record) ----------
def track(task_id, new_state: TaskState, by: str, note=""):
    """Move a task to a new state only if the lifecycle allows it. Returns True if accepted."""
    key = f"a2a:task:{task_id}"
    current = R.hget(key, "state")
    if current is not None and new_state not in ALLOWED.get(TaskState(current), set()):
        audit(by, "illegal_transition", task_id=task_id, current=current, attempted=new_state.value)
        return False
    R.hset(key, mapping={"state": new_state.value, "updated_by": by,
                         "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    R.rpush(f"{key}:history", new_state.value + (f" ({note})" if note else ""))
    return True


def history(task_id):
    return R.lrange(f"a2a:task:{task_id}:history", 0, -1)
