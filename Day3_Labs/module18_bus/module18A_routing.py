"""Module 18A - YOUR TURN: a new agent on the bus, and smarter routing.

Module 18's planner sends a task to "the first live agent that declares the skill". Two changes:

  TODO 1  a fourth agent "currency-agent" with capability convert(amount, rate) -> amount * rate,
          rate must be > 0. register_currency_agent(AGENTS) adds it to an agents table like bus_agent.AGENTS
          (to run it for real, add the same entry and a KEYS entry in bus_agent.py / bus_common.py)
  TODO 2  pick_agent(providers, load): of the agents that declare the skill, choose the one with the
          LOWEST current load (pending tasks); ties -> alphabetical. No providers -> None
  TODO 3  route_order(tasks, providers_by_skill): plan which agent gets each task, adding 1 to that
          agent's load after each pick, so work spreads instead of piling on one agent

Run:    python module18A_routing.py          (uses the live Redis registry if agents are up, else example data)
Check:  python module18A_routing.py --check  (offline, no Redis)
"""
import sys

def convert(amount, rate):
    # TODO 1a: rate <= 0 -> ValueError("rate must be positive"); else return round(amount * rate, 2)
    raise NotImplementedError("TODO 1a")   # <- replace this line with your code


def register_currency_agent(agents: dict):
    # TODO 1b: agents["currency-agent"] = {"convert": convert}
    raise NotImplementedError("TODO 1b")   # <- replace this line with your code


def pick_agent(providers: list[str], load: dict) -> str | None:
    # TODO 2: min by (load.get(name, 0), name)
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def route_order(tasks: list[str], providers_by_skill: dict) -> list[tuple[str, str | None]]:
    """tasks: skill names in order. Returns [(skill, chosen agent or None)]."""
    # TODO 3: start with an empty load dict; for each task pick_agent(...), then load[agent] += 1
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
        agents = {}
        register_currency_agent(agents)
        assert agents["currency-agent"]["convert"](100, 84) == 8400
        try:
            convert(1, 0)
            raise AssertionError("rate 0 must raise ValueError")
        except ValueError:
            pass
    _test(1, "currency-agent with a validated convert skill", t1)

    def t2():
        assert pick_agent(["math-b", "math-a"], {"math-a": 3, "math-b": 1}) == "math-b", "lowest load wins"
        assert pick_agent(["math-b", "math-a"], {}) == "math-a", "tie -> alphabetical"
        assert pick_agent([], {}) is None
    _test(2, "pick_agent chooses the least-loaded agent", t2)

    def t3():
        plan = route_order(["multiply"] * 4 + ["translate"], {"multiply": ["math-a", "math-b"]})
        assert [a for _, a in plan] == ["math-a", "math-b", "math-a", "math-b", None], f"got {plan}"
    _test(3, "route_order spreads tasks across agents", t3)
    _summary()


def main():
    """Plans routing with the LIVE registry if Redis and agents are running (python bus_planner.py starts
    them), otherwise with example data."""
    tasks = ["multiply", "multiply", "word_count", "multiply", "convert", "hotel_limit"]
    try:
        from bus_common import discover
        providers = {s: sorted(discover(s)) for s in set(tasks)}
        if not any(providers.values()):
            raise RuntimeError("no agents on the bus")
        print("Live registry:", providers)
    except Exception as e:
        print(f"No live registry ({type(e).__name__}: {e}): using example providers")
        providers = {"multiply": ["math-agent", "math-agent-2"], "word_count": ["text-agent"],
                     "hotel_limit": ["policy-agent"]}
    agents = {}
    register_currency_agent(agents)
    providers["convert"] = providers.get("convert") or list(agents)
    for skill, agent in route_order(tasks, providers):
        print(f"  {skill:<12} -> {agent or 'REJECTED: no live agent declares it'}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
