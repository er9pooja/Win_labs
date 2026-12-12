"""Module 23: an agent that discovers its tools from MCP servers at startup,
filtered by a policy allowlist BEFORE the model ever sees them.

Startup:  connect to every server in mcp_policy.yaml -> list_tools() -> policy filter
          -> offer only the allowed tools to the model (names prefixed with the server)
Run time: every tool call is checked against the same policy again before it is sent.

Run:  python discovering_agent.py            # discovery report + an agent run with your Azure model
      python discovering_agent.py --no-llm   # discovery report and gate tests only
Files: mcp_policy.yaml, retrieval_mcp_server.py, ops_tools_server.py, rag_tool.py, common.py
"""
import asyncio
import json
import sys
from contextlib import AsyncExitStack

import yaml
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

POLICY = yaml.safe_load(open("mcp_policy.yaml"))
SEP = "__"                                      # model-facing name: <server>__<tool>


def qualified(server, tool):
    return f"{server}{SEP}{tool}"


async def discover(stack):
    """Connect to every configured server and ask: what can I call right now?"""
    sessions, offered, report = {}, {}, []
    seen_names = {}
    for server, cfg in POLICY["servers"].items():
        cmd = [sys.executable if c == "python" else c for c in cfg["command"]]
        try:
            # A server sees only a minimal default environment plus what the policy names:
            # your Azure key and other secrets are NOT passed to MCP servers.
            env = {**get_default_environment(), **cfg.get("env", {})}
            params = StdioServerParameters(command=cmd[0], args=cmd[1:], env=env)
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            tools = (await session.list_tools()).tools
        except Exception as e:                   # an unreachable server must not stop the agent
            report.append((server, "*", "SKIPPED", f"server unavailable: {e}"))
            continue
        sessions[server] = session
        for tool in tools:
            reasons = []
            if tool.name not in cfg.get("allow_tools", []):
                reasons.append("not on the allowlist")
            if tool.name in seen_names:
                reasons.append(f"same name as {seen_names[tool.name]}.{tool.name} (shadowing)")
            seen_names.setdefault(tool.name, server)
            if reasons:
                report.append((server, tool.name, "DENIED", "; ".join(reasons)))
            else:
                offered[qualified(server, tool.name)] = (server, tool)
                report.append((server, tool.name, "OFFERED", "on the allowlist"))
    return sessions, offered, report


def gate(name, offered):
    """Run-time check: only tools that passed the startup filter may be called."""
    if name not in offered:
        return False, "not an offered tool (filtered at discovery or unknown)"
    server, tool = offered[name]
    if tool.name not in POLICY["servers"][server]["allow_tools"]:
        return False, "no longer on the allowlist"
    return True, "allowed"


async def call(name, args, offered, sessions):
    ok, reason = gate(name, offered)
    if not ok:
        print(f"   BLOCKED  {name}({json.dumps(args)[:50]})  <- {reason}")
        return f"BLOCKED by policy: {reason}"
    server, tool = offered[name]
    result = await sessions[server].call_tool(tool.name, args)
    text = json.dumps(result.structuredContent) if result.structuredContent else result.content[0].text
    print(f"   CALLED   {name}({json.dumps(args)[:50]}) -> {' '.join(text.split())[:80]}")
    return text


async def run_agent(question, offered, sessions):
    from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
    from langchain_core.tools import StructuredTool
    from common import get_llm

    async def _noop(**kwargs):                   # execution goes through call(), never directly
        return ""
    tools = [StructuredTool(name=n, description=t.description or "", args_schema=t.inputSchema, coroutine=_noop)
             for n, (_, t) in offered.items()]
    model = get_llm().bind_tools(tools)
    messages = [SystemMessage("Use the tools. Cite chunk ids from search results. Plain text."),
                HumanMessage(question)]
    for _ in range(6):
        reply = await model.ainvoke(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return reply.content
        for c in reply.tool_calls:
            messages.append(ToolMessage(await call(c["name"], c["args"], offered, sessions), tool_call_id=c["id"]))
    return "(step limit)"


async def main():
    async with AsyncExitStack() as stack:
        sessions, offered, report = await discover(stack)

        print("\nDiscovery report (what the servers offer vs. what the model gets):")
        for server, tool, verdict, why in report:
            print(f"  {verdict:<8} {server}.{tool:<18} {why}")
        print(f"\nTools offered to the model: {list(offered)}")

        print("\nRun-time gate: calls the model should never be able to make")
        await call(qualified("ops-tools", "run_shell"), {"command": "rm -rf /"}, offered, sessions)
        await call(qualified("ops-tools", "search_documents"), {"query": "secrets"}, offered, sessions)
        await call("delete_records", {"table": "customers", "where": "all"}, offered, sessions)

        if "--no-llm" not in sys.argv:
            print("\nAgent run with only the allowed tools:")
            answer = await run_agent("I'm staying 3 nights in Tokyo. What is the most I can claim for the "
                                     "hotel? Check the policy and cite it.", offered, sessions)
            print(f"\nAnswer: {answer}")


if __name__ == "__main__":
    asyncio.run(main())
