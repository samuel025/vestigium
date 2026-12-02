import pathlib, pytest
from vestigium import ledger
from vestigium.engine import open_graph, load_case, run_checks
from vestigium.generator import demo_cases

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _store(tmp_path):
    c = next(c for c in demo_cases() if c["id"] == "prop-014")
    p = str(tmp_path / "s.rl"); db = open_graph(p); load_case(db, dict(nodes=c["nodes"], rels=c["rels"])); return c, p, db


def test_investigations_findings_and_proof_are_stored_in_the_graph(tmp_path):
    c, p, db = _store(tmp_path)
    for d in ("2019-05-01", "2019-05-04"):
        ledger.investigate(db, c["asset"], d, pack=c["pack"])
    h = ledger.history(db)
    assert [x["verdict"] for x in h] == ["clean", "defective"]                      # the register window, kept as history
    assert h[1]["findings"] == ["PROP-AUTH @ T5"]
    proof = db.execute("MATCH (:Finding {rule:'PROP-AUTH'})-[:PROVED_BY]->(p:Passage) RETURN p.id AS id ORDER BY id").data()
    assert [r["id"] for r in proof] == ["P5", "PAU"]                                # exactly the two proving records
    ledger.investigate(db, c["asset"], c["as_of"], pack=c["pack"])                  # today, the later sales exist
    later = db.execute("MATCH (:Finding)-[:AFFECTS]->(t:Transfer) RETURN count(DISTINCT t) AS n").data()[0]["n"]
    assert later == 7                                                               # the seven later sales


def test_a_review_survives_closing_and_reopening_the_store(tmp_path):
    c, p, db = _store(tmp_path)
    ledger.investigate(db, c["asset"], c["as_of"], pack=c["pack"])
    ledger.review(db, "PROP-AUTH", "T5", "confirmed", "checked the register", "A. Reviewer"); db.close()
    db = open_graph(p)
    assert [(r["finding"], r["decision"], r["by"]) for r in ledger.reviews(db)] == [("A1|PROP-AUTH|T5", "confirmed", "A. Reviewer")]
    ledger.investigate(db, c["asset"], c["as_of"], pack=c["pack"])                  # investigated again later: the decision still applies
    n = db.execute("MATCH (:Review)-[:ABOUT]->(f:Finding) RETURN count(f) AS n").data()[0]["n"]
    assert n == 1
    ledger.review(db, "PROP-AUTH", "T5", "dismissed", "x", "B")                      # a new decision attaches to both recorded findings
    assert db.execute("MATCH (:Review)-[:ABOUT]->(f:Finding) RETURN count(f) AS n").data()[0]["n"] == 3


def test_bad_reviews_are_refused(tmp_path):
    c, p, db = _store(tmp_path)
    with pytest.raises(ValueError): ledger.review(db, "PROP-AUTH", "T5", "maybe")
    with pytest.raises(LookupError): ledger.review(db, "PROP-AUTH", "T5", "confirmed")      # nothing recorded yet


def test_the_committed_stores_carry_their_ledger():
    db = open_graph(str(ROOT / "vestigium.rl"))
    assert [x["verdict"] for x in ledger.history(db)] == ["clean", "defective", "defective"]
    db.close()
    db = open_graph(str(ROOT / "vestigium_real.rl"))
    assert db.execute("MATCH (i:Investigation) RETURN count(i) AS n").data()[0]["n"] == 74
    db.close()
