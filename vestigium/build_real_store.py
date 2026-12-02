"""Build a second persistent store from REAL public deeds: ./vestigium_real.rl.

74 anonymised lots (NYC ACRIS and Philadelphia) in one Relate file, one graph per lot side by side (ids are prefixed with the lot id),
each lot's investigation kept in the graph (vestigium/ledger.py).
Inspect it:  uv run python -m vestigium.inspect_store --real
"""
import json, pathlib
from .engine import open_graph, load_case, run_checks

ROOT = pathlib.Path(__file__).resolve().parent.parent


def lots():
    t = (ROOT / "demo" / "real.js").read_text()
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


def prefixed(c):
    p = c["id"] + ":"
    nodes = [(n["label"], {k: v for k, v in n.items() if k != "label"} | {"id": p + n["id"]}) for n in c["nodes"]]
    rels = [(p + r[0], r[1], p + r[2]) for r in c["rels"]]
    return dict(nodes=nodes, rels=rels), p + c["asset"]


def main():
    store = ROOT / "vestigium_real.rl"
    if store.exists(): store.unlink()
    for extra in ROOT.glob("vestigium_real.rl.*"): extra.unlink()
    db = open_graph(str(store)); L = lots(); assets = {}
    for c in L:
        g, a = prefixed(c); load_case(db, g); assets[c["id"]] = a
    db.commit() if hasattr(db, "commit") else None; db.close()
    db = open_graph(str(store)); same = 0
    from .ledger import investigate
    for c in L:
        iid, r = investigate(db, c["asset"], c["as_of"], prefix=c["id"] + ":")      # the verdict is kept in the graph, next to the deeds
        same += r["verdict"] == c["result"]["verdict"]
    db.close()
    print(f"store {store.name}: {len(L)} real lots; the rules give the same verdict as in the app on {same} of {len(L)}")


if __name__ == "__main__":
    main()
