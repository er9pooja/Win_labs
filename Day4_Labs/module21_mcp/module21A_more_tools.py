"""Module 21A - YOUR TURN: grow the MCP server - a second tool, a resource, and input validation.

Module 21's server exposed one tool, hotel_limit. This file is BOTH a server and its test client:
  python module21A_more_tools.py --serve   runs the server over stdio (the client starts it for you)

  TODO 1  tool meal_allowance(city, days): 60 USD a day in high-cost cities (tokyo, london, singapore),
          40 USD elsewhere; days must be 1..30 (raise ValueError otherwise -> the client sees isError)
  TODO 2  resource "policy://hotel-caps": the HOTEL_CAPS table as text, one "city: cap" per line,
          plus "default: 180"
  TODO 3  describe(tools): from list_tools() results build {tool name: sorted required argument names}
          - what a client uses to check a server before trusting it

Run:    python module21A_more_tools.py          (starts the server, discovers and calls everything)
Check:  python module21A_more_tools.py --check
"""
import asyncio
import json
import sys

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP("travel-policy-plus", log_level="WARNING")
HOTEL_CAPS = {"tokyo": 260, "london": 260, "singapore": 260}


class HotelLimit(BaseModel):
    city: str
    nights: int
    per_night_usd: int
    total_usd: int


@mcp.tool()
def hotel_limit(city: str, nights: int = 1) -> HotelLimit:
    """Maximum hotel amount an employee may claim for a stay in a city."""
    per_night = HOTEL_CAPS.get(city.lower(), 180)
    return HotelLimit(city=city, nights=nights, per_night_usd=per_night, total_usd=per_night * nights)


# TODO 1: add the decorated tool here:  @mcp.tool()  def meal_allowance(city: str, days: int) -> dict:
#         return {"city": city, "days": days, "per_day_usd": ..., "total_usd": ...}


# TODO 2: add the resource:  @mcp.resource("policy://hotel-caps")  def hotel_caps() -> str: ...


def describe(tools) -> dict:
    """tools: the .tools list from session.list_tools()"""
    # TODO 3: {t.name: sorted(t.inputSchema.get("required", [])) for each tool}
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


def _data(result):
    """Structured result of a tool call (older SDKs only fill the text content)."""
    return result.structuredContent or json.loads(result.content[0].text)


async def client_run(verbose=True):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    server = StdioServerParameters(command=sys.executable, args=[__file__, "--serve"])
    out = {}
    async with stdio_client(server) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        tools = (await s.list_tools()).tools
        out["tools"] = sorted(t.name for t in tools)
        out["resources"] = sorted(str(x.uri) for x in (await s.list_resources()).resources)
        try:
            out["describe"] = describe(tools)
        except NotImplementedError:
            out["describe"] = None
        if "meal_allowance" in out["tools"]:
            ok = await s.call_tool("meal_allowance", {"city": "Tokyo", "days": 3})
            bad = await s.call_tool("meal_allowance", {"city": "Tokyo", "days": 45})
            out["meal"], out["meal_bad_is_error"] = _data(ok), bad.isError
        if "policy://hotel-caps" in out["resources"]:
            out["caps"] = (await s.read_resource("policy://hotel-caps")).contents[0].text
    if verbose:
        for k, v in out.items():
            print(f"{k:<18} {v}")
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
    out = asyncio.run(client_run(verbose=False))

    def t1():
        if "meal_allowance" not in out["tools"]:
            raise NotImplementedError
        assert out["meal"]["total_usd"] == 180, f"Tokyo 3 days = 180 USD, got {out['meal']}"
        assert out["meal_bad_is_error"] is True, "45 days must come back as an error"
    _test(1, "meal_allowance tool with validation", t1)

    def t2():
        if "policy://hotel-caps" not in out["resources"]:
            raise NotImplementedError
        assert "tokyo: 260" in out["caps"] and "default: 180" in out["caps"], f"got {out['caps']!r}"
    _test(2, "policy://hotel-caps resource", t2)

    def t3():
        if out["describe"] is None:
            raise NotImplementedError
        assert out["describe"]["hotel_limit"] == ["city"], f"got {out['describe']}"
    _test(3, "describe() lists required arguments per tool", t3)
    _summary()


if __name__ == "__main__":
    if "--serve" in sys.argv:
        mcp.run(transport="stdio")
    elif "--check" in sys.argv:
        check()
    else:
        asyncio.run(client_run())
