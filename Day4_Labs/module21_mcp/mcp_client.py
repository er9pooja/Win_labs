"""Module 21: an MCP client that starts the server, discovers its tool and calls it.

Run:  python mcp_client.py
"""
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])


async def main():
    async with stdio_client(SERVER) as (read, write):          # 1. start the server process
        async with ClientSession(read, write) as session:
            init = await session.initialize()                  # 2. handshake
            print(f"Connected to '{init.serverInfo.name}' (MCP protocol {init.protocolVersion})")

            tools = await session.list_tools()                 # 3. discovery: what can this server do?
            for tool in tools.tools:
                print(f"\nTool: {tool.name}\n  description: {tool.description.splitlines()[0]}")
                print(f"  input schema:  {json.dumps(tool.inputSchema)}")
                print(f"  output schema: {json.dumps(tool.outputSchema)}")

            # 4. the shape of an MCP request (what goes over the wire, as JSON-RPC)
            request = types.CallToolRequest(method="tools/call", params=types.CallToolRequestParams(
                name="hotel_limit", arguments={"city": "Tokyo", "nights": 3}))
            print("\nRequest (JSON-RPC method + params):")
            print(" ", json.dumps({"jsonrpc": "2.0", "id": 1, **request.model_dump(exclude_none=True)}))

            result = await session.call_tool("hotel_limit", {"city": "Tokyo", "nights": 3})   # 5. call it
            print("\nResponse (result):")
            print(" ", json.dumps({"jsonrpc": "2.0", "id": 1, "result": result.model_dump(exclude_none=True)}))
            print("\nStructured result:", result.structuredContent)

            bad = await session.call_tool("hotel_limit", {"nights": 3})                        # 6. an error
            print(f"\nCall without the required 'city': isError={bad.isError}")
            print(" ", bad.content[0].text[:150])


if __name__ == "__main__":
    asyncio.run(main())
