"""Module 3A - YOUR TURN: give the model a SECOND tool and dispatch calls by name.

Module 3 had one tool (calculator). Real agents have several, so the code must look up
which function to run from the name the model sends back - never with eval().

  TODO 1  convert_currency(amount, from_currency, to_currency) using the fixed RATES table
          (unknown currency -> raise ValueError)
  TODO 2  CONVERT_SCHEMA: the JSON schema the model sees (name, description, 3 required parameters)
  TODO 3  dispatch(name, arguments_json): run the right function from TOOL_FUNCS, return a string;
          unknown tool or bad arguments -> "error: ..." (errors go back to the model, never crash)

Run:    python module3A_second_tool.py          (Azure: the model picks between the two tools)
Check:  python module3A_second_tool.py --check  (offline)
"""
import ast
import json
import operator as op
import sys

# ---- Module 3's safe calculator and its schema (unchanged) ----
OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg}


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

RATES = {"INR": 1.0, "USD": 84.0, "EUR": 91.0, "GBP": 106.0}    # 1 unit = this many INR (example rates)


def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    # TODO 1: convert via INR: amount * RATES[from] / RATES[to]; round to 2 decimals; return as a string.
    #         Currency codes may arrive in lower case. Unknown code -> raise ValueError("unknown currency ...")
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


# TODO 2: write the schema in the same shape as CALC_SCHEMA (type function, name, description,
#         parameters with amount:number, from_currency:string, to_currency:string, all required)
CONVERT_SCHEMA = {}

TOOL_FUNCS = {"calculator": calculator, "convert_currency": convert_currency}


def dispatch(name: str, arguments_json: str) -> str:
    # TODO 3: look the function up in TOOL_FUNCS, call it with the parsed JSON arguments, return str(result).
    #         Unknown name -> "error: unknown tool <name>". Any exception -> "error: <message>".
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


def run(prompt):
    from common import get_client
    client, model = get_client()
    tools = [CALC_SCHEMA, CONVERT_SCHEMA]
    messages = [{"role": "user", "content": prompt}]
    msg = client.chat.completions.create(model=model, messages=messages, tools=tools).choices[0].message
    if not msg.tool_calls:
        return msg.content
    messages.append(msg)
    for call in msg.tool_calls:
        result = dispatch(call.function.name, call.function.arguments)
        print(f"    tool: {call.function.name}({call.function.arguments}) -> {result}")
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return client.chat.completions.create(model=model, messages=messages, tools=tools).choices[0].message.content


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
        assert convert_currency(1, "usd", "inr") == "84.0", "1 USD should be 84.0 INR"
        assert convert_currency(840, "INR", "USD") == "10.0", "840 INR should be 10.0 USD"
        try:
            convert_currency(1, "JPY", "INR")
            raise AssertionError("unknown currency must raise ValueError")
        except ValueError:
            pass
    _test(1, "convert_currency converts and rejects unknown codes", t1)

    def t2():
        if not CONVERT_SCHEMA:
            raise NotImplementedError
        f = CONVERT_SCHEMA["function"]
        assert f["name"] == "convert_currency", "name must match the function"
        assert set(f["parameters"]["required"]) == {"amount", "from_currency", "to_currency"}, "3 required params"
        assert f["parameters"]["properties"]["amount"]["type"] == "number", "amount is a number"
    _test(2, "CONVERT_SCHEMA describes the tool to the model", t2)

    def t3():
        assert dispatch("calculator", '{"expression": "2+3"}') == "5", "calculator via dispatch"
        assert dispatch("convert_currency", '{"amount": 1, "from_currency": "GBP", "to_currency": "INR"}') == "106.0"
        assert dispatch("rm_rf", "{}").startswith("error"), "unknown tool -> error string"
        assert dispatch("calculator", '{"expression": "__import__(1)"}').startswith("error"), "bad args -> error string"
    _test(3, "dispatch picks the function by name and never crashes", t3)
    _summary()


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        for p in ["What is 260 USD in INR?", "What is 18% of 12499?", "Convert 500 EUR to GBP, then add 10%"]:
            print(f"\n{p}\n  -> {run(p)}")
