"""Module 21: a minimal MCP server exposing ONE tool (open-source MCP Python SDK).

The client starts this file and talks to it over stdio (JSON-RPC messages on stdin/stdout).
Run it on its own only to check that it starts:  python mcp_server.py   (Ctrl+C to stop)
pip install "mcp[cli]"
"""
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP("travel-policy", log_level="WARNING")   # the server's name, shown to clients

HOTEL_CAPS = {"tokyo": 260, "london": 260, "singapore": 260}


class HotelLimit(BaseModel):                        # typed result -> MCP output schema + structured content
    city: str
    nights: int
    per_night_usd: int
    total_usd: int


@mcp.tool()
def hotel_limit(city: str, nights: int = 1) -> HotelLimit:
    """Maximum hotel amount an employee may claim for a stay in a city.

    Args:
        city: City of the stay, e.g. "Tokyo".
        nights: Number of nights.
    """
    per_night = HOTEL_CAPS.get(city.lower(), 180)  # 180 USD in standard cities
    return HotelLimit(city=city, nights=nights, per_night_usd=per_night, total_usd=per_night * nights)


if __name__ == "__main__":
    mcp.run(transport="stdio")
