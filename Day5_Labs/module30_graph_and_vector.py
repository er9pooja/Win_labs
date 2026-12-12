"""Module 30: give an agent BOTH a vector-retrieval tool and a graph-query tool, and have it
choose between them per question (GraphRAG).

  search_documents  vector search over policy and runbook TEXT    -> "what does it say / what is similar"
  graph_query       traversal of the IT-estate graph (Module 29)  -> "what is connected / affected / owned"

Each test question is labelled with the retrieval path it needs (vector, graph or both), so the
agent's choices are scored - and compared with a simple keyword router.

Run:  python module30_graph_and_vector.py
Files: common.py, rag_tool.py, module29_graph_traversal.py, .env
"""
import difflib
import json
from typing import Literal

import networkx as nx
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from common import get_llm
from module29_graph_traversal import G, NODES, by_rel
from rag_tool import get_vector_db


# ---------------- tool 1: vector retrieval (text) ----------------
@tool
def search_documents(query: str) -> str:
    """Search the TEXT of company documents (travel and expense policy, security policy, incident
    runbook). Use for: what a policy or runbook says, rules, limits, procedures.
    Returns chunks with ids to cite, e.g. [incident_runbook#1]."""
    return "\n".join(f"[{d.metadata['chunk_id']}] {d.page_content}"
                     for d in get_vector_db().similarity_search(query, k=2))


# ---------------- tool 2: graph traversal (relationships) ----------------
def _rel(node, rel, direction="out"):
    edges = G.out_edges(node, data=True) if direction == "out" else G.in_edges(node, data=True)
    return sorted({(v if direction == "out" else u) for u, v, d in edges if d["rel"] == rel})


def _oncall(node):
    teams = _rel(node, "OWNED_BY")
    return {"teams": teams, "on_call": sorted({p for t in teams for p in _rel(t, "ON_CALL_FOR", "in")})}


@tool
def graph_query(operation: Literal["dependencies", "blast_radius", "owner", "path", "error_code",
                                   "runs_on", "cycles"],
                node: str = "", target: str = "") -> str:
    """Query the IT-estate GRAPH (services, databases, hosts, teams, on-call people, error codes,
    runbooks and how they are linked). Use for: dependencies, what breaks if X fails, who owns or
    is on call for X, how two things are connected, what runs where, dependency cycles.
    operation: dependencies (what node needs, at any depth) | blast_radius (what breaks if node fails,
    and who to page) | owner (team and on-call for node) | path (how node connects to target) |
    error_code (service, runbook and on-call for an error code) | runs_on (what runs on a host, or
    where node runs) | cycles (dependency cycles; no node needed)."""
    if operation != "cycles" and node not in NODES:
        return json.dumps({"error": f"unknown node '{node}'",
                           "did_you_mean": difflib.get_close_matches(node, NODES, n=3, cutoff=0.3)})
    deps = by_rel("DEPENDS_ON")
    if operation == "dependencies":
        result = {"direct": _rel(node, "DEPENDS_ON"), "all": sorted(nx.descendants(deps, node)) if node in deps else []}
    elif operation == "blast_radius":
        hit = sorted(nx.ancestors(deps, node)) if node in deps else []
        owners = [_oncall(n) for n in hit + [node]]
        result = {"impacted": hit, "teams": sorted({t for o in owners for t in o["teams"]}),
                  "page": sorted({p for o in owners for p in o["on_call"]})}
    elif operation == "owner":
        result = _oncall(node)
    elif operation == "path":
        if target not in NODES:
            return json.dumps({"error": f"unknown target '{target}'"})
        path = nx.shortest_path(G.to_undirected(as_view=True), node, target)
        result = {"path": [f"{a} -{list((G.get_edge_data(a, b) or G.get_edge_data(b, a)).values())[0]['rel']}- {b}"
                           for a, b in zip(path, path[1:])]}
    elif operation == "error_code":
        service = _rel(node, "RAISES", "in")
        result = {"raised_by": service, "runbook": _rel(node, "HANDLED_BY"),
                  **(_oncall(service[0]) if service else {})}
    elif operation == "runs_on":
        result = {"runs_here": _rel(node, "RUNS_ON", "in"), "runs_on": _rel(node, "RUNS_ON")}
    else:
        result = {"cycles": [c for c in nx.simple_cycles(deps)]}
    return json.dumps({"operation": operation, "node": node, **result})


TOOLS = {t.name: t for t in [search_documents, graph_query]}
SYSTEM = ("You are an IT operations assistant with two retrieval tools. Use search_documents for what "
          "documents SAY (policies, runbook steps). Use graph_query for how things are CONNECTED "
          "(dependencies, impact, owners, on-call, what runs where). Use both when a question needs both. "
          "Cite document chunk ids. Answer briefly in plain text.")

# ---------------- labelled questions: which path each one needs ----------------
QUESTIONS = [
    ("What is the hotel limit per night in Tokyo?", {"search_documents"}),
    ("If tracking-db goes down, which services are affected and who should be paged?", {"graph_query"}),
    ("Logs show ERR-5003. What does the runbook say to do, and who is on call for the service raising it?",
     {"search_documents", "graph_query"}),
    ("How quickly must a security incident be reported?", {"search_documents"}),
    ("Which services run on k8s-prod-1?", {"graph_query"}),
    ("Do we have any dependency cycles between services?", {"graph_query"}),
    ("Who looks after billing-db?", {"graph_query"}),        # graph question, but no keyword gives it away
]

GRAPH_WORDS = ("depend", "affected", "goes down", "fails", "on call", "on-call", "page", "owns", "owner",
               "run on", "runs on", "connected", "cycle")
TEXT_WORDS = ("limit", "policy", "what does", "say", "how quickly", "how fast", "must", "rule", "steps")


def keyword_router(question):
    """The explicit alternative to letting the model choose: simple rules."""
    q = question.lower()
    chosen = set()
    if any(w in q for w in GRAPH_WORDS):
        chosen.add("graph_query")
    if any(w in q for w in TEXT_WORDS):
        chosen.add("search_documents")
    return chosen or {"search_documents"}


def ask(model, question):
    messages, used = [SystemMessage(SYSTEM), HumanMessage(question)], []
    for _ in range(6):
        reply = model.invoke(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return reply.content, used
        for c in reply.tool_calls:
            used.append(c["name"])
            result = str(TOOLS[c["name"]].invoke(c["args"]))
            print(f"   {c['name']}({json.dumps(c['args'])}) -> {' '.join(result.split())[:90]}")
            messages.append(ToolMessage(result, tool_call_id=c["id"]))
    return "(step limit)", used


def main():
    model = get_llm().bind_tools(list(TOOLS.values()))
    agent_ok = router_ok = 0
    rows = []
    for question, needed in QUESTIONS:
        print(f"\nQ: {question}")
        answer, used = ask(model, question)
        chosen, routed = set(used), keyword_router(question)
        agent_ok += chosen == needed
        router_ok += routed == needed
        rows.append((question, needed, chosen, routed))
        print(f"   answer: {' '.join(answer.split())[:160]}")
        print(f"   needed {sorted(needed)} | agent chose {sorted(chosen)} {'OK' if chosen == needed else 'MISS'}"
              f" | keyword router {sorted(routed)} {'OK' if routed == needed else 'MISS'}")
    print(f"\nRetrieval-path choice: agent {agent_ok}/{len(QUESTIONS)}, keyword router {router_ok}/{len(QUESTIONS)}")


if __name__ == "__main__":
    main()
