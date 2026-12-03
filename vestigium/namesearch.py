"""Relate full-text search for register name variants: SEMMELRITH / SEMMELROTH, "JOHN A SMITH" / "SMITH JOHN".

The chain rule flags a sale whose seller is not the previous buyer. On real registers most such flags are the same person
written differently. Relate's full-text index (with fuzzy matching) finds those: the earlier buyers of every link are loaded
as Party nodes behind a full-text index, and each later seller's name is searched with every word fuzzy ("SEMMELRITH~").
The score is normalised by how well the earlier buyer's own name matches itself, so it does not depend on the size of the index. A similarity at or above THRESHOLD marks the flag "probable same party".

The search never clears a flag. The rules still decide; the search only pre-sorts what a person should look at first,
and it records its answer in the graph as  (:Party seller)-[:PROBABLY_SAME {score, method}]->(:Party buyer).

    uv run python -m vestigium.namesearch bench     # the before/after on the 150 blind-labelled real links (needs data/philly_raw)
"""
import json, pathlib, re, sys
import relate

ROOT = pathlib.Path(__file__).resolve().parent.parent
THRESHOLD = 0.5      # similarity = best fuzzy BM25 score / the buyer name's own score; the mean of the cross-validated fold thresholds (results/namesearch.json)
INDEX = "party_names"


def words(name):
    return [t for t in re.sub(r"[^A-Za-z0-9 ]", " ", str(name).upper()).split() if len(t) > 1]


def fuzzy(name):
    """The Lucene query: every word, fuzzy."""
    return " ".join(w + "~" for w in words(name))


def propose(links, threshold=THRESHOLD):
    """links: [{id, buyers: [earlier buyer names], sellers: [later seller names]}].
    Returns {id: {score, probable_same, best_buyer, best_seller}} and the Relate graph holding the PROBABLY_SAME edges."""
    db = relate.connect()
    for L in links:
        for j, b in enumerate(L["buyers"]):
            db.execute("CREATE (:Party {id:$i, link:$l, name:$n})", {"i": f"{L['id']}:b{j}", "l": L["id"], "n": b})
    db.execute(f"CREATE FULLTEXT INDEX {INDEX} FOR (p:Party) ON EACH [p.name]")
    one = (f"CALL db.index.fulltext.queryNodes('{INDEX}', $q) YIELD node, score WHERE node.id = $id RETURN score")
    score = lambda q, nid: next(iter(db.execute(one, {"q": q, "id": nid}).data()), {}).get("score", 0.0)
    out = {}
    for L in links:
        best = (0.0, None, None)
        for j, b in enumerate(L["buyers"]):
            bid = f"{L['id']}:b{j}"; own = score(fuzzy(b), bid)          # how well the buyer's own name matches itself: the yardstick,
            for k, sl in enumerate(L["sellers"]):                          # so the similarity does not depend on how big the index is
                q = fuzzy(sl)
                sim = score(q, bid) / own if q and own else 0.0
                if sim > best[0]: best = (sim, bid, k)
        sim, buyer, k = best
        same = buyer is not None and sim >= threshold
        out[L["id"]] = dict(score=round(sim, 3), probable_same=same, best_buyer=buyer, best_seller=k)
        if same:
            sid = f"{L['id']}:s{k}"
            db.execute("CREATE (:Party {id:$i, link:$l, name:$n})", {"i": sid, "l": L["id"], "n": L["sellers"][k]})
            db.execute("MATCH (s:Party {id:$s}), (b:Party {id:$b}) CREATE (s)-[:PROBABLY_SAME {score:$sc, method:'relate-fulltext-fuzzy'}]->(b)",
                       {"s": sid, "b": buyer, "sc": round(sim, 3)})
    return out, db


def bench(raw=ROOT / "data" / "philly_raw"):
    """Before/after on the blind-labelled real links. Real names stay in data/philly_raw (gitignored); only counts are written."""
    items = json.loads((raw / "label_items.json").read_text()); labels = json.loads((raw / "labels.json").read_text())
    flagged = [it for it in items if it["_engine_flagged"] and labels.get(it["id"]) in ("same", "variant", "different")]
    links = [dict(id=it["id"], buyers=it["earlier"]["buyers"], sellers=it["later"]["sellers"]) for it in flagged]
    scored, _ = propose(links, threshold=0)
    rows = [(it["id"], labels[it["id"]], scored[it["id"]]["score"]) for it in flagged]
    is_break = lambda lab: lab == "different"
    n_fa, n_br = sum(not is_break(l) for _, l, _ in rows), sum(is_break(l) for _, l, _ in rows)

    def tally(subset, th):
        return dict(false_alarms=sum(1 for _, l, s in subset if not is_break(l)), false_alarms_pre_sorted=sum(1 for _, l, s in subset if not is_break(l) and s >= th),
                    real_breaks=sum(1 for _, l, s in subset if is_break(l)), real_breaks_wrongly_sorted=sum(1 for _, l, s in subset if is_break(l) and s >= th))

    def pick(train):   # the midpoint between the highest-scoring real break and the lowest-scoring false alarm
        hi = max((s for _, l, s in train if is_break(l)), default=0); lo = min((s for _, l, s in train if not is_break(l)), default=hi)
        return round((hi + lo) / 2 if lo > hi else lo, 2)

    folds, cv = [], dict(false_alarms=0, false_alarms_pre_sorted=0, real_breaks=0, real_breaks_wrongly_sorted=0)
    for f in (0, 1):
        train, test = [r for k, r in enumerate(rows) if k % 2 != f], [r for k, r in enumerate(rows) if k % 2 == f]
        th = pick(train); t = tally(test, th); folds.append(dict(threshold=th, **t))
        for k in cv: cv[k] += t[k]
    res = dict(source="the 75 links the chain rule flagged in the blind-labelled Philadelphia sample (150 links, labelled by a person)",
               flagged=len(rows), false_alarms=n_fa, real_breaks=n_br,
               relate_fulltext_two_fold_cross_validation=cv, folds=folds, threshold_used_in_the_product=THRESHOLD,
               on_the_whole_sample_at_the_product_threshold=tally(rows, THRESHOLD),
               for_comparison_gemini_annotation=dict(false_alarms_pre_sorted=27, real_breaks_wrongly_sorted=2),
               note="the search never clears a flag: the rules still decide, the search only pre-sorts the flags a person should check first")
    (ROOT / "results" / "namesearch.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    if sys.argv[1:] == ["bench"]: print(json.dumps(bench(), indent=1))
    else: sys.exit(__doc__)
