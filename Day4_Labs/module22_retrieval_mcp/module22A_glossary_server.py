"""Module 22A - YOUR TURN: build a second MCP server with all three primitives, scoped per caller.

Module 22 wrapped the retrieval tool as an MCP server with a tool, resources and a prompt, and limited
what each caller may see. Build the same shape for a company glossary (no model needed):
  python module22A_glossary_server.py --serve       runs the server over stdio

  TODO 1  tool lookup_term(term): the definition from GLOSSARY (case-insensitive), or
          {"term": term, "found": false}. Terms outside the caller's scope count as not found.
  TODO 2  resource template "glossary://{term}": the definition text; out-of-scope or unknown -> ValueError
  TODO 3  prompt explain_simply(term, definition): a prompt asking for a one-sentence explanation for a
          new joiner, that must keep the term's exact name
Scoping: GLOSSARY_SCOPE=security (env var) -> only the security terms are visible (default: all).

Run:    python module22A_glossary_server.py          (client: all primitives, then a security-only server)
Check:  python module22A_glossary_server.py --check
"""
import asyncio
import json
import os
import sys

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("glossary", log_level="WARNING")
GLOSSARY = {
    "SOC": ("security", "Security Operations Centre: the team that receives incident reports, reachable on ext. 4400."),
    "MFA": ("security", "Multi-factor authentication: a password plus a second factor; mandatory for all accounts."),
    "per diem": ("travel", "The daily allowance for meals on a business trip."),
    "high-cost city": ("travel", "A city with a 260 USD hotel cap, such as London, Singapore or Tokyo."),
}


def visible() -> dict:
    scope = os.getenv("GLOSSARY_SCOPE")
    return {t: d for t, (area, d) in GLOSSARY.items() if not scope or area in scope.split(",")}


def _find(term):
    return next(((t, d) for t, d in visible().items() if t.lower() == term.lower()), None)


# TODO 1: @mcp.tool() def lookup_term(term: str) -> dict: ...
#         found -> {"term": <exact name>, "found": True, "definition": ...}


# TODO 2: @mcp.resource("glossary://{term}") def term_resource(term: str) -> str: ...


# TODO 3: @mcp.prompt() def explain_simply(term: str, definition: str) -> str: ...


def _data(result):
    """Structured result of a tool call (older SDKs only fill the text content)."""
    return result.structuredContent or json.loads(result.content[0].text)


async def client_run(scope=None, verbose=True):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    env = dict(os.environ)
    env.pop("GLOSSARY_SCOPE", None)
    if scope:
        env["GLOSSARY_SCOPE"] = scope
    params = StdioServerParameters(command=sys.executable, args=[__file__, "--serve"], env=env)
    out = {}
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        out["tools"] = [t.name for t in (await s.list_tools()).tools]
        out["templates"] = [t.uriTemplate for t in (await s.list_resource_templates()).resourceTemplates]
        out["prompts"] = [p.name for p in (await s.list_prompts()).prompts]
        if "lookup_term" in out["tools"]:
            out["mfa"] = _data(await s.call_tool("lookup_term", {"term": "mfa"}))
            out["per_diem"] = _data(await s.call_tool("lookup_term", {"term": "per diem"}))
        if out["templates"]:
            try:
                out["res_soc"] = (await s.read_resource("glossary://SOC")).contents[0].text
            except Exception as e:
                out["res_soc"] = f"refused: {e}"
            try:
                out["res_unknown"] = (await s.read_resource("glossary://XYZ")).contents[0].text
            except Exception:
                out["res_unknown"] = "refused"
        if "explain_simply" in out["prompts"]:
            p = await s.get_prompt("explain_simply", {"term": "SOC", "definition": "Security Operations Centre"})
            out["prompt"] = p.messages[0].content.text
    if verbose:
        print(f"\n--- server scope: {scope or 'all'} ---")
        for k, v in out.items():
            print(f"{k:<12} {v}")
    return out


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
    print("Self-check (starts the server as a subprocess)\n")
    full = asyncio.run(client_run(verbose=False))
    sec = asyncio.run(client_run("security", verbose=False))

    def t1():
        if "lookup_term" not in full["tools"]:
            raise NotImplementedError
        assert full["mfa"]["found"] and full["mfa"]["term"] == "MFA", f"case-insensitive lookup, got {full['mfa']}"
        assert full["per_diem"]["found"] is True
        assert sec["per_diem"]["found"] is False, "a security-scoped caller must not see travel terms"
    _test(1, "lookup_term tool, scoped", t1)

    def t2():
        if not full["templates"]:
            raise NotImplementedError
        assert full["res_soc"].startswith("Security Operations Centre"), f"got {full['res_soc']}"
        assert full["res_unknown"] == "refused", "unknown term -> error"
    _test(2, "glossary://{term} resource template", t2)

    def t3():
        if "explain_simply" not in full["prompts"]:
            raise NotImplementedError
        assert "SOC" in full["prompt"] and "one" in full["prompt"].lower(), f"got {full['prompt']!r}"
    _test(3, "explain_simply prompt", t3)
    _summary()


if __name__ == "__main__":
    if "--serve" in sys.argv:
        mcp.run(transport="stdio")
    elif "--check" in sys.argv:
        check()
    else:
        asyncio.run(client_run())
        asyncio.run(client_run("security"))
