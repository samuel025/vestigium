// Relate running in the visitor's own browser (Relate compiled to WebAssembly, @relate/relate-wasm, Apache-2.0).
// Builds the case's graph in memory, runs the rules' own Cypher (or the visitor's edited query) and returns rows in the
// same shape the local server returns. Nothing leaves the page. Loaded lazily: the 7 MB engine is fetched on first use.
const WRITE = /\b(create|merge|delete|detach|set|remove|drop|call|load|foreach|index|constraint)\b/i;
const STR = /'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"/g;
const DATES = new Set(["effective", "recorded", "valid_from", "valid_to", "died", "died_recorded"]);

let ready = null;
function load() {
  if (!ready) ready = import("./relate.js").then(async (m) => { await m.default(new URL("./relate_bg.wasm", import.meta.url)); return m.RelateDb; });
  return ready;
}

const wire = (db, q, p) => {
  const r = JSON.parse(db.execute(q, p ? JSON.stringify(p) : null));
  if (r.error) throw new Error(r.error);
  return r;
};

function guard(q) {
  if (!q || !q.trim()) return "Type a query first.";
  if (q.length > 2000) return "Query too long (max 2000 characters).";
  const bare = q.replace(/\/\/[^\n]*/g, "").replace(STR, "''");
  if (bare.trim().replace(/;$/, "").includes(";")) return "One statement at a time.";
  const m = bare.match(WRITE);
  if (m) return "This console is read-only: '" + m[0].toUpperCase() + "' is not allowed.";
  if (!/\b(match|return|with|unwind)\b/i.test(bare)) return "Start with MATCH … RETURN …";
  return null;
}

// a fresh graph per call, so nothing a query does can outlive it
async function build(c, removed) {
  const Db = await load(), db = new Db();
  for (const n of c.nodes) {
    const { label, ...props } = n;
    const sets = Object.keys(props).map((k) => (DATES.has(k) && props[k] ? k + ": date($" + k + ")" : k + ": $" + k)).join(", ");
    wire(db, "CREATE (:" + label + " {" + sets + "})", props);
  }
  for (const r of c.rels) {
    if (removed && r[0] === removed[0] && r[1] === removed[1] && r[2] === removed[2]) continue;
    wire(db, "MATCH (a {id:$a}), (b {id:$b}) CREATE (a)-[:" + r[1] + "]->(b)", { a: r[0], b: r[2] });
  }
  return db;
}

const params = (c) => {
  const a = c.asset || (c.nodes.find((n) => n.label === "Asset") || {}).id;
  return { asset: a, as_of: c.as_of, known: c.as_of };
};

const plain = (v) => (v && typeof v === "object" && !Array.isArray(v) && v.labels ? { _node: v.labels, ...(v.properties || {}) } : v);

const reqs = () => performance.getEntriesByType("resource").length;
let loadedMs = null;

async function run(c, query, removed, limit = 100) {
  const err = guard(query);
  if (err) return { error: err };
  const t0 = performance.now();
  try {
    const first = !ready;
    const tl = performance.now(); await load();
    if (first) loadedMs = Math.round(performance.now() - tl);
    const r0 = reqs(), tb = performance.now();
    const db = await build(c, removed), buildMs = Math.round(performance.now() - tb);
    const tq = performance.now(), r = wire(db, query, params(c)), queryMs = Math.round(performance.now() - tq);
    const cols = r.columns && r.columns.length ? r.columns : r.rows[0] ? Object.keys(r.rows[0]) : [];
    return { columns: cols, rows: r.rows.slice(0, limit).map((row) => Object.fromEntries(Object.entries(row).map(([k, v]) => [k, plain(v)]))),
      truncated: r.rows.length > limit, total: r.rows.length, ms: Math.round(performance.now() - t0), live: true,
      trace: { loadedMs: first ? loadedMs : null, wasmMB: 7.3, nodes: c.nodes.length, rels: c.rels.length - (removed ? 1 : 0), buildMs, queryMs, requests: reqs() - r0 } };
  } catch (e) {
    return { error: "Relate could not run that: " + String(e.message || e).split("\n")[0].slice(0, 160) };
  }
}

// every rule of the pack on one graph -> findings and missing records
async function check(c, rules, removed) {
  const db = await build(c, removed), p = params(c), found = {};
  for (const r of rules) for (const row of wire(db, r.cypher, p).rows) found[r.id + "@" + row.transfer] = { ...row, rule: r.id, kind: r.kind === "gap" ? "gap" : "defect" };
  const vals = Object.values(found);
  return { found, verdict: vals.some((f) => f.kind === "defect") ? "defective" : vals.length ? "inconclusive" : "clean" };
}

// what does the engine say with one relationship gone? same answer shape as the server's /api/remove
async function removeEdge(c, rules, edge) {
  const t0 = performance.now(), before = await check(c, rules), after = await check(c, rules, edge);
  return { verdict: after.verdict, before: before.verdict, ms: Math.round(performance.now() - t0), live: true,
    new: Object.entries(after.found).filter(([k]) => !(k in before.found)).map(([k, f]) => ({ key: k, rule: f.rule, transfer: f.transfer, detail: f.detail, evidence: f.evidence || [], missing: f.missing, kind: f.kind })),
    gone: Object.keys(before.found).filter((k) => !(k in after.found)) };
}

// change one property of one record (e.g. when a power of attorney expires), rebuild the graph and let every rule decide again
async function whatif(c, rules, edits) {
  const t0 = performance.now();
  const c2 = { ...c, nodes: c.nodes.map((n) => { const e = edits.find((x) => x.id === n.id); return e ? { ...n, [e.prop]: e.value } : n; }) };
  const r = await check(c2, rules);
  return { verdict: r.verdict, ms: Math.round(performance.now() - t0),
    findings: Object.values(r.found).map((f) => ({ rule: f.rule, transfer: f.transfer, kind: f.kind, detail: f.detail, missing: f.missing })) };
}

// Relate full-text search with fuzzy matching: which earlier buyer is this seller probably the same person as?
const fuzzyQ = (n) => String(n).toUpperCase().replace(/[^A-Z0-9 ]/g, " ").split(/\s+/).filter((t) => t.length > 1).map((w) => w + "~").join(" ");
async function nameSearch(names, seller) {
  const Db = await load(), db = new Db(), t0 = performance.now(), r0 = reqs();
  names.forEach((n, i) => wire(db, "CREATE (:Party {id:$i, name:$n})", { i: "p" + i, n }));
  wire(db, "CREATE FULLTEXT INDEX party_names FOR (p:Party) ON EACH [p.name]");
  const buildMs = Math.round(performance.now() - t0), q = fuzzyQ(seller);
  if (!q) return { error: "Type a name first." };
  const t1 = performance.now();
  const hits = wire(db, "CALL db.index.fulltext.queryNodes('party_names', $q) YIELD node, score RETURN node.id AS id, node.name AS name, score ORDER BY score DESC LIMIT 5", { q }).rows;
  const queryMs = Math.round(performance.now() - t1);
  // the yardstick: how well each buyer's own name matches itself, so the score does not depend on the size of the index
  const own = (h) => { const r = wire(db, "CALL db.index.fulltext.queryNodes('party_names', $q) YIELD node, score WHERE node.id = $id RETURN score", { q: fuzzyQ(h.name), id: h.id }).rows; return r.length ? r[0].score : 0; };
  const ranked = hits.map((h) => { const o = own(h); return { name: h.name, score: h.score, similarity: o ? h.score / o : 0 }; }).sort((a, b) => b.similarity - a.similarity);
  return { query: q, ranked, trace: { names: names.length, buildMs, queryMs, requests: reqs() - r0 } };
}

window.RelateLive = { run, removeEdge, whatif, nameSearch, warm: load };
window.dispatchEvent(new Event("relatelive"));
