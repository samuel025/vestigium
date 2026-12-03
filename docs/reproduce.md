# Reproduce each claim

Everything runs from a fresh clone after `uv sync`. "Offline" means no API key and no network. Rows marked **needs a key** use free-tier Gemini and will give similar, not identical, numbers: those models drift, are rate-limited and are not deterministic. Raw runs for every number are committed under `results/`.

| Claim (README) | Command | Needs | Raw result |
|---|---|---|---|
| The demo house is defective at T5, with the proof, the 7 later sales and the fix | `uv run python -m vestigium.cli prop-014` | offline | printed |
| Rule engine 100%, 0 defective chains called clean (arm D) | `uv run python -m vestigium.bench --arms D --split heldout` | offline | `results/heldout.jsonl` |
| Hard tier, written after the rule freeze, 100% | `uv run python -m vestigium.bench --arms D --split hard` | offline | `results/hard.jsonl` |
| The rules were frozen before the hard tier was written | `git log c1f06c0..HEAD -- vestigium/rules.py vestigium/engine.py` (prints nothing) and `shasum -a 256 vestigium/rules.py vestigium/engine.py` against `results/rules_frozen.json` | offline | `results/rules_frozen.json` |
| Plain AI 56%, own-Cypher agent 54%, rules-as-tools 100% | `uv run python -m vestigium.bench --arms D C A B --split heldout --repeats 3` (or `./run_benchmark.sh`) | **a Gemini key** | `results/heldout.jsonl`, `results/hard.jsonl` |
| Same result on a second model family (Gemma) | `VESTIGIUM_MODEL=gemma-4-26b-a4b-it uv run python -m vestigium.bench --arms A C --split hard` | **a Gemini key** | `results/model2_gemma/` |
| 95.8% on 48 cases written by an independent author | `uv run python -m vestigium.indep run && uv run python -m vestigium.indep report` | **a Gemini key** | `results/indep_cases.jsonl`, `indep_runs.jsonl`, `indep_report.json` |
| 1,600 fresh cases and 1,440 invariance checks: 0 misses, 0 failures | `uv run python -m vestigium.metamorphic` | offline | printed |
| Every part earns its place (ablations) | `uv run python -m vestigium.ablate` | offline | `results/ablations.json` |
| Read a scan twice instead of once | `uv run python -m vestigium.scan_bench` | **a Gemini key** | `results/scan_x2/`, `results/scan_lite/` |
| 30,803 real deeds checked | `uv run python -m vestigium.philly fetch --n 10000 && uv run python -m vestigium.philly` (downloads public records; names stay in `data/`, git-ignored) | network | `results/philly_real.json`, `results/acris_real.json` |
| 45 of 45 real breaks against blind human labels | `uv run python -m vestigium.real_bench score` | **the local names and one person's labels**, which are not published | `results/real_bench.json` (counts only) |
| Relate search pre-sorts 29 of 30 register typos | `uv run python -m vestigium.namesearch bench` | **the same local names and labels** | `results/namesearch.json` (counts only) |
| The same method on invented names, in your browser | the app's *Names* section; offline test `uv run pytest tests/test_namesearch.py` | offline | n/a |
| The browser engine reaches the same findings as the Python engine on all 138 cases | `uv run python scripts/wasm_parity.py && node scripts/wasm_parity.mjs` | Node.js | printed |
| The persistent stores, and the investigation ledger inside them | `uv run python -m vestigium.inspect_store [--real]`, `uv run python -m vestigium.ledger history` | offline | `vestigium.rl`, `vestigium_real.rl` |
| 97 tests | `uv run pytest -q` | offline (about 3 minutes) | n/a |

## What cannot be reproduced, and why

- **The real-data labels.** The 150 blind labels were made by one person reading real names, which we do not publish (see the README's limits). The committed files hold counts only, so the 45-of-45 and 29-of-30 results are reported, not rerunnable by a stranger. The method, the code and the scoring are all in the repo, and the name search is shown live on invented names.
- **Exact LLM numbers.** Rerunning the Gemini arms gives similar results, not the same ones (the own-Cypher arm swung between 47.5% and 62.5% across our own three repeats).
- **Relate versions.** The Python code uses `relate-db` 1.2.0 (pinned in `uv.lock`); the browser build in `demo/relate/` is `@relate/relate-wasm` 1.5.0. They gave the same findings on all 138 cases (`scripts/wasm_parity.mjs`); we do not claim they are identical in general.
