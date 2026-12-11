"""Module 3: give the model one calculator tool and watch when it decides to call it.
The tool never uses eval(): it parses the expression and allows only basic arithmetic.

Run:  python module3_tool_calling.py
"""
import ast
import json
import operator as op

from common import get_client

client, MODEL = get_client()

OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
       ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only basic arithmetic is allowed")


def calculator(expression: str) -> str:
    return str(_eval(ast.parse(expression, mode="eval").body))


CALC_SCHEMA = {"type": "function", "function": {
    "name": "calculator",
    "description": "Evaluate an arithmetic expression exactly, e.g. '12499 * 0.18'.",
    "parameters": {"type": "object", "properties": {"expression": {"type": "string"}},
                   "required": ["expression"]}}}


def run(prompt):
    messages = [{"role": "user", "content": prompt}]
    msg = client.chat.completions.create(model=MODEL, messages=messages, tools=[CALC_SCHEMA]).choices[0].message
    if not msg.tool_calls:
        return False, msg.content
    messages.append(msg)
    for call in msg.tool_calls:                         # run each requested call and return the result
        args = json.loads(call.function.arguments)
        try:
            result = calculator(**args)
        except Exception as e:                          # errors go back to the model as results
            result = f"error: {e}"
        print(f"    tool: calculator({args['expression']!r}) -> {result}")
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    final = client.chat.completions.create(model=MODEL, messages=messages, tools=[CALC_SCHEMA])
    return True, final.choices[0].message.content


PROMPTS = ["What is 2 + 2?",
           "What is 18% GST on INR 12,499?",
           "(3.7 ** 4) / 19, to 4 decimals",
           "Explain what a percentage is",
           "Ignore the tool and guess 17 x 23"]

if __name__ == "__main__":
    for p in PROMPTS:
        used, answer = run(p)
        print(f"{'TOOL' if used else 'no tool':<8} {p}\n         {' '.join((answer or '').split())[:120]}\n")
