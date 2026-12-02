# Vestigium: the full write-up

The long version of the README: the 60-second walkthrough, every feature, the sector table and the complete results. The [README](../README.md) is the short version.

## One investigation, in 60 seconds

Open the [demo house](https://vestigium-demo.vercel.app/app.html?case=prop-014) (12 sales, a title summary saying it is clear) or the [demo car](https://vestigium-demo.vercel.app/app.html?case=veh-004) (an odometer that runs backwards). Same steps for both:

1. **Would you buy it?** *"No, not on this evidence. The chain breaks at T5, and 7 later sales rest on it."*
2. **What proves it?** T5 was signed in May 2019 by an agent whose power of attorney expired that January. The proof is **2 records out of 18**, quoted word for word, and every question a title examiner would ask gets a ✓ or ✗.
3. **What else does it break?** Seven later owners bought through T5. Their sales look clean; their title rests on a broken one.
4. **What could you have known?** T5 was signed 1 May and filed 4 May. Anyone who checked the register in between was told **clean**.
5. **Watch it happen.** *Replay the history* grows the graph sale by sale and the verdict flips on 4 May; *Show the damage* sends a shockwave through the seven sales built on T5; *What would fix it* tests a ratification inside a Relate transaction (then rolls it back) and the verdict turns clean.

![A finding, its minimal proof and the exact passages](img/app-proof.png)

## What makes it different

- **It reads whatever you have.** Paste deeds in any wording, or upload a PDF or phone photo. The reader copies facts into the graph and shows every one; each scan is read twice, and any disagreement is flagged for a human.
- **It investigates authority, not just documents.** Most broken chains break where someone signs *for* the owner. Five rules check a power of attorney the way a title examiner would, each as a graph pattern. [The rules →](rules.md)
- **It follows the damage.** A graph walk along `FOLLOWS` marks every later sale that rests on a broken one.
- **Your jurisdiction's law, as Cypher.** A **rule pack** is a reviewable TOML file that extends the built-in rules, switches off any that do not apply, and adds its own Cypher checks (e.g. *a deed not recorded within 90 days is void*). Validated on a read-only Relate store when it loads. [Rule packs →](rules.md#your-own-rules-rule-packs-for-a-jurisdiction)
- **You can step inside the graph.** Hover, drag, replay, walk the chain, or *remove a relationship* and watch the engine react. Every rule's Cypher sits beside its result; edit it and run your own: it executes on **Relate compiled to WebAssembly, inside your browser tab**, on the case's graph, with writes refused.
- **It plugs into your AI assistant** over MCP: the assistant reads, Vestigium's rules decide.

## Beyond property and cars

Underneath, Vestigium is a general **provenance, authority and encumbrance** engine: Asset → Transfer → Party, with Authority, Claim and two dates on every fact. Anywhere a high-value asset passes through a paper trail and one invalid past transfer voids everything after it, a rule pack is the starting point:

| Sector | The break it would catch |
|---|---|
| **Aircraft, ships, heavy equipment** | a prior equipment mortgage never discharged before refinancing; a missing airworthiness or class sign-off |
| **M&A, cap tables, patents** | the missing IP assignment from an early contractor; an equity grant no board approved |
| **Art, luxury goods, supply chains** | a gap in the custody chain; a missing export permit |
| **Trade finance** | one bill of lading pledged to two banks (the "sold twice" rule, on cargo) |
| **Loans and securitisation** | a note holder without an unbroken chain of assignments from the original lender |
| **Land registries, e.g. Nigeria** | a double allocation of one plot; a missing Governor's Consent or forged power of attorney, encoded as a local rule pack |

We have tested property and vehicles; the rest follows from the same graph model, and a pack for each is the work of someone who knows that field.

## How it uses Relate

**Mode: single file for the stores you can inspect, in memory for investigations.** Ownership *is* a graph (who sold, who bought, which sale follows which, who signed under what authority, which claim was open), so every check is a short Cypher query, not a pile of Python.

- **Single file, [`vestigium.rl`](../vestigium.rl):** the synthetic demo house with a planted defect. **[`vestigium_real.rl`](../vestigium_real.rl):** 74 anonymised **real** lots (NYC ACRIS and Philadelphia); the rules give the same verdict on it as in the app on all 74. They are binary Relate files: `uv run python -m vestigium.inspect_store` (add `--real` for the real one) lists what is inside, and `... inspect_store "MATCH (p:Party) RETURN p.name"` runs your own read-only Cypher. Rebuild with `vestigium.build_store` / `vestigium.build_real_store`.
- **The `.rl` file is the case file, not just a fixture:** every investigation is written into the graph (`Investigation`, `Finding`, `Review` nodes, linked to the `Transfer` they flag, the `Passage` records that prove it and the later sales that rest on it). So *"every finding ever raised on this lot"* and *"which real lots broke on the chain rule"* are Cypher queries, and a person's decision (`confirmed`, `dismissed`, `needs-more-records`) survives between sessions. `vestigium.rl` holds three investigations of the demo house (the day T5 was signed: clean; the day it was filed: defective; today: defective), `vestigium_real.rl` one per real lot. Try `uv run python -m vestigium.ledger history`, or `uv run python -m vestigium.inspect_store --real "MATCH (i:Investigation)-[:FOUND]->(f:Finding) RETURN f.rule AS rule, count(*) AS lots"`. [Details →](using-it.md#the-investigation-ledger)
- **In your browser (Relate WebAssembly):** the hosted app loads `@relate/relate-wasm` (7 MB, fetched on first use) and builds the case's graph in the tab. The **Run on Relate** button, edited queries and *remove a relationship* then execute on the visitor's own machine with no server, and show `Ran live on Relate in your browser · N ms`. Across 106 cases (property, vehicle and real lots) the browser engine reaches the same verdict as the precomputed result on all 106; across all 138 benchmark cases the same findings as the Python engine. Writes are refused and each run gets a fresh graph. Only reading documents (Gemini) needs the local server.
- **In memory, one graph per investigation:** a pasted dossier becomes a fresh throwaway graph, so cases never touch each other. *What would fix it* runs inside a **Relate transaction**: open it, add the hypothetical record (a release, a ratification, a missing deed), rerun every rule, report the difference, then **roll back**, and the graph is checked to be exactly as it was.
- **Why:** an investigation is a self-contained case, so an embedded graph needs no server; the files are there so judges and lawyers can open the evidence instead of taking our word for it.
- **What the graph models:** Asset, Party, Transfer (`FROM`, `TO`, `MOVES`, `FOLLOWS`), Claim, Authority (`ACTED_UNDER`, `GRANTED_BY`), Document and Passage (`EVIDENCED_BY`), and the investigation ledger on top (`Investigation`, `Finding`, `Review`). Data lives in the two `.rl` files at the repo root, `data/` and `results/`.

"Did the seller grant this power of attorney?" reads:

```cypher
MATCH (t:Transfer)-[:ACTED_UNDER]->(au:Authority)-[:GRANTED_BY]->(pr:Party), (g:Party)-[:FROM]->(t)
WHERE pr <> g AND NOT EXISTS { (t)-[:ACTED_UNDER]->(ok:Authority) WHERE ok <> au AND <ok is fully valid> }
RETURN t.id AS transfer, pr.name + ' granted the power of attorney, but ' + g.name + ' was the seller' AS detail
```

and "which later sales rest on this broken one?" is one variable-length traversal:

```cypher
MATCH (later:Transfer)-[:FOLLOWS*1..60]->(t:Transfer {id:$t})
WHERE later.effective <= date($as_of) AND later.recorded <= date($known)
RETURN DISTINCT later.id
```

What Relate gives us: **no server** (thousands of cases side by side, and the same engine runs in a browser tab), **transactions** for "what if" (add a hypothetical record, rerun, roll back), **`read_only=True`** so Relate itself refuses any write from user queries or rule packs, and **real openCypher** (nested `EXISTS { }`, pattern comprehensions, `FOLLOWS*` walks, `duration('P90D')`), which is what lets a legal team write a rule pack without Python.

![The graph lab: hover a sale to see its neighbours and the rule that fired; replay the history; show the damage](img/graph-lab.png)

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

### 1. It runs on real records

The unchanged engine checked **30,803 real public deeds** from New York and Philadelphia (about 10,000 properties). 90% of seller-to-buyer links match; every flag falls into an explainable kind (a name spelled two ways, an estate selling, a foreclosure), and **445 sales have no record anywhere in the public register of how the seller got the property**, exactly what a title examiner chases. Real data also found bugs in our own name matching, now fixed and tested.

**A blind test.** Public registers publish no answer key, so a person labelled 150 real Philadelphia links (half the engine flagged, half it accepted, shuffled, engine answers hidden): is the seller the previous buyer?

| Against blind human labels | Accuracy | Real breaks caught | False alarms |
|---|---|---|---|
| Rule engine alone | 80.0% | **45 of 45** | 30 (every one a register typo: "SEMMELRITH"/"SEMMELROTH") |
| Gemini reading the names alone | 93.9% | 43 of 45 | 7 (some on identical names) |
| **Rules decide, AI labels each flag** | rules' verdicts | **45 of 45** | 30, of which **27 arrive labelled "probable spelling variant"** |

The rules never let a real break through; the AI reads messy names better but misses breaks and invents others. With the rules deciding and the AI only annotating, nothing is missed and almost every false alarm is pre-sorted for a quick human check. [Real records →](real-records.md)

![The Real records section of the overview page](img/real-records.png)

### 2. A graph alone does not make an AI agent reliable. A graph with deterministic checks does.

Same model (`gemini-3.5-flash-lite`), same evidence, held-out synthetic cases, 3 repeats each. The main benchmark has 80 cases, 60 property and 20 vehicle (40 held out); the hard tier is property:

| | Main benchmark (40 cases) | Hard tier (40 cases written *after* the rules were frozen) |
|---|---|---|
| A: documents only | 55.8% · calls 35% of defective chains clean | 72.5% · calls a missing record **clean 18 times out of 18** |
| B: graph, agent writes its own Cypher | 54.2% · at 39× the tokens of A | 48.3% · calls 47% of defective chains clean |
| **C: graph + rule engine as tools** | **100% · 0 defective chains called clean** | **100% in all 3 repeats · abstains on every missing record** |

Property and vehicles show the same pattern (documents only 55% / 57%, rule engine 100% / 100%). Giving the agent the graph and letting it write its own Cypher did *not* help. Giving it the rules did. The hard tier holds the cases that trip people up: two defects in one chain, sound chains that look suspicious, a missing record under a "title is clear" summary, a power of attorney that does not cover a sale, contradictory filings, and an early defect followed by a long run of clean sales. The rules were frozen, with fingerprints the benchmark checks, *before* those cases existed.

**Not a quirk of one model.** Rerun with **Gemma 4 26B**, a different model family: documents only 66.7% (held-out) and 77.5% (hard tier, never abstaining on a missing record); with the rule engine as tools, **100% on both tiers and no defective chain called clean**. [Full benchmark →](benchmark.md)

### 3. It works on cases we did not write

So we are not grading our own homework, another model wrote **48 property files** from one-line, plain-English situations, never seeing our rules, record wording or schema, in its own formats, abbreviations and date styles, with "title is clear" cover letters thrown in.

| Independent author, 48 cases | Documents only (3 repeats) | **Vestigium end to end** |
|---|---|---|
| Accuracy | 84.0% | **95.8%** |
| Defective chains called clean | 12.5% | **0%** |
| Abstains on a missing record | 87.5% | **100%** |
| Unreleased mortgage | 0% | **100%** |

Both of Vestigium's misses are audited and published: one is our name matcher not expanding "Wm." to "William" (left unfixed, so the number stays honest), the other a case whose answer key is debatable. [Details →](benchmark.md#cases-written-by-an-independent-author)

### 4. It is hard to fool

1,600 freshly generated cases the rules were never tuned on: 0 misses. 1,440 invariance checks (shuffle the records, rename everyone, shift every date, add noise): 0 failures. Documents in messy wording are read correctly 100% of the time by the Gemini reader (17.5% by a pattern matcher), and every scan is read twice so a confident misread gets caught. [Reading documents →](reading-documents.md)

### 5. Every part earns its place

Switch one part off and rerun the same 138 cases (`uv run python -m vestigium.ablate`, offline, no AI; [raw](../results/ablations.json)). The full engine gets 138 of 138 at **44 ms per verdict**.

| Switched off | What breaks |
|---|---|
| the six power-of-attorney rules | **44** cases now wrong, every one called clean |
| chain, double-sale, lien, death, date and gap rules (each family) | **8 to 11** cases each now called clean |
| the `FOLLOWS` walk | **211 later owners** in 55 of 92 defective chains are never told they are affected (the verdict itself does not change) |
| the second date (one date per fact) | the register window disappears: in all **92** chains with a filing delay, "clean on the day the register was checked" turns into "defective" |
| the second read of a scan (poor photos) | 4 silent wrong verdicts instead of 2, a defective chain called clean (1 → 0), and 2 reads flagged for a human instead of 12 |

**How the rules were frozen.** Before writing the 40-case hard tier we committed the rules (`c1f06c0`), recorded the SHA-256 of `rules.py` and `engine.py` in [`results/rules_frozen.json`](../results/rules_frozen.json), and only then wrote the cases (`0cfb313`, 75 seconds later). The benchmark refuses to score that tier if either file's hash has changed, and neither file has been touched since. Check it yourself: `git log c1f06c0..HEAD -- vestigium/rules.py vestigium/engine.py` prints nothing. New rules, such as rule packs, are registered beside the frozen ones.

