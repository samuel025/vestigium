from .engine import open_graph, load_case, run_checks


def build(case, extra=None):
    db = open_graph()
    load_case(db, dict(nodes=case["nodes"] + (extra or {}).get("nodes", []), rels=case["rels"] + (extra or {}).get("rels", [])))
    for nid, prop, val in (extra or {}).get("set", []):
        db.execute(f"MATCH (n {{id:$i}}) SET n.{prop} = $v", {"i": nid, "v": val})
    return db


def _apply(db, extra):
    for label, props in extra.get("nodes", []):
        DATES = {"effective", "recorded", "valid_from", "valid_to", "died", "died_recorded"}
        sets = ", ".join(f"{k}: date(${k})" if k in DATES and v else f"{k}: ${k}" for k, v in props.items())
        db.execute(f"CREATE (:{label} {{{sets}}})", props)
    for a, typ, b in extra.get("rels", []):
        db.execute(f"MATCH (a {{id:$a}}), (b {{id:$b}}) CREATE (a)-[:{typ}]->(b)", {"a": a, "b": b})
    for nid, prop, val in extra.get("set", []):
        db.execute(f"MATCH (n {{id:$i}}) SET n.{prop} = $v", {"i": nid, "v": val})


def _size(db):
    return (db.execute("MATCH (n) RETURN count(n) AS n").data()[0]["n"], db.execute("MATCH ()-[r]->() RETURN count(r) AS n").data()[0]["n"])


def would_fix(case, fix, as_of=None, pack=None):
    """Rehearse a hypothetical record inside a Relate TRANSACTION: open it, add the record, rerun every rule, roll it back.
    The graph is checked to be exactly as it was afterwards. (If transactions are unavailable the old way is the fallback:
    rerun on a throwaway copy of the graph.) Returns the verdict with the hypothetical record in place, plus
    before_verdict and rolled_back."""
    pack, as_of = pack or case.get("pack", "property"), as_of or case["as_of"]
    try:
        db = build(case)
        before_size, before = _size(db), run_checks(db, case["asset"], as_of, pack=pack)
        db.autocommit = False
        try:
            _apply(db, fix)
            after = run_checks(db, case["asset"], as_of, pack=pack)
        finally:
            db.rollback(); db.autocommit = True
        restored = _size(db) == before_size and run_checks(db, case["asset"], as_of, pack=pack)["verdict"] == before["verdict"]
        if restored:
            return dict(after, before_verdict=before["verdict"], rolled_back=True)
    except Exception:
        pass
    after = run_checks(build(case, fix), case["asset"], as_of, pack=pack)          # fallback: a throwaway copy
    return dict(after, before_verdict=None, rolled_back=False)
