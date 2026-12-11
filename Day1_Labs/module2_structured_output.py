"""Module 2: turn model text into a validated Python object, with a bounded retry loop.

Run:  python module2_structured_output.py
"""
import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from common import get_client

client, MODEL = get_client()


class TicketTriage(BaseModel):
    category: Literal["billing", "technical", "account", "other"]
    priority: int = Field(ge=1, le=5)
    summary: str = Field(max_length=120)


SYSTEM = ('Triage the support ticket. Reply ONLY with JSON: '
          '{"category": "billing" | "technical" | "account" | "other", '
          '"priority": integer 1-5 (5 = most urgent), "summary": "at most 120 characters"}')


def triage(ticket: str, max_retries: int = 3, system: str = SYSTEM) -> TicketTriage:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": ticket}]
    for attempt in range(1, max_retries + 1):
        raw = client.chat.completions.create(
            model=MODEL, messages=messages, response_format={"type": "json_object"},
        ).choices[0].message.content
        try:
            result = TicketTriage.model_validate_json(raw)
            print(f"  attempt {attempt}: valid")
            return result
        except ValidationError as e:
            first = e.errors(include_url=False)[0]
            print(f"  attempt {attempt}: invalid ({'.'.join(map(str, first['loc']))}: {first['msg']}) -> sending the error back")
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": f"Fix this JSON. Errors: {e.errors(include_url=False)}"}]
    raise RuntimeError(f"no valid TicketTriage after {max_retries} attempts")


TICKETS = ["I was charged twice for the AWS lab bundle.",
           "kubectl times out when I connect to the lab cluster.",
           "I can't reset my password, the email never arrives.",
           "Do you have a training centre in Pune?",
           "Production lab VMs for 40 students are all down before class!"]

for t in TICKETS:
    print(t)
    print("  ->", triage(t).model_dump())

# Break it on purpose: ask for a category that is not allowed, so validation fails and retries kick in
print("\nForced failure:")
try:
    fixed = triage(TICKETS[0], system=SYSTEM + ' Use the category "refund".')
    print("   model corrected itself after seeing the validation error ->", fixed.model_dump())
except RuntimeError as e:
    print("  ", e, "(the bad output never reached the application)")
