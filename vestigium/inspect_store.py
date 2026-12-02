"""Look inside the persistent Relate store (vestigium.rl). It is a binary Relate file, so open it with Relate, not a text editor.

    uv run python -m vestigium.inspect_store                                  # what is in it, and the sales in order
    uv run python -m vestigium.inspect_store --real                           # the same for the REAL-deeds store (vestigium_real.rl)
    uv run python -m vestigium.inspect_store "MATCH (p:Party) RETURN p.name"  # run your own Cypher (read-only)
"""
import pathlib, sys, relate

ROOT = pathlib.Path(__file__).resolve().parent.parent


def show(rows, limit=40):
    for r in rows[:limit]:
        print("  ", r)
    if len(rows) > limit:
        print(f"   ... {len(rows) - limit} more")


if __name__ == "__main__":
    real = "--real" in sys.argv; sys.argv = [a for a in sys.argv if a != "--real"]
    PATH = ROOT / ("vestigium_real.rl" if real else "vestigium.rl")
    db = relate.connect(str(PATH), read_only=True)
    if len(sys.argv) > 1:
        show(db.execute(sys.argv[1]).data())
    else:
        print(f"{PATH.name}: {PATH.stat().st_size} bytes")
        print("nodes by label:"); show(db.execute("MATCH (n) RETURN labels(n)[0] AS label, count(n) AS n ORDER BY n DESC").data())
        print("relationships:"); show(db.execute("MATCH ()-[r]->() RETURN type(r) AS type, count(r) AS n ORDER BY n DESC").data())
        if real: print("longest chains (sales per lot):"); show(db.execute("MATCH (t:Transfer)-[:MOVES]->(a:Asset) RETURN a.id AS lot, count(t) AS sales ORDER BY sales DESC LIMIT 8").data())
        else: print("the sales, oldest first:"); show(db.execute("MATCH (t:Transfer) RETURN t.id AS sale, t.effective AS signed, t.recorded AS filed ORDER BY t.effective").data())
