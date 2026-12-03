# Vestigium

**The AI reads. The rules decide.** Auditable ownership checks for **properties and used vehicles**, on a [Relate](https://relatedb.ai) graph: it finds the one past sale that was never valid, proves it with the exact records, and shows every later owner it affects.

**▶ Try it, no install: [vestigium-demo.vercel.app](https://vestigium-demo.vercel.app/)** (open [a property](https://vestigium-demo.vercel.app/app.html?case=prop-014) or [a vehicle](https://vestigium-demo.vercel.app/app.html?case=veh-004), press *Take the 60-second tour*)

![Vestigium checking a chain: three links pass, the fourth breaks](docs/img/landing.png)

## Use case

Buying a home or a used car is the biggest purchase most people make, and both rest on chains of paper records where **one hidden flaw years ago invalidates everything after it**. Every document can look legitimate, and a title summary can say "title is clear", while one sale was never valid. You cannot give what you do not own, so every later buyer inherits the defect.

- **Property:** a deed signed by an agent whose power of attorney had expired, been revoked or never covered selling; a mortgage never released; a house sold twice; the **recording gap** (signed 1 May, filed 4 May: for three days the register says "clean").
- **Vehicles:** **title washing** (a salvage brand that vanishes across a state line), **odometer rollbacks**, **zombie liens**.
- **Plain AI makes it worse.** Multi-hop chains, date cross-checks and negative checks ("was this lien *never* released?") overwhelm a model reading PDFs: it called broken chains "clean" 1 time in 3, and a missing record "clean" 18 times out of 18 on our hard tier.

**Which relationships matter:** who sold to whom (`FROM`, `TO`), which sale follows which (`FOLLOWS`), who signed under what authority (`ACTED_UNDER`, `GRANTED_BY`, `REVOKED_BY`), which claims were open (`AGAINST`, `CLEARED_BY`), and which exact passage proves each fact (`EVIDENCED_BY`), with two dates on every fact: when it took effect and when it reached the register.

**For** home buyers, lawyers and title examiners, mortgage and auto lenders, used-car buyers and dealers, and AI assistants (over MCP) that need a deterministic check before a high-stakes answer.

| We tested it… | Result |
|---|---|
| on **30,803 real public deeds**, against blind human labels | caught **45 of 45** real breaks in the chain |
| against an AI agent reading the same documents | rule-backed agent **100%** vs **56%**; **0** defective chains called clean (plain agent: 1 in 3) |
| on 40 harder cases written *after* the [rules were frozen and hashed](docs/benchmark.md#how-the-rules-were-frozen) | **100% in all 3 repeats**; plain agent said "clean" on a missing record **18 of 18** times |
| register typos, the one weakness the blind test found | **29 of 30** false alarms pre-sorted as "probable same party" by Relate's own full-text search, with no AI call |
| on two model families (Gemini, Gemma) | **100%** with the rules, on both tiers |
| on 48 cases written by an independent author | **95.8%**, **0** defective chains called clean, abstained on every missing record |
| on 1,600 fresh cases and 1,440 invariance checks | **0** misses, **0** failures |

## How it uses Relate

**Mode: single file for the evidence you can open, in memory for investigations, WebAssembly in the browser.**

| Mode | Where | Why this mode |
|---|---|---|
| **Single file** | [`vestigium.rl`](vestigium.rl) (the demo house) and [`vestigium_real.rl`](vestigium_real.rl) (74 anonymised real lots) | judges and lawyers can open the evidence and query it instead of taking our word; it also holds the **investigation ledger** (verdicts, findings, proof, human reviews) |
| **In memory** | one graph per investigation or benchmark case | each case is self-contained, so no server and no cross-talk; *what would fix it* runs in a **transaction** (add a hypothetical record, rerun every rule, **roll back**, graph verified unchanged) |
| **WebAssembly** | the hosted app, in your tab | the rule Cypher, your edited queries and *remove a relationship* run on `@relate/relate-wasm` on your own machine: a live trace shows engine start, graph built, query time and **0 network requests** |

**What the graph models:** `Asset`, `Party`, `Transfer`, `Claim`, `Authority`, `Document`, `Passage`, plus the ledger (`Investigation`, `Finding`, `Review`). All 18 rules (12 property, 6 vehicle) are Cypher queries over it; a jurisdiction adds its own as a TOML [rule pack](docs/rules.md#your-own-rules-rule-packs-for-a-jurisdiction), validated on a `read_only=True` store.

```cypher
// "which later sales rest on this broken one?" is one variable-length traversal
MATCH (later:Transfer)-[:FOLLOWS*1..60]->(t:Transfer {id:$t})
WHERE later.effective <= date($as_of) AND later.recorded <= date($known)
RETURN DISTINCT later.id
```

**Relate search, not just Relate queries.** Real registers misspell people: "SEMMELRITH" in one deed, "SEMMELROTH" in the next, and the chain rule rightly flags it. Instead of asking an AI, we put the earlier buyers behind a **Relate full-text index** and search each seller with `queryNodes('party_names', 'SEMMELRITH~ JOHN~')`. Fuzzy matching finds the same person, and the graph records it as a `PROBABLY_SAME` edge. On the blind-labelled real links that sorted **29 of the 30 false alarms** (cross-validated) in milliseconds, free, and the rules still decide: a flag is never cleared, only ordered for a human. Full-text with fuzzy matching is the right tool here, not vector or hybrid search: a register typo is a *spelling* difference of a few characters, which edit-distance matching measures directly, whereas embeddings capture meaning (so "Smith" and a different "Smithson" can look close) and would add a model call that is slower, costs money and is not deterministic. [Numbers and caveats →](docs/real-records.md#name-variants-solved-with-relate-search) **Try it live:** the app's *Names* section runs this search on Relate in your browser tab, on invented names (real names are not published).

Relate gives us: no server, transactions for "what if", full-text search with fuzzy matching for name variants, `read_only=True` (Relate itself refuses a write), the same engine in the browser, and real openCypher (nested `EXISTS { }`, pattern comprehensions, `FOLLOWS*`, `duration('P90D')`).

![The graph lab: hover a sale to see its neighbours and the rule that fired; replay the history; show the damage](docs/img/graph-lab.png)

## Setup and run

Prerequisites: Python 3.12+ and [uv](https://docs.astral.sh/uv/). A free `GEMINI_API_KEY` is optional (only to read messy text, PDFs and photos).

```bash
git clone https://github.com/samuel025/vestigium && cd vestigium
uv sync
uv run python -m vestigium.cli prop-014          # first result: DEFECTIVE at T5, the proof, the 7 later sales, the fix
uv run python -m vestigium.serve                 # the app at http://127.0.0.1:8000/app.html (paste or upload your own documents)
uv run pytest -q                                 # 97 tests, no network (every claim's command: docs/reproduce.md)
```

See Relate running in 10 seconds: `uv run python -m vestigium.inspect_store "MATCH (t:Transfer)-[:ACTED_UNDER]->(a:Authority) RETURN t.id AS sale, a.id AS authority, a.valid_to AS expired"` prints `T5 · AU1 · 2019-01-17`: sale T5 acted under a power of attorney that expired before it was signed.

More: your jurisdiction's rules (`uv run python -m vestigium.packs check packs/example-state.toml`) · from your AI assistant (`claude mcp add vestigium -- uv run --directory /path/to/vestigium python -m vestigium.mcp_server`) · the ledger (`uv run python -m vestigium.ledger history`) · [details](docs/using-it.md).

## Where the data lives

- **`vestigium.rl`** and **`vestigium_real.rl`** at the repo root are the persistent Relate stores. They are binary files: open them with `uv run python -m vestigium.inspect_store` (add `--real` for the real one) or your own read-only Cypher. Rebuild with `vestigium.build_store` / `vestigium.build_real_store`.
- `results/` holds the raw runs behind every number, `answer_key.json` the planted errors, `data/` the (git-ignored) raw public downloads. Real records are anonymised before anything is committed.

## Results

- **Real records first.** The unchanged engine checked 30,803 real deeds (about 10,000 properties) from New York and Philadelphia; 445 sales have no record anywhere in the register of how the seller got the property. Against 150 blind human labels it caught **45 of 45** real breaks with 30 false alarms, all register typos; with the AI only *annotating* each flag, 27 of the 30 arrive labelled "probable spelling variant". [Real records →](docs/real-records.md)
- **Relate's full-text search fixes our biggest weakness.** The 30 false alarms were all register typos; fuzzy full-text search pre-sorts **29 of 30** as probable same party (Gemini annotation: 27), 2 of 45 real breaks wrongly sorted in both, deterministic and free. [Details →](docs/real-records.md#name-variants-solved-with-relate-search)
- **A graph alone does not make an agent reliable; a graph with deterministic checks does.** Same model and evidence, 3 repeats: documents only 55.8%, graph + the agent's own Cypher 54.2% (at 39× the tokens), graph + the rule engine **100%**. On the hard tier: 72.5% / 48.3% / **100%**. [Full benchmark →](docs/benchmark.md)
- **Every part earns its place** (`uv run python -m vestigium.ablate`, offline): without the six power-of-attorney rules 44 of 138 cases are wrongly called clean; without the `FOLLOWS` walk 211 later owners are never told they are affected; without the second date the register window cannot be represented; reading a scan once instead of twice doubles the silent wrong verdicts on poor photos.
- **The freeze, in one line:** the rules were committed (`c1f06c0`) and hashed before the hard tier was written (`0cfb313`, 75 seconds later); the benchmark refuses to score if the hash changes. [How →](docs/benchmark.md#how-the-rules-were-frozen)

## Beyond property and cars

Underneath, Vestigium is a general provenance, authority and encumbrance engine. Anywhere a high-value asset passes through a paper trail and one invalid transfer voids everything after it (aircraft and ships, patents and cap tables, art provenance, trade finance, securitised loans, land registries in emerging markets), a rule pack is the starting point. We have tested property and vehicles only. [Sector ideas and the full walkthrough →](docs/full-writeup.md)

## Honest limits

- **The main benchmarks are synthetic and the rules and cases share an author.** Hence the hard tier written after a freeze, 48 independently written cases (95.8%), and the real-records test against blind labels.
- **Real open-data extracts only test the chain and date rules** (they carry deeds and dates, not a power of attorney's terms or mortgage payoffs); vehicles are tested on synthetic cases only.
- **Not legal advice.** The built-in rules are generic; local law belongs in a rule pack written by people who know it. [All limitations →](docs/benchmark.md#limitations--please-read)

## More

[Reproduce each claim](docs/reproduce.md) · [Full write-up](docs/full-writeup.md) · [Benchmark](docs/benchmark.md) · [Real records](docs/real-records.md) · [The rules](docs/rules.md) · [Reading documents and scans](docs/reading-documents.md) · [Graph lab, MCP and the code](docs/using-it.md) · [Demo script](DEMO_SCRIPT.md)

**Built with** Relate (`relate-db`, `@relate/relate-wasm`) · Python · Google Gemini and Gemma · NYC Open Data and OpenDataPhilly · Firecrawl (one-off NYC download) · Claude Code. **License** MIT, see [`LICENSE`](LICENSE).
