# Vestigium — project description (Devpost draft)

**Tagline:** Would you buy this property, or this car? Vestigium checks every past sale against the evidence it needed at the time, and shows exactly where the chain breaks, what proves it, and who else it affects.

**Live demo:** https://vestigium-demo.vercel.app/ · **Code:** https://github.com/samuel025/vestigium

## The use case

Before money changes hands on a property or a vehicle, someone has to be sure the seller could actually sell. Defects hide in the connections between records:
a deed signed under a power of attorney that expired the month before, a lien that was never released, a seller who was never the previous buyer, a salvage brand dropped from a later title.
A reader skimming the documents tends to call such a chain "clean". Vestigium reconstructs the history, checks every transfer, and shows the broken link together with the record that proves it.

The engine is proven on **30,803 real public deeds** (it caught 45 of 45 real breaks against blind human labels) and on written benchmark cases with fictional parties and generic rules. It is not legal advice.

## What connects to what (effective use of connected context)

Ownership, claims and authority live in **one Relate graph**: `Asset`, `Party`, `Transfer`, `Claim`, `Authority`, `Document` and `Passage` nodes, linked by relationships such as
`FROM`, `TO`, `MOVES`, `FOLLOWS`, `AGAINST`, `CLEARED_BY`, `ACTED_UNDER`, `GRANTED_BY`, `REVOKED_BY` and `EVIDENCED_BY`. Each fact carries two dates, when it took effect and when it was recorded, so the engine can answer both
"was this valid on March 15?" and "what did we know on March 15?".

A **deterministic rule engine** (named Cypher checks with rule IDs) reaches every verdict: **clean**, **defective** (rule, transfer, evidence) or **inconclusive** (lists each missing record, accuses no one).
An **AI agent** investigates the graph, calls the checks and explains the result, and never decides legality itself. Every finding follows one trail: verdict → rule ID → graph path → evidence → exact document passage.

## Standout features

- **Power of attorney, in depth.** Most broken chains break where someone signs for the owner. Five rules ask a title examiner's questions as graph patterns: was it in force on the signing date, did the *seller* grant it, does it cover *selling*, was it *revoked* (and was the revocation on file yet), and did the named agent actually sign. A ratification by the seller fixes it.
- **Rule packs for any jurisdiction.** Title law varies by place, so local law is added as a reviewable TOML file of Cypher rules, with no Python: extend the built-in rules, switch off any that do not apply, add your own. Each pack is test-run on a read-only Relate store when it loads (a rule that tries to write is refused by Relate itself), and custom findings get the same verdict, proof and *later sales affected* as built-in ones. The example pack (a fictional state voiding deeds recorded after 90 days, and requiring an agent's affidavit) changes 14 of 118 demo verdicts.
- **What else it breaks.** When a sale fails, every later sale whose chain of title passes through it is marked, by one graph walk.
- **Two kinds of time.** Separate controls for what was legally true on a date and what an investigator could have known from the register on that date, with a verdict grid for every pair.
- **Minimal proof.** Every finding comes with the smallest set of records it truly rests on, found by deleting facts until none can go: on average 1.8 records out of a 10-record dossier. It also audited our own citations and caught 33 incomplete ones, now fixed and tested.
- **What would fix it.** The engine opens a **Relate transaction**, adds a hypothetical record (a release, a ratifying authority, a missing link), reruns every check, reports which record turns the verdict clean, then **rolls the transaction back** and verifies the graph is exactly as it was.
- **Relate running live in the visitor's browser.** The hosted app loads Relate compiled to WebAssembly (`@relate/relate-wasm`) and runs each rule's Cypher, edited queries and *remove a relationship* in the tab, with a trace of what Relate did (engine start, graph built, query time, **0 network requests**). A *Try a change* box moves a power of attorney's expiry date, rebuilds the graph and lets every rule decide again: one day either side of the signing date flips the verdict. The browser engine matched the Python engine's findings on all 138 benchmark cases.
- **The `.rl` file is the case file.** Every investigation, finding (with the records that prove it and the later sales that rest on it) and human review decision is written into the Relate graph, so *every finding ever raised on this lot* is a Cypher query and a reviewer's decision survives between sessions. Two persistent stores ship: the demo house and 74 anonymised real lots.
- **Relate full-text search for name variants.** The 30 false alarms on real records were all the same person spelled differently. A fuzzy full-text index over the earlier buyers' names pre-sorts them as *probable same party* (stored in the graph as `PROBABLY_SAME` edges): 29 of 30 in cross-validation versus 27 for the Gemini annotation, with 2 of 45 real breaks wrongly sorted in both. Deterministic, no AI call, and it never clears a flag: the rules still decide. The app's *Names* section runs it live on Relate WebAssembly in the browser, on invented names.
- **Ablations.** Switch one part off and rerun 138 cases: without the six power-of-attorney rules 44 cases are wrongly called clean; without the `FOLLOWS` walk 211 later owners are never told they are affected; without the second date the register window cannot be represented; read once instead of twice, poor photos give 4 silent wrong verdicts instead of 2.
- **Honest inconclusive verdicts.** A gap or missing document stops a check from deciding, and the answer names the missing record instead of guessing.
- **Real records.** The unchanged engine checked **30,803 real deeds** (about 10,000 properties) from New York's public ACRIS register and Philadelphia's transfer records. 90% of links match; every kind of flag is labelled, from register spelling variants to foreclosures, and about 1 break in 5 has no record anywhere in the public register of how the seller acquired the property. Real data also exposed bugs in our name matching and one impossible date in the register, now handled and tested. All anonymised and browsable in the app's Real tab.
- **Paste a dossier.** Paste deeds, titles, liens and powers of attorney in any wording; a reader extracts the facts, the rule engine decides, and the same proof trail appears. On messy wording a pattern-matching reader gets 17.5% right and Gemini gets 100% (held-out, 3 repeats), and nothing unreadable is ever called clean.
- **Scanned documents.** Upload a PDF or phone photo; a vision model transcribes it (stamps and handwritten notes included) and reports how sure it is. If a verdict rests on a record read with low confidence, the answer says which page to check. The model's own confidence turned out unreliable (it flagged none of its misreads), so every scan is now read twice and any record where the two reads disagree is flagged. Benchmarked on synthetic scans (40 held-out cases per tier): clean PDFs and phone photos 100% correct; poor photos 95–97.5% across two runs, with the double read catching 2–3 of 5 misreads at about 1 in 40 false alarms. A misread both reads share is still missed, and in one of the two runs that produced a defective chain called clean, so bad photos are not safe yet.
- **MCP server.** Any MCP client (Claude Desktop, Claude Code) can call the engine: its own model reads the documents, our deterministic engine decides, and every cited record comes back with its exact text.
- **Side-by-side race.** A document-only agent next to the rule-backed agent, from recorded runs.
- **An overview page.** `demo/index.html` explains the problem, the five-step pipeline, the two-date idea and the benchmark with live, animated examples; the app is `demo/app.html`.
- **Show me the graph.** The app shows each case as the graph Relate holds: every rule's exact Cypher with the rows it returns, a walk along the chain, replay of the history, and *remove a relationship* to watch the verdict change. A 60-second guided tour, a section bar and a *Run it live on Relate* button make it easy to follow.
- **Properties and vehicles.** Twelve property rules and six vehicle rules (not the titled owner, unreleased lien, a salvage brand dropped from a later title, an odometer that runs backwards) on the same graph model.

## Does the graph help? A benchmark, with the losses reported

80 synthetic cases (60 property, 20 vehicle) from a fixed seed, with the planted errors published in `answer_key.json`. On the 40 held-out cases, four arms use the same model and the same evidence:

| Arm | Accuracy | Defective chains called clean |
|---|---|---|
| A: documents only (3 repeats) | 55.8% | 34.7% |
| B: graph, agent writes its own Cypher (3 repeats) | 54.2% | 33.3% |
| C: graph + rule-engine tools (3 repeats) | 100% | 0% |
| D: rule engine alone (3 repeats) | 100% | 0% |

**A harder tier** of 40 more held-out cases, written only after the rules were frozen (multi-defect chains, sound chains that look suspicious, missing records under a 'title is clear' summary, powers that do not cover a sale, contradictory filings): documents only 72.5%, graph with its own Cypher 48.3%, graph with the rule engine **100% in all three repeats** (own Cypher: 48.3% over three repeats, 47% of defective chains called clean). Shown a missing record under a 'title is clear' summary, the documents-only agent said clean 18 times out of 18; the rule-backed agent abstained every time and named the missing record.

**A second model family.** Rerun with Gemma 4 26B: documents only 66.7% (held-out) and 77.5% (hard tier, never abstaining on a missing record); graph with the rule engine **100% on both tiers, no defective chain called clean**. The result is not a quirk of one model.

**Cases we did not write.** Another model wrote 48 property files from one-line, plain-English situations, never seeing our rules, record wording or schema. Vestigium end to end (our reader, then the frozen rules) scored **95.8%, called no defective chain clean and abstained on every missing record**; a documents-only agent scored 84.0%, called 12.5% of defective chains clean and missed every unreleased mortgage. Both of Vestigium's misses are audited in the repo: one is our name matcher not expanding "Wm." to "William", the other a case whose answer key is debatable.

**On real records, against blind human labels.** No public register has an answer key, so a person labelled 150 real Philadelphia seller-to-buyer links without seeing the engine's answers. The rule engine caught **all 45 real breaks** (100% recall) with 30 false alarms, every one a typo in the register. Gemini reading the same names was more accurate overall (93.9%) but missed 2 breaks. With the rules deciding and the AI only labelling flags, nothing is missed and 27 of the 30 false alarms arrive marked "probable spelling variant".

A graph by itself did not help; connected context plus deterministic checks did. We say plainly that the rules and the generator were written together (so 100% is a ceiling, not a real-world claim,
which is why Arm D exists), that Arm B is noisy (47.5% to 62.5% across its three repeats), that the original held-out split is a flag, not a time gap (the hard tier is not: its cases were written after the rules were frozen). The generator, answer key, raw answers for every run, full transcripts for 12 showcase cases and a one-command rerun are in the repo.

## How we built it

Relate's embedded Cypher engine (`relate-db`) holds the graph; the demo store is a single persistent file, `vestigium.rl`, that judges can open directly. We use three Relate modes: **single file** (`vestigium.rl`, the demo house, and `vestigium_real.rl`, 74 real lots, so the evidence can be opened and queried: `uv run python -m vestigium.inspect_store`), **in memory** (one isolated graph per investigation or benchmark case, and transactions for *what would fix it*) and **WebAssembly in the browser**. No server is needed for any of them. The rule engine, generator and benchmark harness are Python; the UI is a static page over exported data. Gemini (`gemini-3.5-flash-lite`) powers the agent arms and the readers. Real records come from NYC Open Data (ACRIS) and OpenDataPhilly, anonymised before anything is committed. The project was built with Claude Code.

## Challenges

Free-tier API quotas shaped the benchmark: we paced requests, rotated keys, wrote our own tool loop so every call is counted and capped, and made runs resumable. Testing the harness also caught a bug that would have hidden every tool's
parameters from the model and unfairly hurt Arm B, which is the kind of error a benchmark has to find before it publishes a number.

## What's next

Test scans on real paperwork and true handwriting (so far only synthetic pages), catch the misreads both scan reads share, check liens on real records by linking each satisfaction to its mortgage (ACRIS publishes these references), check liens and authorities on real records too (the real test covers deeds only), add more cities, run the benchmark with a stronger model (the plain-AI baseline is a small model), more repeats and the own-Cypher arm on Gemma, bridge abbreviations like "Wm."/"William" in the name search, and add a second labeller.

**Built with:** Relate (Neo4j), Python, Cypher, Google Gemini, Claude Code
