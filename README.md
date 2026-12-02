# Vestigium

**Would you buy this property, or this car?** Every document can look in order, and a summary can say the title is clear, while one sale years ago was never valid: signed by an agent whose power of attorney had expired, by someone who never owned it, over a mortgage or car loan nobody released, or on a title where a salvage brand quietly vanished. Everyone who bought after that inherited the problem.

Vestigium rebuilds the ownership history of **a property or a vehicle** as a **Relate graph**, checks every past sale against the evidence it needed *at the time*, and tells you exactly **where the chain breaks, which record proves it, and which later owners it affects**. When a record is missing, it says so instead of guessing. One engine, two kinds of asset: **12 property rules** (not the owner, sold twice, unreleased mortgage, five power-of-attorney checks, gaps) and **6 vehicle rules** (not the titled owner, unreleased lien, salvage brand dropped, odometer running backwards, gaps).

**For** home buyers and their lawyers, title examiners, lenders checking collateral, used-car buyers, and dealers checking a trade-in: anyone who has to answer *"can this seller actually sell?"* from a pile of documents.

**▶ Try it, no install: [vestigium-demo.vercel.app](https://vestigium-demo.vercel.app/)** · [a property investigation](https://vestigium-demo.vercel.app/app.html?case=prop-014) · [a vehicle investigation](https://vestigium-demo.vercel.app/app.html?case=veh-004) · built on [Relate by Neo4j](https://relatedb.ai)

![Vestigium checking a chain: three links pass, the fourth breaks](docs/img/landing.png)

> **The AI reads. The rules decide.** A language model may read documents into facts, and shows you everything it read. It never judges. Every verdict comes from 18 named Cypher rules on a Relate graph, plus any [rule pack](docs/rules.md#your-own-rules-rule-packs-for-a-jurisdiction) for your jurisdiction: the same records always give the same answer, and every answer points at the exact text behind it.

### The evidence, in one table

| We tested it… | Result |
|---|---|
| against an AI agent reading the same documents (properties and vehicles) | rule-backed agent **100%** vs **56%**; it called **0** defective chains clean (the plain agent: 1 in 3) |
| on 40 harder cases written *after* the rules were frozen | **100% in all 3 repeats**; the plain agent called a missing record "clean" **18 times out of 18** |
| on two model families (Gemini and Gemma) | **100%** with the rules, on both tiers, with both models |
| on 48 cases written by an independent author | **95.8%** end to end, **0** defective chains called clean, abstained on **every** missing record |
| on **30,803 real public deeds**, against blind human labels | caught **45 of 45** real breaks in the chain |
| against 1,600 fresh cases and 1,440 invariance checks | **0** misses, **0** failures |

Every number comes with raw runs in [`results/`](results/), a one-command rerun, and the losses reported next to the wins.

---

## One investigation, in 60 seconds

*(A property here; the [vehicle case](https://vestigium-demo.vercel.app/app.html?case=veh-004) works the same way: a car whose odometer runs backwards between two sales, with the same proof trail, later-owners walk and replay.)*

Open the [demo case](https://vestigium-demo.vercel.app/app.html?case=prop-014): 12 sales of one property, and a title summary saying it is clear.

1. **Would you buy it?** *"No, not on this evidence. The chain breaks at T5, and 7 later sales rest on it."*
2. **Where does it break, and what proves it?** Sale T5 was signed in May 2019 by an agent whose power of attorney had expired that January. The proof is **2 records out of 18**: the deed and the power of attorney, quoted word for word.
3. **Was the signer allowed?** Every question a title examiner would ask, each with ✓ or ✗: in force that day? granted by the seller? covers selling? revoked? signed by the named agent?
4. **What else does it break?** Seven later owners bought through T5. Their sales look clean; their title still rests on a broken one.
5. **What could you have known?** T5 was signed on 1 May and filed on 4 May. Anyone checking the register in between was told the chain was **clean**. Vestigium answers both questions: what was *true*, and what could be *known*.
6. **What would fix it?** A ratification by the seller, tested on a throwaway copy of the graph: the verdict turns clean.
7. **Watch it happen.** *Replay the history* grows the graph sale by sale. On 1 May 2019 T5 appears and the verdict still reads CLEAN, because nobody has filed it yet; on 4 May it reaches the register and turns DEFECTIVE. *Show the damage* then sends a shockwave through the seven sales built on it.

![A finding, its minimal proof and the exact passages](docs/img/app-proof.png)

## What makes it different

- **It reads whatever you have.** Paste deeds and liens in any wording, or upload a PDF or a phone photo. A Gemini reader copies the facts into the graph and shows you every one it read; each scan is read twice, and any record where the two reads disagree is flagged for a human. Nothing unreadable is ever called clean.
- **It investigates authority, not just documents.** Most broken chains break where someone signs *for* the owner. Five rules check the power of attorney the way a title examiner would, each as a graph pattern (`GRANTED_BY` must point at the seller; `REVOKED_BY` must not predate the signing, *as known on the date you ask*). [The rules →](docs/rules.md)
- **Property and vehicles, one engine.** 12 property rules (chain, double sale, unreleased mortgage, five authority checks, gaps) and 6 vehicle rules (titled owner, unreleased lien, a salvage brand dropped from a later title, an odometer that goes backwards, gaps). Same graph model, same verdicts, same proof trail.
- **Your jurisdiction's law, as Cypher, not code.** Title law varies by state and country, so a legal team can add a **rule pack**: a reviewable TOML file that extends the built-in rules, switches off any that do not apply, and adds its own Cypher checks (e.g. *a deed not recorded within 90 days is void*). Packs are validated on a read-only Relate store when they load, and their findings get the full proof trail. [Rule packs →](docs/rules.md#your-own-rules-rule-packs-for-a-jurisdiction)
- **It follows the damage.** One broken sale is not the end of it: a graph walk along `FOLLOWS` marks every later sale whose chain of title passes through it.
- **It keeps two kinds of time.** Every fact has the date it took effect and the date it reached the register. Two controls and a verdict grid show the difference, which is exactly where buyers get caught out.
- **It says "I don't know" when it doesn't.** A missing record gives *inconclusive*, names the missing record, and accuses no one.
- **It proves things minimally.** Each finding comes with the smallest set of records it rests on (on average 1.8 of 10.3), and with the record that would fix it.
- **You can step inside the graph.** Hover a node to light up its neighbours, drag the graph apart, replay the history with the verdict changing live, send a shockwave through the damage, walk the chain link by link, or *remove a relationship* and watch the engine react. Every rule's exact Cypher sits beside it with the rows it returns; edit it and run your own on a store opened with Relate's `read_only=True`, so Relate itself refuses any write.
- **It plugs into your AI assistant.** An MCP server lets Claude (or any MCP client) hand Vestigium a dossier: the assistant reads, Vestigium's rules decide, and every cited record comes back word for word.

## How it uses Relate

**Mode: single file for the store you can inspect, in memory for the investigations.**

- **Single file, [`vestigium.rl`](vestigium.rl):** the persistent demo store, one synthetic house with a planted defect. Open it yourself: `uv run python -c "import relate; print(relate.connect('vestigium.rl', read_only=True).execute('MATCH (t:Transfer) RETURN t.id, t.effective ORDER BY t.effective').data())"`. Rebuild it with `uv run python -m vestigium.build_store`.
- **In memory, one graph per investigation:** a pasted dossier becomes a fresh throwaway graph, so cases never touch each other and "what would fix it" can copy the graph and test a hypothetical record.
- **Why:** an investigation is a self-contained case, so an embedded graph needs no server. The file mode is there because judges (and lawyers) should be able to open the evidence, not take our word for it.
- **What the graph models:** Asset, Party, Transfer (`FROM`, `TO`, `MOVES`, `FOLLOWS`), Claim, Authority (`ACTED_UNDER`, `GRANTED_BY`), Document and Passage (`EVIDENCED_BY`). Every one of the 18 rules is a Cypher query over that graph.

**Where the data lives:** `vestigium.rl` at the repo root; case data in `data/`; benchmark results in `results/`.

## Why Relate

Ownership *is* a graph: who sold, who bought, which sale each one follows, who signed under what authority, which claim was open. So every check is a short Cypher pattern on Relate, not a pile of Python. "Did the seller grant this power of attorney?" reads:

```cypher
MATCH (t:Transfer)-[:ACTED_UNDER]->(au:Authority)-[:GRANTED_BY]->(pr:Party), (g:Party)-[:FROM]->(t)
WHERE pr <> g AND NOT EXISTS { (t)-[:ACTED_UNDER]->(ok:Authority) WHERE ok <> au AND <ok is fully valid> }
RETURN t.id AS transfer, pr.name + ' granted the power of attorney, but ' + g.name + ' was the seller' AS detail
```

and "which later sales rest on this broken one?" is a single variable-length traversal:

```cypher
MATCH (later:Transfer)-[:FOLLOWS*1..60]->(t:Transfer {id:$t})
WHERE later.effective <= date($as_of) AND later.recorded <= date($known)
RETURN DISTINCT later.id
```

What Relate gives the project, concretely:

- **One embedded graph per case, no server.** Each investigation is its own in-memory Relate graph, so thousands of test cases run side by side without a server and never touch each other.
- **Cheap copies for "what if".** *What would fix it* copies the graph into a throwaway instance, adds a hypothetical record (a release, a ratification, a missing deed) and reruns every rule.
- **Read-only stores as a safety guarantee.** User queries, and every rule in a custom rule pack, run on a store opened with `read_only=True`: a write is refused by Relate, not by a keyword filter.
- **Real openCypher.** Nested `EXISTS { }` subqueries, pattern comprehensions for evidence, variable-length `FOLLOWS*` walks and date arithmetic (`duration('P90D')`), which is what lets a legal team write a rule pack without Python.
- **A file anyone can open.** The demo store is one persistent file, [`vestigium.rl`](vestigium.rl).

![The graph lab: hover a sale to see its neighbours and the rule that fired; replay the history; show the damage](docs/img/graph-lab.png)

```mermaid
flowchart LR
  D["Documents<br/>paste · PDF · photo"] --> R["Reader<br/>copies facts, never judges"]
  R --> G[("Relate graph<br/>Asset · Party · Transfer · Claim<br/>Authority · Document · Passage")]
  G --> E["Rule engine<br/>18 named Cypher checks<br/>+ your rule pack"]
  E --> V{"Verdict"}
  V --> C["clean"]
  V --> X["defective<br/>+ rule · sale · proof<br/>+ later sales affected"]
  V --> I["inconclusive<br/>+ the missing record"]
```

| Verdict | What it means |
|---|---|
| **clean** | every sale follows from the one before it, and no rule finds a problem |
| **defective** | a rule found a problem: which rule, which sale, the records that prove it, and the later sales that rest on it |
| **inconclusive** | a record that should exist is missing: which one, and no one is accused |

## The results

### 1. A graph alone does not make an AI agent reliable. A graph with deterministic checks does.

Same model (`gemini-3.5-flash-lite`), same evidence, held-out synthetic cases, 3 repeats each. The main benchmark has 80 cases, 60 property and 20 vehicle (40 held out); the hard tier is property:

| | Main benchmark (40 cases) | Hard tier (40 cases written *after* the rules were frozen) |
|---|---|---|
| A: documents only | 55.8% · calls 35% of defective chains clean | 72.5% · calls a missing record **clean 18 times out of 18** |
| B: graph, agent writes its own Cypher | 54.2% · at 39× the tokens of A | 48.3% · calls 47% of defective chains clean |
| **C: graph + rule engine as tools** | **100% · 0 defective chains called clean** | **100% in all 3 repeats · abstains on every missing record** |

Property and vehicles show the same pattern (documents only 55% / 57%, rule engine 100% / 100%). Giving the agent the graph and letting it write its own Cypher did *not* help. Giving it the rules did. The hard tier holds the cases that trip people up: two defects in one chain, sound chains that look suspicious, a missing record under a "title is clear" summary, a power of attorney that does not cover a sale, contradictory filings, and an early defect followed by a long run of clean sales. The rules were frozen, with fingerprints the benchmark checks, *before* those cases existed.

**Not a quirk of one model.** Rerun with **Gemma 4 26B**, a different model family: documents only 66.7% (held-out) and 77.5% (hard tier, never abstaining on a missing record); with the rule engine as tools, **100% on both tiers and no defective chain called clean**. [Full benchmark →](docs/benchmark.md)

### 2. It works on cases we did not write

So we are not grading our own homework, another model wrote **48 property files** from one-line, plain-English situations, never seeing our rules, record wording or schema, in its own formats, abbreviations and date styles, with "title is clear" cover letters thrown in.

| Independent author, 48 cases | Documents only (3 repeats) | **Vestigium end to end** |
|---|---|---|
| Accuracy | 84.0% | **95.8%** |
| Defective chains called clean | 12.5% | **0%** |
| Abstains on a missing record | 87.5% | **100%** |
| Unreleased mortgage | 0% | **100%** |

Both of Vestigium's misses are audited and published: one is our name matcher not expanding "Wm." to "William" (left unfixed, so the number stays honest), the other a case whose answer key is debatable. [Details →](docs/benchmark.md#cases-written-by-an-independent-author)

### 3. It runs on real records

The unchanged engine checked **30,803 real public deeds** from New York and Philadelphia (about 10,000 properties). 90% of seller-to-buyer links match; every flag falls into an explainable kind (a name spelled two ways, an estate selling, a foreclosure), and **445 sales have no record anywhere in the public register of how the seller got the property**, exactly what a title examiner chases. Real data also found bugs in our own name matching, now fixed and tested.

**A blind test.** Public registers publish no answer key, so a person labelled 150 real Philadelphia links (half the engine flagged, half it accepted, shuffled, engine answers hidden): is the seller the previous buyer?

| Against blind human labels | Accuracy | Real breaks caught | False alarms |
|---|---|---|---|
| Rule engine alone | 80.0% | **45 of 45** | 30 (every one a register typo: "SEMMELRITH"/"SEMMELROTH") |
| Gemini reading the names alone | 93.9% | 43 of 45 | 7 (some on identical names) |
| **Rules decide, AI labels each flag** | rules' verdicts | **45 of 45** | 30, of which **27 arrive labelled "probable spelling variant"** |

The rules never let a real break through; the AI reads messy names better but misses breaks and invents others. With the rules deciding and the AI only annotating, nothing is missed and almost every false alarm is pre-sorted for a quick human check. [Real records →](docs/real-records.md)

![The Real records section of the overview page](docs/img/real-records.png)

### 4. It is hard to fool

1,600 freshly generated cases the rules were never tuned on: 0 misses. 1,440 invariance checks (shuffle the records, rename everyone, shift every date, add noise): 0 failures. Documents in messy wording are read correctly 100% of the time by the Gemini reader (17.5% by a pattern matcher), and every scan is read twice so a confident misread gets caught. [Reading documents →](docs/reading-documents.md)

## How to use it

**In your browser.** Open [the app](https://vestigium-demo.vercel.app/app.html) and follow the **Investigate** buttons. Switch between **Property**, **Vehicle** and **Real** (anonymised real deeds), or pick a case from the *Power of attorney, in depth* and *Hard tier* groups. In the graph: hover, drag, **▶ Replay the history**, **Show the damage**, **F** for full screen. Press **?** for a guide to every panel.

**On your own documents.**

```bash
git clone https://github.com/samuel025/vestigium && cd vestigium
uv sync                                  # Python 3.12+
cp .env.example .env                     # optional: a free GEMINI_API_KEY to read messy text, PDFs and photos
uv run python -m vestigium.serve         # then open http://127.0.0.1:8000/app.html → Paste or upload
```

**With your jurisdiction's rules.** Write a [rule pack](docs/rules.md#your-own-rules-rule-packs-for-a-jurisdiction) (TOML + Cypher, no Python), then `uv run python -m vestigium.packs check packs/example-state.toml` shows every verdict it changes, and `uv run python -m vestigium.cli hard-008 --rules packs/example-state.toml` runs one case under it.

**From your own AI assistant (MCP).** `claude mcp add vestigium -- uv run --directory /path/to/vestigium python -m vestigium.mcp_server`, then ask it to check a dossier. Your assistant reads; Vestigium's rules decide. [Details →](docs/using-it.md)

**Check our claims.** `uv run pytest -q` (89 tests, no network) · `uv run python -m vestigium.bench --arms D --split hard` · `uv run python -m vestigium.philly fetch --n 10000 && uv run python -m vestigium.philly`

<details><summary><b>Words you will see</b></summary>

| Word | Meaning |
|---|---|
| **Chain** | the list of sales of one property or vehicle, oldest first |
| **Grantor / grantee** | the seller / the buyer on a deed |
| **Lien** | a claim on the property, usually a loan, that should be released before a sale |
| **Power of attorney** | written permission for someone to sign for the owner, valid only between set dates |
| **Recorded** | the date a deed reached the public register, often weeks after it was signed |
| **Salvage brand** | a mark on a vehicle title saying it was written off; it must stay on every later title |
| **Rule** | one named check, e.g. `PROP-CHAIN`: the seller must be the previous buyer ([all 18](docs/rules.md)) |

</details>

## Honest limits

- **The main benchmarks are synthetic, and the rules and cases share an author.** So 100% there shows the engine does what its rules say. That is why the hard tier was written after a rule freeze, why 48 cases were written by an independent author (95.8%), and why the chain rule is measured on real records against blind human labels. The independent author was another Gemini model, not another model family.
- **Real records can only test the chain and date rules.** Public registers hold neither a power of attorney's terms nor which payoff released which mortgage, so the authority and lien rules are tested on synthetic and independently written cases. The blind test has one labeller and 150 links; a flag on real data means "worth a look", not a proven defect.
- **Vehicles are tested on synthetic cases only** (20 held out, plus the fresh-seed and invariance checks): the hard tier, the independent author and the real records are all property.
- **Small samples, small models:** 40 + 40 held-out cases and 48 independent ones, on free-tier Gemini and Gemma; the own-Cypher arm ran on Gemini only (Gemma's free tier was overloaded).
- **Scans are tested on synthetic pages:** clean PDFs and phone photos read perfectly; poor photos are right 95–97.5% of the time, and a misread both reads share still gets through.
- **Not legal advice.** The built-in rules are generic and the jurisdiction is fictional; real local law belongs in a [rule pack](docs/rules.md#your-own-rules-rule-packs-for-a-jurisdiction), written and reviewed by people who know it.

[All limitations →](docs/benchmark.md#limitations--please-read)

## More

[Benchmark](docs/benchmark.md) · [Real records](docs/real-records.md) · [The rules](docs/rules.md) · [Reading documents and scans](docs/reading-documents.md) · [The graph lab, MCP and the code](docs/using-it.md) · [Demo script](DEMO_SCRIPT.md)

**Built with** Relate (`relate-db`, embedded Cypher graph database) · Python · Google Gemini and Gemma (agent arms, readers, independent author) · NYC Open Data and OpenDataPhilly (public records, anonymised here) · Firecrawl (one-off download of the NYC records) · built with Claude Code (Anthropic).

**License** MIT, see [`LICENSE`](LICENSE). Benchmark cases are synthetic; real records are public and anonymised before anything is committed. Nothing here is legal advice.
