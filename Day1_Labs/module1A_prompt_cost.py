"""Module 1A - YOUR TURN: build better prompts and put a price on every call.

Module 1 showed that a precise prompt gives a better answer for fewer tokens.
Here you add two things a real team needs:

  TODO 1  build_prompt(topic, audience, bullets, avoid)
          Turn a vague topic into a structured prompt: role, audience, exact format, one constraint.
  TODO 2  call_cost_inr(tokens_in, tokens_out)
          Price of one call in INR, from the per-1M-token prices below.
  TODO 3  compare(prompts)
          Ask each prompt, and return one row per prompt: tokens in/out, words in the answer, cost.

Run:    python module1A_prompt_cost.py          (calls your Azure model, prints a comparison table)
Check:  python module1A_prompt_cost.py --check  (offline self-check, no Azure needed)
"""
import sys

PRICE_IN_USD_PER_1M = 1.25        # EXAMPLE prices: set the ones from your Azure pricing page
PRICE_OUT_USD_PER_1M = 10.00
USD_TO_INR = 84.0


def build_prompt(topic: str, audience: str, bullets: int = 3, avoid: str = "") -> str:
    # TODO 1: return ONE prompt string that contains
    #   - a role line, e.g. "You are a senior engineer explaining things to <audience>."
    #   - the task: explain <topic> in exactly <bullets> bullet points
    #   - a format rule: each bullet at most 20 words, no introduction
    #   - if avoid is given: "Do not mention <avoid>."
    raise NotImplementedError("TODO 1")   # <- replace this line with your code


def call_cost_inr(tokens_in: int, tokens_out: int) -> float:
    # TODO 2: cost = (tokens_in * input price + tokens_out * output price) / 1,000,000, converted to INR.
    #         Round to 4 decimals.
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def compare(prompts: list[str], ask) -> list[dict]:
    """ask(prompt) -> (answer_text, tokens_in, tokens_out). Passed in so the check can use a fake model."""
    # TODO 3: for every prompt call ask(prompt) and build a row:
    #   {"prompt": first 40 chars, "tokens_in": .., "tokens_out": .., "words": words in the answer,
    #    "cost_inr": call_cost_inr(..)}
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


def azure_ask(prompt):
    from common import get_client
    client, model = get_client()
    resp = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}])
    return resp.choices[0].message.content, resp.usage.prompt_tokens, resp.usage.completion_tokens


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
        p = build_prompt("vector databases", "Python developers", 3, avoid="pricing")
        assert "Python developers" in p, "audience missing"
        assert "3" in p and "bullet" in p.lower(), "number of bullets missing"
        assert "Do not mention pricing" in p, "the 'avoid' rule is missing"
        assert "Do not mention" not in build_prompt("x", "y"), "no avoid rule when avoid is empty"
    _test(1, "build_prompt has role, audience, bullets, format and avoid rule", t1)

    def t2():
        assert call_cost_inr(1_000_000, 0) == round(1.25 * USD_TO_INR, 4), "1M input tokens should cost 1.25 USD"
        assert call_cost_inr(0, 1000) == round(0.01 * USD_TO_INR, 4), "1000 output tokens should cost 0.01 USD"
    _test(2, "call_cost_inr uses input and output prices", t2)

    def t3():
        fake = lambda p: ("one two three", 100, 50)
        rows = compare(["first prompt", "second prompt"], fake)
        assert len(rows) == 2, "one row per prompt"
        assert rows[0]["words"] == 3 and rows[0]["tokens_out"] == 50, "words / tokens wrong"
        assert rows[0]["cost_inr"] == call_cost_inr(100, 50), "cost wrong"
    _test(3, "compare returns one priced row per prompt", t3)
    _summary()


def main():
    prompts = ["Tell me about vector databases.",
               build_prompt("vector databases", "Python developers", 3),
               build_prompt("vector databases", "a finance manager", 2, avoid="code")]
    print(f"{'prompt':<42}{'in':>6}{'out':>6}{'words':>7}{'INR':>9}")
    for r in compare(prompts, azure_ask):
        print(f"{r['prompt']:<42}{r['tokens_in']:>6}{r['tokens_out']:>6}{r['words']:>7}{r['cost_inr']:>9.4f}")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
