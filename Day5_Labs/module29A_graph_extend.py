"""Module 29A - YOUR TURN: add a new service to the IT-estate graph and write two new traversal queries.

Module 29 modelled services, databases, hosts, teams, people, error codes and runbooks with NetworkX.
The search team has just gone live. Extend the graph and ask new questions of it:

  TODO 1  add_search_service(G): nodes search-api (Service) and search-index (Database);
          edges customer-portal -DEPENDS_ON-> search-api -DEPENDS_ON-> search-index,
          search-api -RUNS_ON-> k8s-prod-1, search-index -RUNS_ON-> db-host-7,
          search-api and search-index -OWNED_BY-> Platform Ops
  TODO 2  impact_score(G, node): how many services break if node fails (ancestors over DEPENDS_ON
          that are of type Service)
  TODO 3  host_risk(G): for every Host/Cluster node, the number of services that break if it goes down -
          everything that RUNS_ON it, plus every service that depends on those, at any depth.
          Return {host: count}, sorted by count descending

Run:    python module29A_graph_extend.py          (extends Module 29's graph and prints the new answers)
Check:  python module29A_graph_extend.py --check  (offline)
"""
import sys

import networkx as nx

from module29_graph_traversal import EDGES, NODES


def build_graph():
    G = nx.MultiDiGraph()
    for name, kind in NODES.items():
        G.add_node(name, type=kind)
    for s, rel, d in EDGES:
        G.add_edge(s, d, rel=rel)
    return G


def deps_view(G):
    return nx.DiGraph([(u, v) for u, v, d in G.edges(data=True) if d["rel"] == "DEPENDS_ON"])


def add_search_service(G):
    # TODO 1: G.add_node(name, type=...) and G.add_edge(src, dst, rel=...) as described above
    raise NotImplementedError("TODO 1")   # <- replace this line with your code
    return G


def impact_score(G, node) -> int:
    # TODO 2
    raise NotImplementedError("TODO 2")   # <- replace this line with your code


def host_risk(G) -> dict:
    # TODO 3
    raise NotImplementedError("TODO 3")   # <- replace this line with your code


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
    print("Self-check (offline)\n")

    def t1():
        G = add_search_service(build_graph())
        if "search-api" not in G:
            raise NotImplementedError
        assert G.nodes["search-index"]["type"] == "Database"
        assert "search-index" in nx.descendants(deps_view(G), "customer-portal"), "portal -> search-api -> search-index"
        assert G.number_of_edges() == len(EDGES) + 6, "6 new relationships"
    _test(1, "search-api and search-index added with 6 relationships", t1)

    def t2():
        G = add_search_service(build_graph())
        assert impact_score(G, "tracking-db") == 4, f"tracking-db: 4 services, got {impact_score(G, 'tracking-db')}"
        assert impact_score(G, "search-index") == 2, "search-api + customer-portal"
        assert impact_score(G, "customer-portal") == 0
    _test(2, "impact_score counts broken services", t2)

    def t3():
        G = add_search_service(build_graph())
        r = host_risk(G)
        assert r == {"k8s-prod-1": 5, "db-host-7": 5}, f"got {r}"
    _test(3, "host_risk ranks hosts by services lost", t3)
    _summary()


def main():
    G = add_search_service(build_graph())
    print(f"Graph now: {G.number_of_nodes()} nodes, {G.number_of_edges()} relationships")
    for n in ["tracking-db", "billing-db", "search-index", "carrier-feed"]:
        print(f"  if {n:<13} fails -> {impact_score(G, n)} services break")
    print("Host risk:", host_risk(G))


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
