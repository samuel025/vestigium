// Replays every benchmark case on Relate compiled to WebAssembly (the build the app ships in demo/relate) and compares the findings
// with the Python engine's. Run scripts/wasm_parity.py first.
import fs from "fs";
import { fileURLToPath } from "url";
import init, { RelateDb } from "../demo/relate/relate.js";

await init({ module_or_path: fs.readFileSync(fileURLToPath(new URL("../demo/relate/relate_bg.wasm", import.meta.url))) });
const S = JSON.parse(fs.readFileSync(new URL("wasm_parity.json", import.meta.url)));
const DATES = new Set(["effective", "recorded", "valid_from", "valid_to", "died", "died_recorded"]);
const ex = (db, q, p) => {
  const r = JSON.parse(db.execute(q, p ? JSON.stringify(p) : null));
  if (r.error) throw new Error(r.error + " :: " + q.slice(0, 80));
  return r.rows;
};
const key = (x) => JSON.stringify(x);
const srt = (a) => a.sort((x, y) => (key(x) < key(y) ? -1 : 1));
let ok = 0, bad = [], errs = {}, t0 = Date.now();
for (const c of S.cases) {
  try {
    const db = new RelateDb();
    for (const [label, props] of c.nodes) {
      const sets = Object.entries(props).map(([k, v]) => (DATES.has(k) && v ? k + ": date($" + k + ")" : k + ": $" + k)).join(", ");
      ex(db, "CREATE (:" + label + " {" + sets + "})", props);
    }
    for (const [a, t, b] of c.rels) ex(db, "MATCH (a {id:$a}), (b {id:$b}) CREATE (a)-[:" + t + "]->(b)", { a, b });
    const params = { asset: c.asset, as_of: c.as_of, known: c.as_of };
    const F = [], M = [];
    for (const [id, r] of Object.entries(S.rules[c.pack])) for (const row of ex(db, r.cypher, params)) (r.kind === "gap" ? M : F).push([id, row.transfer]);
    srt(F); srt(M);
    const verdict = F.length ? "defective" : M.length ? "inconclusive" : "clean";
    if (verdict === c.verdict && key(F) === key(c.findings) && key(M) === key(c.missing)) ok++;
    else bad.push(c.id);
  } catch (e) {
    const m = e.message.slice(0, 140);
    errs[m] = (errs[m] || 0) + 1;
    bad.push(c.id);
  }
}
console.log("identical to the Python engine: " + ok + "/" + S.cases.length + " in " + (Date.now() - t0) + " ms", bad.slice(0, 8), errs);
