"""The investigation ledger: verdicts, findings and human review decisions kept IN the Relate graph.

Every investigation is written next to the records it is about, so the .rl file is the whole case file, not just a test
fixture, and "every finding ever raised on this lot" is a Cypher query:

    (:Investigation {seq, as_of, known, verdict, ran_at}) -[:OF]-> (:Asset)
    (:Investigation) -[:FOUND]-> (:Finding {rule, kind, transfer, detail, missing, key})
    (:Finding) -[:ON]-> (:Transfer)            the sale the rule flagged
    (:Finding) -[:PROVED_BY]-> (:Passage)      the exact records that prove it
    (:Finding) -[:AFFECTS]-> (:Transfer)       every later sale that rests on the flagged one
    (:Review {decision, note, by, at}) -[:ABOUT]-> (:Finding)    a person's decision, kept between sessions

It only ADDS to the graph. The rules and the engine (the frozen files) are untouched; this module just writes down what
the engine said.

    uv run python -m vestigium.ledger record                  # investigate the store's asset as of today's records, save it
    uv run python -m vestigium.ledger history                 # every past investigation and finding on it
    uv run python -m vestigium.ledger review PROP-AUTH T5 confirmed "checked the register" --by "A. Reviewer"
    uv run python -m vestigium.ledger reviews                 # the decisions people recorded
    uv run python -m vestigium.ledger history --path vestigium_real.rl     # works on any store
"""
import argparse, datetime, pathlib, sys
from .engine import open_graph, run_checks

ROOT = pathlib.Path(__file__).resolve().parent.parent
DECISIONS = ("confirmed", "dismissed", "needs-more-records")


def _scalar(db, q, p=None, default=0):
    rows = db.execute(q, p or {}).data()
    return next(iter(rows[0].values())) if rows else default


def _props(d):
    return {k: v for k, v in d.items() if v is not None}


def record(db, asset, as_of, known, res, prefix="", pack="property"):
    """Write one investigation (the engine's result for `asset` as of `as_of`, as the register showed on `known`) into the graph.
    `prefix` is the id prefix of the graph's records (the multi-lot real store prefixes every id with its lot). Returns the investigation id."""
    seq = _scalar(db, "MATCH (i:Investigation)-[:OF]->(:Asset {id:$a}) RETURN count(i) AS n", {"a": asset}) + 1
    iid = f"INV:{asset}#{seq}"
    p = _props(dict(id=iid, seq=seq, verdict=res["verdict"], pack=pack, ran_at=datetime.datetime.now().isoformat(timespec="seconds"),
                    n_findings=len(res["findings"]), n_missing=len(res["missing"])))
    db.execute("CREATE (:Investigation {id:$id, seq:$seq, verdict:$verdict, pack:$pack, ran_at:$ran_at, n_findings:$n_findings, n_missing:$n_missing, as_of: date($as_of), known: date($known)})",
               {**p, "as_of": as_of, "known": known})
    db.execute("MATCH (i:Investigation {id:$i}), (a:Asset {id:$a}) CREATE (i)-[:OF]->(a)", {"i": iid, "a": asset})
    down = {}
    for d in res.get("downstream", []):
        for src in d["depends_on"]: down.setdefault(src, []).append(d["transfer"])
    for n, f in enumerate(res["findings"] + res["missing"], 1):
        fid = f"{iid}/F{n}"
        kind = "gap" if f in res["missing"] else "defect"
        db.execute("CREATE (:Finding {id:$id, rule:$rule, kind:$kind, transfer:$t, key:$key, detail:$detail, missing:$missing})",
                   dict(id=fid, rule=f["rule"], kind=kind, t=f["transfer"], key=f"{asset}|{f['rule']}|{f['transfer']}", detail=f.get("detail"), missing=f.get("missing")))
        db.execute("MATCH (i:Investigation {id:$i}), (f:Finding {id:$f}) CREATE (i)-[:FOUND]->(f)", {"i": iid, "f": fid})
        if f["transfer"] != "-":
            db.execute("MATCH (f:Finding {id:$f}), (t:Transfer {id:$t}) CREATE (f)-[:ON]->(t)", {"f": fid, "t": prefix + f["transfer"]})
        for pid in f.get("evidence", []):
            db.execute("MATCH (f:Finding {id:$f}), (p:Passage {id:$p}) CREATE (f)-[:PROVED_BY]->(p)", {"f": fid, "p": prefix + pid})
        for later in down.get(f["transfer"], []):
            db.execute("MATCH (f:Finding {id:$f}), (t:Transfer {id:$t}) CREATE (f)-[:AFFECTS]->(t)", {"f": fid, "t": prefix + later})
    return iid


def investigate(db, asset, as_of, known=None, prefix="", pack="property"):
    """Run the engine, then keep the answer."""
    res = run_checks(db, prefix + asset, as_of, known=known, pack=pack)
    return record(db, prefix + asset, as_of, known or as_of, res, prefix, pack), res


def review(db, rule, transfer, decision, note="", by="reviewer", asset=None):
    """A person's decision about a finding. It attaches to every recorded finding with the same asset, rule and sale, so it
    is still there when the lot is investigated again next month."""
    if decision not in DECISIONS: raise ValueError(f"decision must be one of {', '.join(DECISIONS)}")
    asset = asset or db.execute("MATCH (a:Asset) RETURN a.id AS id LIMIT 1").data()[0]["id"]
    key = f"{asset}|{rule}|{transfer}"
    fs = db.execute("MATCH (f:Finding {key:$k}) RETURN f.id AS id", {"k": key}).data()
    if not fs: raise LookupError(f"no recorded finding {rule} at {transfer} on {asset}; run `record` first")
    rid = f"REV:{_scalar(db, 'MATCH (r:Review) RETURN count(r) AS n') + 1}"
    db.execute("CREATE (:Review {id:$id, decision:$d, note:$n, by:$by, at:$at, key:$k})",
               dict(id=rid, d=decision, n=note, by=by, at=datetime.datetime.now().isoformat(timespec="seconds"), k=key))
    for f in fs:
        db.execute("MATCH (r:Review {id:$r}), (f:Finding {id:$f}) CREATE (r)-[:ABOUT]->(f)", {"r": rid, "f": f["id"]})
    return rid


HISTORY = """
MATCH (i:Investigation)-[:OF]->(a:Asset)
WHERE $asset IS NULL OR a.id = $asset
OPTIONAL MATCH (i)-[:FOUND]->(f:Finding)
RETURN a.id AS asset, i.seq AS run, toString(i.as_of) AS as_of, toString(i.known) AS known, i.verdict AS verdict,
       [x IN collect(f.rule + ' @ ' + f.transfer) WHERE x IS NOT NULL] AS findings
ORDER BY a.id, i.seq
"""
FINDING_TRAIL = """
MATCH (f:Finding {key:$key})
OPTIONAL MATCH (f)-[:PROVED_BY]->(p:Passage)
OPTIONAL MATCH (f)-[:AFFECTS]->(t:Transfer)
RETURN f.id AS finding, f.detail AS detail, collect(DISTINCT p.id) AS proved_by, collect(DISTINCT t.id) AS later_sales_affected
"""
REVIEWS = """
MATCH (r:Review)-[:ABOUT]->(f:Finding)
RETURN DISTINCT r.id AS review, r.key AS finding, r.decision AS decision, r.by AS by, r.at AS at, r.note AS note ORDER BY r.id
"""


def history(db, asset=None):
    return db.execute(HISTORY, {"asset": asset}).data()


def reviews(db):
    return db.execute(REVIEWS).data()


def _store(args):
    return pathlib.Path(args.path) if args.path else ROOT / "vestigium.rl"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["record", "history", "review", "reviews"]); ap.add_argument("rest", nargs="*")
    ap.add_argument("--path"); ap.add_argument("--as-of"); ap.add_argument("--known"); ap.add_argument("--by", default="reviewer")
    a = ap.parse_args(); db = open_graph(str(_store(a)))
    try:
        if a.cmd == "record":
            asset = db.execute("MATCH (a:Asset) RETURN a.id AS id LIMIT 1").data()[0]["id"]
            as_of = a.as_of or str(db.execute("MATCH (t:Transfer) RETURN max(t.recorded) AS d").data()[0]["d"])
            iid, res = investigate(db, asset, as_of, a.known)
            print(f"{iid}: {res['verdict']} as of {as_of}: " + ", ".join(f"{f['rule']}@{f['transfer']}" for f in res["findings"] + res["missing"]))
        elif a.cmd == "history":
            for h in history(db): print(f"  {h['asset']} run {h['run']}: as of {h['as_of']} (register shown {h['known']}) -> {h['verdict']:12} {', '.join(h['findings']) or '-'}")
        elif a.cmd == "review":
            if len(a.rest) < 3: sys.exit("usage: review RULE TRANSFER DECISION [NOTE]")
            rule, t, d, *note = a.rest
            print(review(db, rule, t, d, " ".join(note), a.by), "saved")
        else:
            for r in reviews(db): print(f"  {r['review']} {r['finding']}: {r['decision']} by {r['by']} ({r['at']}) {r['note'] or ''}")
    finally:
        db.close()
