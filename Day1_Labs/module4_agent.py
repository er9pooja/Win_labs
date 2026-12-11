"""Module 4 (Milestone 1): a LangChain agent with two tools and a structured, typed answer.

Run:  python module4_agent.py
"""
from typing import Literal

from langchain.agents import create_agent
from langchain_core.tools import tool
from pydantic import BaseModel

from common import get_llm
from module3_tool_calling import calculator as safe_calculator

ORDERS = {"ORD-1001": {"status": "shipped", "items": 3, "unit_price": 499.0},
          "ORD-1002": {"status": "processing", "items": 1, "unit_price": 12499.0}}


@tool
def get_order_status(order_id: str) -> dict:
    """Look up an order by id (e.g. ORD-1001). Returns status, item count and unit price, or not_found."""
    return ORDERS.get(order_id.upper(), {"status": "not_found"})


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression exactly, e.g. '3 * 499'."""
    return safe_calculator(expression)


class OrderAnswer(BaseModel):
    order_id: str
    status: Literal["shipped", "processing", "not_found"]
    total_inr: float | None
    explanation: str


agent = create_agent(get_llm(), tools=[get_order_status, calculator],
                     system_prompt="You are an order-support agent. Use the tools; never guess numbers.",
                     response_format=OrderAnswer)


def run(question):
    print(f"\nQ: {question}")
    final = None
    for step in agent.stream({"messages": [("user", question)]}, stream_mode="values"):
        last = step["messages"][-1]
        for c in getattr(last, "tool_calls", []):
            print(f"  tool call: {c['name']}({c['args']})")       # streamed as the agent decides
        final = step
    ai = [m for m in final["messages"] if m.type == "ai"]
    print(f"  model calls: {len(ai)}, tool calls: {sum(len(m.tool_calls) for m in ai)}")
    print("  structured_response:", final["structured_response"])


run("What is the status of ORD-1001, and what is its total value?")
run("What is the status of ORD-9999?")          # must report not_found, not invent an order
