"""Module 1: your first LLM API call - see how much the prompt changes the answer (and the tokens).

Run:  python module1_first_call.py        (.env with AZURE_AI_* settings; see common.py)
"""
from common import get_client

client, MODEL = get_client()          # Azure v1 endpoint; MODEL = your deployment name


def ask(prompt: str) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
    )                                 # no temperature: GPT-5 models reject it
    u = resp.usage
    print(f"tokens in={u.prompt_tokens} out={u.completion_tokens}")
    return resp.choices[0].message.content


print(ask("Tell me about vector databases."))
print("-" * 60)
print(ask("In 3 bullet points for a Python developer, explain what "
          "a vector database is and when NOT to use one."))
