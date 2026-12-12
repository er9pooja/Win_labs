"""Module 22: a client for the retrieval MCP server.

  1. all three primitives over stdio: tool, resources, prompt (+ optional LLM answer with --llm)
  2. scoping over stdio: a server allowed to expose only the travel policy
  3. authentication + scoping over HTTP: two bearer tokens with different scopes, and a bad one

Run:  python retrieval_mcp_client.py          # add --llm to let your Azure model answer (common.py)
"""
import asyncio
import json
import os
import subprocess
import sys
import time

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

QUESTION = "What is the hotel limit in Tokyo?"


def server(env=None):
    return StdioServerParameters(command=sys.executable, args=["retrieval_mcp_server.py"],
                                 env={**os.environ, **(env or {})})


def show_chunks(result):
    chunks = result.structuredContent["result"] if result.structuredContent else []
    for c in chunks:
        print(f"    [{c['chunk_id']}] ({c['distance']}) {c['text'][:70]}...")
    return chunks


async def part1_primitives(use_llm):
    print("\n1) Tool, resources and prompt over stdio")
    async with stdio_client(server()) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        print("  tools:     ", [t.name for t in (await s.list_tools()).tools])
        print("  resources: ", [str(x.uri) for x in (await s.list_resources()).resources],
              "+ templates", [t.uriTemplate for t in (await s.list_resource_templates()).resourceTemplates])
        print("  prompts:   ", [p.name for p in (await s.list_prompts()).prompts])

        print(f"\n  tool search_documents({QUESTION!r}):")
        chunks = show_chunks(await s.call_tool("search_documents", {"query": QUESTION, "k": 2}))

        doc = await s.read_resource("docs://travel_policy")
        print(f"\n  resource docs://travel_policy:\n    {doc.contents[0].text[:90]}...")

        context = "\n".join(f"[{c['chunk_id']}] {c['text']}" for c in chunks)
        prompt = await s.get_prompt("cited_answer", {"question": QUESTION, "chunks": context})
        text = prompt.messages[0].content.text
        print(f"\n  prompt cited_answer -> {len(text)} characters, starts: {text[:70]!r}")

        if use_llm:                               # the CLIENT's model answers; the server never sees a key
            from common import get_llm
            print("\n  Azure answer:", get_llm().invoke(text).content)


async def part2_stdio_scope():
    print("\n2) Scoping over stdio: server started with MCP_ALLOWED_SOURCES=travel_policy")
    async with stdio_client(server({"MCP_ALLOWED_SOURCES": "travel_policy"})) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        print("  docs://index ->", (await s.read_resource("docs://index")).contents[0].text.split())
        print("  search 'How fast must I report a security incident?':")
        show_chunks(await s.call_tool("search_documents", {"query": "How fast must I report a security incident?"}))
        try:
            await s.read_resource("docs://security_policy")
        except Exception as e:
            print(f"  read docs://security_policy -> refused: {str(e).split(': ')[-1][:80]}")


def root_cause(error):
    """Errors from async clients arrive wrapped in groups: find the HTTP status inside."""
    for sub in getattr(error, "exceptions", []):
        return root_cause(sub)
    status = getattr(getattr(error, "response", None), "status_code", None)
    return f"HTTP {status}" if status else f"{type(error).__name__}: {str(error)[:60]}"


async def http_session(token, fn):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(headers=headers, timeout=30) as http:
        async with streamable_http_client("http://127.0.0.1:8000/mcp", http_client=http) as (r, w, _):
            async with ClientSession(r, w) as s:
                await s.initialize()
                return await fn(s)


async def part3_http_auth():
    print("\n3) Authentication + scoping over HTTP (bearer tokens)")
    proc = subprocess.Popen([sys.executable, "retrieval_mcp_server.py", "--http"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(120):                                    # wait for the server (loads the model first)
            try:
                httpx.get("http://127.0.0.1:8000/mcp", timeout=1)
                break
            except httpx.HTTPError:
                time.sleep(0.5)

        async def index(s):
            return (await s.read_resource("docs://index")).contents[0].text.split()

        for token in ["analyst-token", "travel-desk-token", "made-up-token", None]:
            try:
                print(f"  {str(token):<18} -> may read {await http_session(token, index)}")
            except Exception as e:
                print(f"  {str(token):<18} -> refused ({root_cause(e)})")
    finally:
        proc.terminate()


async def main():
    await part1_primitives("--llm" in sys.argv)
    await part2_stdio_scope()
    await part3_http_auth()


if __name__ == "__main__":
    asyncio.run(main())
