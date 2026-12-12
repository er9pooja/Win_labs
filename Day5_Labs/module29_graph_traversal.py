"""Module 29: model a small relationship dataset as a graph and run traversal queries on it.

Dataset: the IT estate behind the shipment-tracking runbook - services, databases, hosts, teams,
people, error codes and runbooks, linked by typed relationships. Questions like "what breaks if
the tracking database fails?" are about LINKS, which chunk-based vector search cannot follow.

Graph library: NetworkX (open source, no server). Each query also prints the equivalent Cypher
for Neo4j Community, so the same lab works there.

Run:  python module29_graph_traversal.py            # all queries
      python module29_graph_traversal.py --draw     # also save the graph as asset_graph.png
pip install networkx matplotlib
"""
import sys

import networkx as nx

# ---------------- 1. the data: nodes with a type, edges with a relationship ----------------
NODES = {
    "customer-portal": "Service", "tracking-api": "Service", "billing-api": "Service",
    "notification-svc": "Service", "carrier-feed": "ExternalFeed",
    "tracking-db": "Database", "billing-db": "Database",
    "k8s-prod-1": "Cluster", "db-host-7": "Host",
    "Platform Ops": "Team", "Billing Team": "Team",
    "Asha (on call)": "Person", "Ravi (on call)": "Person",
    "ERR-4012": "ErrorCode", "ERR-5003": "ErrorCode",
    "RB-12": "Runbook", "RB-31": "Runbook",
}
EDGES = [  # (from, relationship, to)
    ("customer-portal", "DEPENDS_ON", "tracking-api"),
    ("customer-portal", "DEPENDS_ON", "billing-api"),
    ("tracking-api", "DEPENDS_ON", "tracking-db"),
    ("tracking-api", "DEPENDS_ON", "carrier-feed"),
    ("billing-api", "DEPENDS_ON", "billing-db"),
    ("billing-api", "DEPENDS_ON", "notification-svc"),
    ("notification-svc", "DEPENDS_ON", "billing-api"),        # a deliberate dependency cycle
    ("notification-svc", "DEPENDS_ON", "tracking-db"),
    ("tracking-api", "RUNS_ON", "k8s-prod-1"), ("billing-api", "RUNS_ON", "k8s-prod-1"),
    ("customer-portal", "RUNS_ON", "k8s-prod-1"), ("notification-svc", "RUNS_ON", "k8s-prod-1"),
    ("tracking-db", "RUNS_ON", "db-host-7"), ("billing-db", "RUNS_ON", "db-host-7"),
    ("tracking-api", "OWNED_BY", "Platform Ops"), ("customer-portal", "OWNED_BY", "Platform Ops"),
    ("tracking-db", "OWNED_BY", "Platform Ops"),
    ("billing-api", "OWNED_BY", "Billing Team"), ("billing-db", "OWNED_BY", "Billing Team"),
    ("notification-svc", "OWNED_BY", "Billing Team"),
    ("Asha (on call)", "ON_CALL_FOR", "Platform Ops"), ("Ravi (on call)", "ON_CALL_FOR", "Billing Team"),
    ("tracking-api", "RAISES", "ERR-4012"), ("tracking-api", "RAISES", "ERR-5003"),
    ("ERR-4012", "HANDLED_BY", "RB-12"), ("ERR-5003", "HANDLED_BY", "RB-12"),
    ("billing-db", "DOCUMENTED_IN", "RB-31"),
]

G = nx.MultiDiGraph()                     # directed, and two nodes may have several relationships
for name, kind in NODES.items():
    G.add_node(name, type=kind)
for src, rel, dst in EDGES:
    G.add_edge(src, dst, rel=rel)


def by_rel(rel):
    """A view of the graph with only one relationship type."""
    return nx.DiGraph([(u, v) for u, v, d in G.edges(data=True) if d["rel"] == rel])


def show(title, cypher, result):
    print(f"\n{title}\n  Cypher: {cypher}\n  Result: {result}")


def main():
    print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} relationships, "
          f"{len(set(NODES.values()))} node types")
    deps = by_rel("DEPENDS_ON")

    # Q1: direct neighbours (1 hop)
    show("Q1. What does tracking-api depend on directly?",
         "MATCH (:Service {name:'tracking-api'})-[:DEPENDS_ON]->(d) RETURN d.name",
         sorted(deps.successors("tracking-api")))

    # Q2: transitive dependencies (any number of hops)
    show("Q2. Everything customer-portal needs, at any depth",
         "MATCH (:Service {name:'customer-portal'})-[:DEPENDS_ON*]->(d) RETURN DISTINCT d.name",
         sorted(nx.descendants(deps, "customer-portal")))

    # Q3: blast radius - reverse traversal, then who to page
    impacted = sorted(nx.ancestors(deps, "tracking-db"))
    teams = sorted({v for s in impacted + ["tracking-db"] for _, v, d in G.out_edges(s, data=True) if d["rel"] == "OWNED_BY"})
    people = sorted({u for t in teams for u, _, d in G.in_edges(t, data=True) if d["rel"] == "ON_CALL_FOR"})
    show("Q3. Blast radius: if tracking-db fails, what breaks and who is paged?",
         "MATCH (s)-[:DEPENDS_ON*]->(:Database {name:'tracking-db'}) MATCH (s)-[:OWNED_BY]->(t)<-[:ON_CALL_FOR]-(p) "
         "RETURN collect(DISTINCT s.name), collect(DISTINCT t.name), collect(DISTINCT p.name)",
         {"impacted services": impacted, "owning teams": teams, "page": people})

    # Q4: shortest path, with the relationship on every hop
    path = nx.shortest_path(G.to_undirected(as_view=True), "customer-portal", "RB-12")
    hops = []
    for a, b in zip(path, path[1:]):
        rel = G.get_edge_data(a, b) or G.get_edge_data(b, a)
        arrow = "->" if G.has_edge(a, b) else "<-"
        hops.append(f"{a} -{list(rel.values())[0]['rel']}{arrow} {b}" if arrow == "->" else
                    f"{a} <-{list(rel.values())[0]['rel']}- {b}")
    show("Q4. How is customer-portal connected to runbook RB-12?",
         "MATCH p = shortestPath((:Service {name:'customer-portal'})-[*]-(:Runbook {name:'RB-12'})) RETURN p",
         " | ".join(hops))

    # Q5: multi-hop question across several relationship types
    service = next(u for u, v, d in G.edges(data=True) if v == "ERR-5003" and d["rel"] == "RAISES")
    runbook = next(v for _, v, d in G.out_edges("ERR-5003", data=True) if d["rel"] == "HANDLED_BY")
    team = next(v for _, v, d in G.out_edges(service, data=True) if d["rel"] == "OWNED_BY")
    oncall = [u for u, _, d in G.in_edges(team, data=True) if d["rel"] == "ON_CALL_FOR"]
    show("Q5. Logs show ERR-5003: which service, which runbook, who is on call?",
         "MATCH (s)-[:RAISES]->(:ErrorCode {name:'ERR-5003'})-[:HANDLED_BY]->(r), (s)-[:OWNED_BY]->(t)<-[:ON_CALL_FOR]-(p) "
         "RETURN s.name, r.name, p.name",
         {"service": service, "runbook": runbook, "team": team, "on call": oncall})

    # Q6: cycles in the dependency graph (a design smell: startup order, cascading failures)
    show("Q6. Are there dependency cycles?",
         "MATCH p = (s)-[:DEPENDS_ON*]->(s) RETURN DISTINCT [n IN nodes(p) | n.name]",
         [c for c in nx.simple_cycles(deps)])

    # Q7: single points of failure - what the most things depend on, and shared hosts
    fan_in = sorted(((len(nx.ancestors(deps, n)), n) for n in deps.nodes), reverse=True)[:3]
    hosts = by_rel("RUNS_ON")
    shared = {h: sorted(hosts.predecessors(h)) for h in hosts.nodes if NODES[h] in ("Cluster", "Host")}
    show("Q7. Single points of failure",
         "MATCH (s)-[:DEPENDS_ON*]->(d) RETURN d.name, count(DISTINCT s) AS dependents ORDER BY dependents DESC",
         {"most depended-on (dependents, node)": fan_in, "what each host runs": shared})

    if "--draw" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        colors = {"Service": "#1F639B", "Database": "#0F7B7B", "ExternalFeed": "#B26A00", "Cluster": "#6B7280",
                  "Host": "#6B7280", "Team": "#2E7D4F", "Person": "#2E7D4F", "ErrorCode": "#B42318", "Runbook": "#7A4FB0"}
        pos = {                                               # layered layout: who -> owns -> needs -> runs on
            "Asha (on call)": (0, 3.4), "Ravi (on call)": (0, 0.8),
            "Platform Ops": (1.4, 3.4), "Billing Team": (1.4, 0.8),
            "customer-portal": (2.9, 2.2),
            "tracking-api": (4.4, 3.6), "billing-api": (4.4, 1.6), "notification-svc": (4.4, -0.2),
            "carrier-feed": (6.0, 4.6), "tracking-db": (6.0, 2.6), "billing-db": (6.0, 0.6),
            "k8s-prod-1": (7.6, 3.0), "db-host-7": (7.6, 0.6),
            "ERR-4012": (3.7, 5.3), "ERR-5003": (5.1, 5.3), "RB-12": (4.4, 6.6), "RB-31": (7.6, -0.6),
        }
        fig, ax = plt.subplots(figsize=(15, 9))
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#9CA3AF", arrows=True, arrowsize=14,
                               node_size=700, connectionstyle="arc3,rad=0.06")
        nx.draw_networkx_edge_labels(G, pos, ax=ax, font_size=7, font_color="#4B5563",
                                     edge_labels={(u, v): d["rel"] for u, v, d in G.edges(data=True)},
                                     bbox={"boxstyle": "round,pad=0.1", "fc": "white", "ec": "none", "alpha": 0.8})
        nx.draw_networkx_nodes(G, pos, ax=ax, node_size=700, node_color=[colors[NODES[n]] for n in G.nodes])
        for n, (x, y) in pos.items():                         # labels beside the nodes, never clipped
            ax.annotate(n, (x, y), xytext=(0, -18), textcoords="offset points", ha="center", va="top",
                        fontsize=10, fontweight="bold", color="#111827")
        for kind, color in colors.items():
            ax.scatter([], [], c=color, s=120, label=kind)
        ax.legend(loc="upper left", frameon=False, fontsize=10, title="Node type")
        ax.set_title("IT estate as a graph: what depends on what, who owns it, how to fix it", fontsize=13)
        ax.margins(0.08)
        plt.axis("off")
        plt.tight_layout()
        plt.savefig("asset_graph.png", dpi=130)
        print("\nSaved asset_graph.png")


if __name__ == "__main__":
    main()
