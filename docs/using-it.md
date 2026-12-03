# Using it: the app, the graph lab, MCP and the code

Everything about running and extending Vestigium: the graph lab, connecting it to your own AI assistant over MCP, running it locally, and where the code lives.

[← back to the README](../README.md)

## The graph, live

![The graph lab: hover a sale to see its neighbours and the rule that fired, replay the history, show the damage, remove a relationship](img/graph-lab.png)

The app shows the case as the graph Relate actually holds. Click any transfer, party or line to inspect it; **Walk the chain** traverses `FOLLOWS` from the newest transfer back to the root, checking each link and each signing authority. Every rule has a tab with its exact Cypher and the rows it returns on this case; click a row to light up the nodes it matched. You can edit a query and run your own (on a throwaway Relate store opened read-only, so any write is refused by Relate itself; needs `uv run python -m vestigium.serve`).

The strongest demo: select a `FOLLOWS`, `ACTED_UNDER` or `CLEARED_BY` line and **remove it**. On a clean chain, dropping one `FOLLOWS` makes `PROP-GAP` fire and the verdict turns *inconclusive*; on `prop-014`, dropping the authority link replaces the `PROP-AUTH` defect with `PROP-AUTH-MISSING`. The engine reports what is now missing instead of guessing. Outcomes for every removable relationship of all 80 cases are precomputed, so this works on static hosting too. Deep links: `app.html?case=prop-014&remove=T5>ACTED_UNDER>AU1`, `&walk=1`, `&graph=1`, `&tab=rule:PROP-GAP`.

## Use it from your own agent (MCP)

`vestigium/mcp_server.py` serves the engine over the Model Context Protocol, so Claude Desktop, Claude Code or any MCP client can investigate a chain. Your model *reads* the documents and sends structured
records; the server *decides* with the deterministic rule engine and returns the verdict, rule ids, and the exact text of every cited record. Tools are read-only and need no API key: `rules`, `list_cases`,
`read_dossier`, `check_case` (with `as_of` / `known` dates), and `check_records` (a dossier your model has read). Invalid input is rejected, not guessed at.

```bash
claude mcp add vestigium -- uv run --directory /path/to/vestigium python -m vestigium.mcp_server
# Claude Desktop: add {"command": "uv", "args": ["run", "--directory", "/path/to/vestigium", "python", "-m", "vestigium.mcp_server"]} under mcpServers
```

Then ask: *"Use vestigium to check the dossier for prop-014 and explain the verdict."* A test drives it over a real stdio MCP connection (`tests/test_mcp.py`). This serves the *rule engine*; it is not Relate's own
`relate serve` MCP endpoint for the `.rl` store, which we did not test.

## Running it locally: details

See *How to use it* in the [README](../README.md#setup-and-run) for the commands. Inspect the persistent store with any Relate client:

```python
import relate; db = relate.connect("vestigium.rl")
db.execute("MATCH (t:Transfer)-[:ACTED_UNDER]->(a:Authority) RETURN t.id, a.agent, a.valid_to").data()
```

Everything runs offline except the LLM parts (benchmark arms A to C, the Gemini reader, scan reading) and the one-off download of the real NYC records. `uv run python -m vestigium.serve` serves the UI, the paste and upload endpoints, and the graph lab's custom-query endpoint; `cd demo && python3 -m http.server 8000` serves the static pages only.

## Layout

```
vestigium/rules.py        the 18 rules (Cypher), frozen   vestigium/engine.py       load graph, run checks, verdict (frozen)
vestigium/packs.py        jurisdiction rule packs (TOML)  vestigium/whatif.py       "what would fix it" (Relate transaction, rolled back)
vestigium/ledger.py       investigations, findings and reviews kept in the graph
vestigium/namesearch.py   Relate full-text fuzzy search for register name variants
vestigium/ablate.py       switch one part off, measure what breaks
vestigium/generator.py    seeded cases + answer key       vestigium/proof.py        minimal proof sets
vestigium/metamorphic.py  invariance + fresh-seed checks  vestigium/dossier.py      full-fidelity dossier text
vestigium/extract.py      readers (regex, Gemini) + graph assembler
vestigium/intake.py       paste a dossier -> verdict      vestigium/scan.py         PDFs and photos -> text + confidence
vestigium/mcp_server.py   MCP tools                      vestigium/serve.py        local server: UI + paste + upload
vestigium/arms.py         benchmark arms A-D              vestigium/bench.py        scoring + report (resumable)
vestigium/indep.py        independent-author benchmark    vestigium/real_bench.py   blind-label benchmark on real records
vestigium/intake_bench.py extraction benchmark            vestigium/scan_bench.py   scan benchmark (resumable)
vestigium/graphlab.py     read-only Cypher, remove-a-relationship experiments
vestigium/acris.py        real NYC deeds (ACRIS)          vestigium/philly.py       real Philadelphia deeds
vestigium/build_store.py  builds vestigium.rl             vestigium/build_real_store.py   builds vestigium_real.rl
vestigium/inspect_store.py  open and query the .rl files  vestigium/llm.py          Gemini wrapper: key rotation, pacing, tool loop, vision
demo/index.html           overview / landing page         demo/app.html             the app (tour, live Relate, Names search)
demo/relate/              Relate compiled to WebAssembly  demo/data.js, bench.js, real.js   exported data (real.js: the anonymised real lots)
vestigium.rl              persistent store: the demo house + its ledger     vestigium_real.rl   74 anonymised real lots + their ledger
results/                  raw runs behind every number    answer_key.json           planted errors, all 80 cases
scripts/                  browser-engine parity check     docs/img/                 screenshots
```



## The investigation ledger

Verdicts are kept in the Relate graph, next to the records they are about (`vestigium/ledger.py`; it only adds nodes and never touches the frozen rules).

```
(:Investigation {seq, as_of, known, verdict}) -[:OF]-> (:Asset)
(:Investigation) -[:FOUND]-> (:Finding {rule, kind, transfer, detail, missing})
(:Finding) -[:ON]-> (:Transfer)         the sale the rule flagged
(:Finding) -[:PROVED_BY]-> (:Passage)   the exact records that prove it
(:Finding) -[:AFFECTS]-> (:Transfer)    every later sale that rests on it
(:Review {decision, note, by, at}) -[:ABOUT]-> (:Finding)
```

```bash
uv run python -m vestigium.ledger record                       # investigate the store's asset and save the answer
uv run python -m vestigium.ledger history                      # every past investigation on it
uv run python -m vestigium.ledger review PROP-AUTH T5 confirmed "checked the register" --by "A. Reviewer"
uv run python -m vestigium.ledger reviews
uv run python -m vestigium.ledger history --path vestigium_real.rl
```

A review attaches to every recorded finding with the same asset, rule and sale, so it is still there when the lot is investigated again. Because it is all graph, the questions are Cypher: `MATCH (f:Finding)-[:PROVED_BY]->(p:Passage) RETURN f.id, p.id`, or, on the real store, `MATCH (i:Investigation)-[:FOUND]->(f:Finding) RETURN f.rule, count(*)` (30 lots break the chain rule, 5 the date rule). `vestigium.rl` is shipped with three investigations of the demo house (the day the broken sale was signed, the day it was filed, today), `vestigium_real.rl` with one per real lot. The hosted app is static and does not write to the files; saving and reviewing is done from the command line or by importing `vestigium.ledger`.
