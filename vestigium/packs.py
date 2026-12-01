"""Rule packs: a jurisdiction's rules as plain Cypher in a TOML file, with no Python to write.

A pack extends a built-in pack ("property" or "vehicle"), may switch off built-in rules that do not apply where it is
used, and adds its own rules. Each rule is an id, a kind, a sentence and one Cypher query. The engine runs them exactly
like the built-in rules, so every custom finding gets the same verdict, proof trail and "later sales affected".

    uv run python -m vestigium.packs check packs/example-state.toml     # validate and try it on every demo case
    uv run python -m vestigium.cli prop-014 --rules packs/example-state.toml

The contract a rule's Cypher must meet (checked when the pack loads):
  * parameters: $asset (the asset id), $as_of (legally true on), $known (what the register showed on that date);
  * it returns one row per problem, with the columns  transfer, detail, evidence  (and  missing  for a "gap" rule);
  * it only reads. Every rule is test-run on a store opened with Relate's read_only=True, so a write is refused by
    Relate itself, not by a keyword filter.

The built-in rules (vestigium/rules.py) are never modified: a pack is registered next to them under its own name.
"""
import argparse, pathlib, re, tomllib
from .engine import PACKS

KINDS = {"defect", "gap"}
BASE = {}            # custom pack name -> the built-in pack it extends
ID = re.compile(r"^[A-Z][A-Z0-9-]{2,40}$")


class PackError(ValueError):
    pass


def load(path):
    """Parse and validate a pack file, then register it. Returns the pack's name (use it as run_checks(..., pack=name))."""
    path = pathlib.Path(path)
    try:
        spec = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        raise PackError(f"{path.name}: not valid TOML ({e})")
    name, base = spec.get("name"), spec.get("extends")
    if not name or not re.match(r"^[a-z0-9-]+$", name):
        raise PackError(f"{path.name}: 'name' must be lower-case letters, digits and dashes")
    if name in ("property", "vehicle"):
        raise PackError(f"{path.name}: '{name}' is a built-in pack; give yours its own name")
    if base not in ("property", "vehicle"):
        raise PackError(f"{path.name}: 'extends' must be \"property\" or \"vehicle\"")
    rules = dict(PACKS[base])
    for rid in spec.get("disable", []):
        if rid not in rules:
            raise PackError(f"{path.name}: cannot disable {rid}: no such rule in the {base} pack")
        del rules[rid]
    for r in spec.get("rule", []):
        rid = r.get("id", "")
        if not ID.match(rid):
            raise PackError(f"{path.name}: rule id {rid!r} must be upper-case letters, digits and dashes, e.g. EX-LATE-RECORDING")
        if rid in rules or rid in PACKS[base]:
            raise PackError(f"{path.name}: {rid} clashes with an existing rule; disable the built-in one and use a new id")
        if r.get("kind") not in KINDS:
            raise PackError(f"{path.name}: {rid}: kind must be \"defect\" (proves a sale invalid) or \"gap\" (a record is missing)")
        if not r.get("text") or not r.get("cypher"):
            raise PackError(f"{path.name}: {rid}: needs 'text' (one sentence) and 'cypher'")
        rules[rid] = dict(kind=r["kind"], text=r["text"], fix_type=r.get("fix_type"), cypher=r["cypher"], source=path.name)
    custom = {k: v for k, v in rules.items() if v.get("source") == path.name}
    _dry_run(path.name, base, custom)
    PACKS[name] = rules; BASE[name] = base
    return name


def _dry_run(fname, base, custom):
    """Run every custom rule on a real case held in a read-only Relate store: syntax errors, writes and missing
    columns are caught here, when the pack loads, not halfway through an investigation."""
    import relate, shutil, tempfile, os
    from .engine import load_case
    from .generator import demo_cases
    case = next(c for c in demo_cases() if c["domain"] == base)
    d = tempfile.mkdtemp(prefix="vestigium-pack-")
    try:
        p = os.path.join(d, "case.rl")
        w = relate.connect(p); load_case(w, case); w.close()
        ro = relate.connect(p, read_only=True)
        try:
            params = {"asset": case["asset"], "as_of": case["as_of"], "known": case["as_of"]}
            for rid, r in custom.items():
                try:
                    res = ro.execute(r["cypher"], params)
                    cols = set(res.columns) if hasattr(res, "columns") else None
                    rows = res.data()
                except Exception as e:
                    msg = str(e)
                    if "ReadOnly" in msg or "read_only" in msg or "WriteOn" in msg:
                        raise PackError(f"{fname}: {rid} tries to write to the graph; rules may only read")
                    raise PackError(f"{fname}: {rid}: the Cypher does not run on Relate: {msg[:200]}")
                cols = cols or (set(rows[0]) if rows else None)
                need = {"transfer", "detail", "evidence"} | ({"missing"} if r["kind"] == "gap" else set())
                if cols is not None and not need <= cols:
                    raise PackError(f"{fname}: {rid} must return the columns {', '.join(sorted(need))} (it returns {', '.join(sorted(cols))})")
        finally:
            ro.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check(path):
    """Load a pack and show, for every demo case of its kind, where its verdict differs from the built-in pack."""
    from .generator import demo_cases
    from .engine import run_checks
    from .whatif import build
    name = load(path)
    base = BASE[name]
    custom = [k for k, v in PACKS[name].items() if v.get("source")]
    off = sorted(set(PACKS[base]) - set(PACKS[name]))
    print(f"pack '{name}' (extends {base}): {len(PACKS[name])} rules, {len(custom)} added ({', '.join(custom)})" + (f", {len(off)} switched off ({', '.join(off)})" if off else ""))
    from collections import Counter
    changed, fires = [], Counter()
    cases = [c for c in demo_cases() if c["domain"] == base]
    for c in cases:
        db = build(c)
        a = run_checks(db, c["asset"], c["as_of"], pack=base)
        b = run_checks(db, c["asset"], c["as_of"], pack=name)
        fired = [f for f in b["findings"] + b["missing"] if f["rule"] in custom]
        fires.update({f["rule"] for f in fired})
        if a["verdict"] != b["verdict"]:
            changed.append(c["id"])
            print(f"  {c['id']:10} {a['verdict']:>9} -> {b['verdict']:<12} {fired[0]['rule']} @ {fired[0]['transfer']}: {fired[0]['detail']}" if fired else
                  f"  {c['id']:10} {a['verdict']:>9} -> {b['verdict']:<12} (a switched-off rule no longer fires)")
    for r in custom:
        print(f"{r}: fires in {fires[r]} of {len(cases)} cases")
    print(f"{len(changed)} of {len(cases)} {base} cases get a different verdict under '{name}'.")
    return dict(name=name, changed=changed, fires=dict(fires), cases=len(cases))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["check"]); ap.add_argument("path"); a = ap.parse_args()
    try:
        check(a.path)
    except PackError as e:
        raise SystemExit(f"pack rejected: {e}")
