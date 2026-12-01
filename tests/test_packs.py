"""Rule packs: a jurisdiction's rules as Cypher in a TOML file, validated on a read-only Relate store."""
import pytest
from vestigium.packs import load, PackError, BASE
from vestigium.engine import run_checks, PACKS
from vestigium.generator import demo_cases
from vestigium.whatif import build

CASES = {c["id"]: c for c in demo_cases()}


def write(tmp_path, body, name="t.toml"):
    p = tmp_path / name; p.write_text(body); return p


def test_example_pack_adds_rules_without_touching_the_builtins():
    before = dict(PACKS["property"])
    name = load("packs/example-state.toml")
    assert PACKS["property"] == before and BASE[name] == "property"
    assert {"EX-LATE-RECORDING", "EX-AGENT-AFFIDAVIT"} <= set(PACKS[name]) and set(before) <= set(PACKS[name])


def test_custom_defect_changes_the_verdict_with_proof_and_downstream():
    name = load("packs/example-state.toml")
    c = CASES["hard-008"]; db = build(c)
    assert run_checks(db, c["asset"], c["as_of"])["verdict"] == "clean"
    r = run_checks(db, c["asset"], c["as_of"], pack=name)
    f = next(x for x in r["findings"] if x["rule"] == "EX-LATE-RECORDING")
    assert r["verdict"] == "defective" and f["transfer"] == "T4" and f["evidence"]
    assert {d["transfer"] for d in r["downstream"]} == {"T5", "T6", "T7"}


def test_custom_gap_names_the_missing_record():
    name = load("packs/example-state.toml")
    c = CASES["auth-001"]; db = build(c)
    r = run_checks(db, c["asset"], c["as_of"], pack=name)
    assert r["verdict"] == "inconclusive" and "affidavit" in r["missing"][0]["missing"]


RULE = '''name = "x-state"
extends = "property"
{extra}
[[rule]]
id = "{rid}"
kind = "{kind}"
text = "t"
cypher = """{cypher}"""
'''
OK = "MATCH (t:Transfer)-[:MOVES]->(:Asset {id:$asset}) WHERE t.recorded > t.effective + duration('P999D') RETURN t.id AS transfer, 'x' AS detail, [] AS evidence"


@pytest.mark.parametrize("rid,kind,cypher,extra,msg", [
    ("X-WRITE", "defect", "MATCH (t:Transfer) SET t.recorded = date('2000-01-01') RETURN t.id AS transfer, 'x' AS detail, [] AS evidence", "", "write"),
    ("X-BAD", "defect", "MATCH (t:Transfer RETURN t", "", "does not run"),
    ("X-COLS", "defect", "MATCH (t:Transfer)-[:MOVES]->(:Asset {id:$asset}) RETURN t.id AS id", "", "columns"),
    ("PROP-CHAIN", "defect", OK, "", "clashes"),
    ("X-KIND", "warning", OK, "", "kind"),
    ("lower", "defect", OK, "", "upper-case"),
    ("X-OK", "defect", OK, 'disable = ["NOPE"]', "disable"),
])
def test_bad_packs_are_rejected(tmp_path, rid, kind, cypher, extra, msg):
    with pytest.raises(PackError, match=msg):
        load(write(tmp_path, RULE.format(rid=rid, kind=kind, cypher=cypher, extra=extra)))


def test_disable_switches_a_builtin_rule_off(tmp_path):
    name = load(write(tmp_path, RULE.format(rid="X-OK", kind="defect", cypher=OK, extra='disable = ["PROP-DEATH"]')))
    assert "PROP-DEATH" not in PACKS[name] and "PROP-DEATH" in PACKS["property"]
