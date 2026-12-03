from vestigium import namesearch

LINKS = [
    dict(id="L1", buyers=["SEMMELRITH JOHN"], sellers=["SEMMELROTH JOHN"]),                 # a typo in the register: the same person
    dict(id="L2", buyers=["ACME HOLDINGS LLC"], sellers=["BROOKFIELD TRUST"]),              # a real break: a different party
    dict(id="L3", buyers=["O'BRIEN PATRICK"], sellers=["OBRIEN PATRICK J"]),                # punctuation and a middle initial
    dict(id="L4", buyers=["GARCIA MARIA", "GARCIA JOSE"], sellers=["GARCIA JOSE"]),         # one of several buyers
    dict(id="L5", buyers=["NGUYEN LINH"], sellers=["PARKER DAVID"]),
]


def test_fuzzy_full_text_pre_sorts_register_variants_and_leaves_real_breaks_alone():
    out, db = namesearch.propose(LINKS)
    assert [i for i, r in out.items() if r["probable_same"]] == ["L1", "L3", "L4"]
    assert not out["L2"]["probable_same"] and not out["L5"]["probable_same"]


def test_the_answer_is_written_into_the_graph_and_never_clears_anything():
    out, db = namesearch.propose(LINKS)
    rows = db.execute("MATCH (s:Party)-[r:PROBABLY_SAME]->(b:Party) RETURN s.link AS link, r.method AS m ORDER BY link").data()
    assert [r["link"] for r in rows] == ["L1", "L3", "L4"] and {r["m"] for r in rows} == {"relate-fulltext-fuzzy"}
    assert db.execute("MATCH (p:Party {link:'L2'}) RETURN count(p) AS n").data()[0]["n"] == 1     # a break gets no edge, no new node
