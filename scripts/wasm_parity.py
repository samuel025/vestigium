"""Export every benchmark case with the Python engine's answer, for scripts/wasm_parity.mjs to replay on Relate WebAssembly.

    uv run python scripts/wasm_parity.py && node scripts/wasm_parity.mjs       # -> identical to the Python engine: 138/138
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from vestigium.engine import PACKS, DOWNSTREAM, run_checks
from vestigium.generator import all_cases, authority_cases, hard_cases
from vestigium.whatif import build

rules = {k: {i: dict(kind=r["kind"], cypher=r["cypher"]) for i, r in v.items()} for k, v in PACKS.items() if k in ("property", "vehicle")}
cases = []
for c in all_cases() + authority_cases() + hard_cases():
    pk = c.get("pack", "property"); r = run_checks(build(c), c["asset"], c["as_of"], pack=pk)
    cases.append(dict(id=c["id"], pack=pk, asset=c["asset"], as_of=c["as_of"], nodes=c["nodes"], rels=c["rels"], verdict=r["verdict"],
                      findings=sorted([f["rule"], f["transfer"]] for f in r["findings"]), missing=sorted([f["rule"], f["transfer"]] for f in r["missing"])))
out = pathlib.Path(__file__).resolve().parent / "wasm_parity.json"
out.write_text(json.dumps(dict(rules=rules, cases=cases)))
print(len(cases), "cases ->", out.name)
