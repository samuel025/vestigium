import argparse, json
from .generator import property_cases, demo_cases
from .engine import run_checks
from .whatif import build, would_fix


def main():
    ap = argparse.ArgumentParser(prog="vestigium")
    ap.add_argument("case", help="case id, e.g. prop-014")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rules", help="a rule pack for your jurisdiction, e.g. packs/example-state.toml")
    a = ap.parse_args()
    c = next((x for x in property_cases(a.seed) if x["id"] == a.case), None) or next(x for x in demo_cases() if x["id"] == a.case)
    pack = c.get("domain", "property")
    if a.rules:
        from .packs import load, BASE
        pack = load(a.rules)
        if BASE[pack] != c.get("domain", "property"):
            raise SystemExit(f"{a.rules} extends the {BASE[pack]} rules, but {c['id']} is a {c.get('domain')} case")
    db = build(c)
    r = run_checks(db, c["asset"], c["as_of"], pack=pack)
    print(f"{c['id']}  rules: {pack}  verdict: {r['verdict'].upper()}  (answer key under the built-in rules: {c['label']})")
    for f in r["findings"] + r["missing"]:
        print(f"  {f['rule']} @ {f['transfer']}: {f['detail']}  evidence={f['evidence']}" + (f"\n    missing: {f['missing']}" if f.get("missing") else ""))
    if r["downstream"]:
        print(f"  later sales resting on it: {', '.join(d['transfer'] for d in r['downstream'])}")
    if c["key"]["fix"]:
        print(f"  what would fix it: {c['key']['fix']['describe']} -> {would_fix(c, c['key']['fix'])['verdict']}")
    dates = sorted({p["recorded"] for l, p in c["nodes"] if l == "Transfer"} | {c["as_of"]})
    print("  verdict timeline:", " ".join(f"{d}:{run_checks(db, c['asset'], c['as_of'], known=d, pack=pack)['verdict']}" for d in dates))

if __name__ == "__main__":
    main()
