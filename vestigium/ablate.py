"""Ablations: switch one part of the design off and measure what breaks. Offline, deterministic, no LLM.

    uv run python -m vestigium.ablate        # -> results/ablations.json and a table

Cases: the 80-case benchmark, the 18 power-of-attorney cases and the 40-case hard tier (138 in all).
The built-in rules are never edited: each ablation runs the same engine on a copy of the rule set, or on a copy of the case.
"""
import copy, json, pathlib, time
from collections import defaultdict
from .engine import PACKS, open_graph, load_case, run_checks
from .generator import all_cases, authority_cases, hard_cases

ROOT = pathlib.Path(__file__).resolve().parent.parent
GROUPS = {
    "chain continuity (PROP-CHAIN, VEH-OWN)": ["PROP-CHAIN", "VEH-OWN"],
    "double sale (PROP-DUP)": ["PROP-DUP"],
    "liens (PROP-LIEN, VEH-LIEN)": ["PROP-LIEN", "VEH-LIEN"],
    "the six power-of-attorney rules (PROP-AUTH*)": ["PROP-AUTH", "PROP-AUTH-MISSING", "PROP-AUTH-PRINCIPAL", "PROP-AUTH-SCOPE", "PROP-AUTH-REVOKED", "PROP-AUTH-SIGNER"],
    "death (PROP-DEATH)": ["PROP-DEATH"],
    "dates (PROP-DATE, VEH-ODO, VEH-ODO-MISSING)": ["PROP-DATE", "VEH-ODO", "VEH-ODO-MISSING"],
    "salvage brand (VEH-BRAND)": ["VEH-BRAND"],
    "gaps (PROP-GAP, VEH-GAP)": ["PROP-GAP", "VEH-GAP"],
}


def run(case, pack=None, known=None, tweak=None):
    c = tweak(case) if tweak else case
    db = open_graph(); load_case(db, dict(nodes=c["nodes"], rels=c["rels"]))
    return run_checks(db, c["asset"], c["as_of"], known=known, pack=pack or c.get("pack", "property"))


def one_date(case):
    """The ablated design: a single date per fact. Every 'recorded' date collapses onto the date the event took effect."""
    c = copy.deepcopy(case)
    for lab, p in c["nodes"]:
        if "recorded" in p and p.get("effective"): p["recorded"] = p["effective"]
        if "died_recorded" in p and p.get("died"): p["died_recorded"] = p["died"]
    return c


def pct(n, d): return round(100 * n / d, 1) if d else None


def main():
    cases = all_cases() + authority_cases() + hard_cases()
    out = dict(cases=len(cases))
    t0 = time.perf_counter(); base = [run(c) for c in cases]; secs = time.perf_counter() - t0
    ok = lambda r, c: r["verdict"] == c["label"]
    out["full_engine"] = dict(correct=sum(ok(r, c) for r, c in zip(base, cases)), of=len(cases), ms_per_verdict=round(1000 * secs / len(cases), 1))
    defective = [(c, r) for c, r in zip(cases, base) if c["label"] == "defective"]
    inconc = [(c, r) for c, r in zip(cases, base) if c["label"] == "inconclusive"]

    # 1. leave one family of rules out
    rows = []
    for name, ids in GROUPS.items():
        PACKS["_abl_property"] = {k: v for k, v in PACKS["property"].items() if k not in ids}
        PACKS["_abl_vehicle"] = {k: v for k, v in PACKS["vehicle"].items() if k not in ids}
        bad = defaultdict(int)
        for c in cases:
            r = run(c, pack="_abl_" + c["domain"])
            if r["verdict"] != c["label"]:
                bad["wrong"] += 1
                if c["label"] in ("defective", "inconclusive") and r["verdict"] == "clean": bad["called_clean"] += 1
        rows.append(dict(removed=name, cases_now_wrong=bad["wrong"], problem_now_called_clean=bad["called_clean"]))
    for k in ("_abl_property", "_abl_vehicle"): PACKS.pop(k, None)
    out["rules_removed"] = rows

    # 2. no FOLLOWS walk: how many later owners would never be told they are affected
    aff = [len(r["downstream"]) for c, r in defective]
    out["no_follows_walk"] = dict(defective_cases=len(defective), cases_with_later_owners_affected=sum(a > 0 for a in aff),
                                  later_owners_never_reported=sum(aff), verdicts_changed=0)

    # 3. one date per fact
    ab = [run(c, tweak=one_date) for c in cases]
    out["one_date"] = dict(correct=sum(ok(r, c) for r, c in zip(ab, cases)), of=len(cases),
                           wrong=[c["id"] for r, c in zip(ab, cases) if not ok(r, c)])
    # the register window: for each defective case, a buyer checking the register on the day the broken sale was SIGNED
    win = same = 0
    for c, r in defective:
        t = next((f["transfer"] for f in r["findings"]), None)
        n = next((p for lab, p in c["nodes"] if lab == "Transfer" and p["id"] == t), None)
        if not n or n["recorded"] <= n["effective"]: continue
        d = n["effective"]; win += 1
        two = run(dict(c, as_of=d), known=d)["verdict"]
        one = run(dict(c, as_of=d), known=d, tweak=one_date)["verdict"]
        same += (two == "clean" and one != "clean")
    out["one_date"]["register_window"] = dict(defective_cases_with_a_window=win, register_said_clean_but_one_date_model_says_defective=same)

    # 4. read once instead of twice (recorded scan benchmark, poor-quality photos)
    sc = {}
    for d in ("scan_lite", "scan_x2"):
        R = [json.loads(l) for l in (ROOT / "results" / d / "scan.jsonl").read_text().splitlines()]
        R = [r for r in R if r["tier"] == "poor" and not r.get("error")]
        sc[d] = dict(cases=len(R), correct=sum(r["correct"] for r in R), silently_wrong=sum(r["silent_wrong_verdict"] for r in R),
                     defective_called_clean=sum(1 for r in R if r["false_clean"]), flagged_for_a_human=sum(1 for r in R if r["warned"] or r.get("flagged")))
    out["dual_read_poor_photos"] = dict(single_read=sc["scan_lite"], double_read=sc["scan_x2"])
    (ROOT / "results" / "ablations.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = main()
    print(f"{o['cases']} cases; full engine {o['full_engine']['correct']}/{o['full_engine']['of']}, {o['full_engine']['ms_per_verdict']} ms per verdict (build graph + all rules)\n")
    print("rules switched off:")
    for r in o["rules_removed"]: print(f"  {r['removed']:48} {r['cases_now_wrong']:3} cases wrong, {r['problem_now_called_clean']:3} now called clean")
    f = o["no_follows_walk"]; print(f"\nno FOLLOWS walk: {f['later_owners_never_reported']} later owners in {f['cases_with_later_owners_affected']} of {f['defective_cases']} defective chains are never reported as affected")
    d = o["one_date"]; w = d["register_window"]
    print(f"one date per fact: {d['correct']}/{d['of']} correct; of {w['defective_cases_with_a_window']} defective chains with a filing delay, {w['register_said_clean_but_one_date_model_says_defective']} change from 'clean' (what the register showed that day) to 'defective'")
    r = o["dual_read_poor_photos"]; print(f"poor photos, read once: {r['single_read']}; read twice: {r['double_read']}")
