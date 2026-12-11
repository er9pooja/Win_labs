"""Module 4A - YOUR TURN: give the order agent two new tools with business rules inside them.

Module 4's agent could look up an order and calculate. Support now also wants it to
cancel orders and apply discounts - but safely. The rules live IN THE TOOL, so the agent
cannot talk its way around them:

  TODO 1  cancel_order(order_id): only "processing" orders can be cancelled; shipped -> refuse;
          unknown -> not_found. A cancelled order's status becomes "cancelled".
  TODO 2  apply_discount(order_id, percent): 1-20 % only; returns the new total in INR
          (items x unit_price x (1 - percent/100)), rounded to 2 decimals.
  TODO 3  add "cancelled" to the OrderAnswer status choices, and both tools to the agent.

Run:    python module4A_more_agent_tools.py          (Azure)
Check:  python module4A_more_agent_tools.py --check  (offline: calls the tools directly)
"""
import copy
import sys
from typing import Literal

from langchain_core.tools import tool
from pydantic import BaseModel

ORDERS = {"ORD-1001": {"status": "shipped", "items": 3, "unit_price": 499.0},
          "ORD-1002": {"status": "processing", "items": 1, "unit_price": 12499.0},
          "ORD-1003": {"status": "processing", "items": 2, "unit_price": 2000.0}}
_START = copy.deepcopy(ORDERS)


@tool
def get_order_status(order_id: str) -> dict:
    """Look up an order by id (e.g. ORD-1001). Returns status, item count and unit price, or not_found."""
    return ORDERS.get(order_id.upper(), {"status": "not_found"})


@tool
def cancel_order(order_id: str) -> dict:
    """Cancel an order that has not shipped yet. Returns {"result": ..., "status": ...}."""
    # TODO 1: unknown id -> {"result": "not_found", "status": "not_found"}
    #         status "processing" -> set it to "cancelled", return {"result": "cancelled", "status": "cancelled"}
    #         anything else -> {"result": "refused: order already <status>", "status": <status>}
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


@tool
def apply_discount(order_id: str, percent: float) -> dict:
    """Apply a percentage discount (1-20) to an order. Returns the new total in INR."""
    # TODO 2: unknown id -> {"error": "not_found"}; percent outside 1..20 -> {"error": "discount must be 1-20%"}
    #         otherwise {"order_id": .., "percent": .., "total_inr": round(items*unit_price*(1-percent/100), 2)}
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


class OrderAnswer(BaseModel):
    order_id: str
    # TODO 3a: add "cancelled" to the allowed statuses
    status: Literal["shipped", "processing", "not_found"]
    total_inr: float | None
    explanation: str


def agent_tools():
    from module3A_second_tool import calculator as safe_calc    # the safe calculator (no eval)

    @tool
    def calculator(expression: str) -> str:
        """Evaluate an arithmetic expression exactly, e.g. '3 * 499'."""
        return safe_calc(expression)
    # TODO 3b: return the list of tools the agent gets: the two old ones plus your two new ones
    return [get_order_status, calculator]


def run(question):
    from langchain.agents import create_agent
    from common import get_llm
    agent = create_agent(get_llm(), tools=agent_tools(), response_format=OrderAnswer,
                         system_prompt="You are an order-support agent. Use the tools; never guess numbers. "
                                       "Report refusals from tools honestly.")
    final = agent.invoke({"messages": [("user", question)]})
    for m in final["messages"]:
        for c in getattr(m, "tool_calls", []) or []:
            print(f"  tool call: {c['name']}({c['args']})")
    print("  ->", final["structured_response"])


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
        ORDERS.clear(); ORDERS.update(copy.deepcopy(_START))
        assert cancel_order.invoke({"order_id": "ord-1002"})["result"] == "cancelled", "processing order -> cancelled"
        assert ORDERS["ORD-1002"]["status"] == "cancelled", "status must change in ORDERS"
        assert cancel_order.invoke({"order_id": "ORD-1001"})["result"].startswith("refused"), "shipped -> refused"
        assert cancel_order.invoke({"order_id": "ORD-9"})["result"] == "not_found"
    _test(1, "cancel_order only cancels processing orders", t1)

    def t2():
        ORDERS.clear(); ORDERS.update(copy.deepcopy(_START))
        assert apply_discount.invoke({"order_id": "ORD-1003", "percent": 10})["total_inr"] == 3600.0, "2 x 2000 - 10%"
        assert "error" in apply_discount.invoke({"order_id": "ORD-1003", "percent": 50}), "50% must be refused"
        assert "error" in apply_discount.invoke({"order_id": "ORD-1003", "percent": 0}), "0% must be refused"
    _test(2, "apply_discount enforces 1-20% and computes the total", t2)

    def t3():
        if "cancelled" not in OrderAnswer.model_fields["status"].annotation.__args__:
            raise NotImplementedError
        names = {t.name for t in agent_tools()}
        assert {"cancel_order", "apply_discount"} <= names, "give both new tools to the agent"
    _test(3, "OrderAnswer allows 'cancelled' and the agent has the new tools", t3)
    _summary()


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        run("Please cancel ORD-1002.")
        run("Cancel ORD-1001, it is taking too long.")
        run("Give ORD-1003 a 15% loyalty discount. What is the new total?")
        run("Give ORD-1003 a 40% discount.")
