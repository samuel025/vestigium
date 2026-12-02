"""Records the Vestigium demo video: the real app, scripted to Ava's narration (words.json), captured with CDP screencast.
    uv run --with playwright python video/record.py preview     # stills at each cue, to check the framing
    uv run --with playwright python video/record.py record      # the real-time take -> video/frames/ + video/timeline.json
"""
import asyncio, base64, json, os, re, shutil, sys, time
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BASE = f"file://{ROOT}/demo/"
MODE = sys.argv[1] if len(sys.argv) > 1 else "preview"
SHOTS = os.environ.get("SHOTS", "/tmp/claude-1000/-home-samuel-Documents-vestigium/43c95f61-3fef-4f3a-9039-788d90363ee4/scratchpad/shots/pv")
LEAD = 0.8                       # video starts this long before the first word
W = json.load(open(f"{HERE}/words.json"))
TEXT = open(f"{HERE}/narration.txt").read().split()
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
TOK = [norm(w["t"]) for w in W]
def T(phrase, after=0.0, shift=0.0):
    ws = [norm(x) for x in phrase.split()]
    for i in range(len(TOK) - len(ws) + 1):
        if TOK[i:i + len(ws)] == ws and W[i]["start"] >= after: return W[i]["start"] + shift
    raise KeyError(phrase)
END = W[-1]["start"] + W[-1]["dur"]

page = cdp = None; t0 = 0.0; frames = []; state = dict(cap="", cur=(1500, 760)); shot_n = [0]
rt = MODE == "record"

async def D(js, arg=None):
    return await page.evaluate(js) if arg is None else await page.evaluate(js, arg)

async def at(t):
    """Wait until audio-time t (record mode); in preview just give animations a moment."""
    if rt:
        d = t0 + LEAD + t - time.time()
        if d > 0: await asyncio.sleep(d)
        elif d < -0.6: print(f"  late by {-d:.1f}s at audio {t:.1f}")
    else:
        print(f"  @{t:6.1f}s", end="")
        await asyncio.sleep(0.9)

async def snap(name):
    if MODE == "preview":
        os.makedirs(SHOTS, exist_ok=True); shot_n[0] += 1
        await page.screenshot(path=f"{SHOTS}/{shot_n[0]:02d}-{name}.png")

async def wait_ready():
    await page.wait_for_function("window.__d && document.readyState!='loading'"); await asyncio.sleep(0.5)

async def nav(url, extra=""):
    await D("__d.curtain(1,520)"); await asyncio.sleep(0.6)
    await page.goto(url); await wait_ready()
    if extra: await D(extra)
    await D("([x,y])=>__d.cursor(x,y,{instant:true})", list(state["cur"])); await D("t=>__d.cap(t)", state["cap"])
    await asyncio.sleep(0.25); await D("__d.curtain(0,850)")

async def rect(target):
    return await D("t=>__d.rect(t)", target)

async def spot(target, **o):
    ok = await D("([t,o])=>__d.spot(t,o)", [target, o])
    if not ok: print("  !! spot target not found:", target)
    return ok

async def glide(target, click=False, hover=False, dur=0.8, dx=0.5, dy=0.5, fake=False):
    r = await rect(target)
    if not r: print("  !! glide target not found:", target); return
    x, y = r["left"] + r["width"] * dx, r["top"] + r["height"] * dy
    if not (20 < y < 1060):
        print("  (off-screen, clicking via JS)", target)
        if click and isinstance(target, str): await D("s=>document.querySelector(s).click()", target)
        return
    state["cur"] = (x, y); await D("([x,y])=>__d.cursor(x,y)", [x, y]); await asyncio.sleep(dur if rt else 0.4)
    await page.mouse.move(x, y, steps=3)
    if click:
        await D("__d.click()")
        if not fake: await page.mouse.click(x, y)
    return x, y

# --- cards -------------------------------------------------------------------------------------------
def lines(items):   # items: list of (html, margin_top)
    return "".join(f'<div class="d_ln" style="margin-top:{m}px">{h}</div>' for h, m in items)

QUOTE1 = '<div><div class="d_eyebrow" style="margin-bottom:30px">the title summary says</div><div class="d_big">&ldquo;Title is clear.&rdquo;</div></div>'
QUOTE2 = '<div><div class="d_eyebrow" style="margin-bottom:30px">but somewhere in the chain</div><div class="d_big">one sale <span style="color:#ff6363">was never valid.</span></div></div>'
MCP = ('<div class="d_win"><div class="d_bar"><i></i><i></i><i></i><span style="margin-left:12px">your AI assistant &middot; Vestigium over MCP</span></div><div class="d_body">' + lines([
    ('<span class="d_c">$</span> <span class="d_w">claude mcp add vestigium -- uv run python -m vestigium.mcp_server</span>', 0),
    ('<span class="d_g">&#10003;</span> connected', 6),
    ('<span class="d_k">You</span>     Can I rely on this title? Here are the documents.', 30),
    ('<span class="d_k">Claude</span>  reads the records, then calls <span class="d_w">check_records</span>', 8),
    ('<span class="d_r">DEFECTIVE</span>  <span class="d_w">PROP-AUTH</span> &middot; sale T5', 30),
    ('proof                  <span class="d_w">P5 &middot; PAU</span> <span class="d_c">(2 of 18 records)</span>', 6),
    ('later_sales_affected   <span class="d_w">T6 T7 T8 T9 T10 T11 T12</span>', 6),
]) + '</div></div>')
PACK = ('<div class="d_win"><div class="d_bar"><i></i><i></i><i></i><span style="margin-left:12px">packs/example-state.toml &middot; a jurisdiction&rsquo;s law, no Python</span></div><div class="d_body" style="font-size:23px;min-height:470px">' + lines([
    ('<span class="d_k">name</span>    = <span class="d_s">"example-state"</span>', 0),
    ('<span class="d_k">extends</span> = <span class="d_s">"property"</span>', 0),
    ('<span class="d_c">[[rule]]</span>', 14),
    ('<span class="d_k">id</span>   = <span class="d_s">"EX-LATE-RECORDING"</span>', 0),
    ('<span class="d_k">text</span> = <span class="d_s">"Deed recorded more than 90 days after signing"</span>', 0),
    ('<span class="d_k">cypher</span> = <span class="d_c">&#39;&#39;&#39;</span>', 0),
    ('  <span class="d_w">MATCH</span> (t:Transfer)-[:MOVES]-&gt;(:Asset {id:$asset})', 0),
    ('  <span class="d_w">WHERE</span> t.recorded &gt; t.effective + duration(<span class="d_s">\'P90D\'</span>)', 0),
    ('  <span class="d_w">RETURN</span> t.id <span class="d_w">AS</span> transfer, &hellip; <span class="d_c">&#39;&#39;&#39;</span>', 0),
    ('<span class="d_g">&#10003;</span> checked on a read-only Relate store &middot; <span class="d_w">14 of 118</span> demo verdicts change', 26),
]) + '</div></div>')
END_CARD = ('<div style="text-align:center"><svg width="120" height="92" viewBox="0 0 22 17" style="margin-bottom:34px"><rect x="1.5" y="3" width="7" height="9" rx="2" fill="none" stroke="#e6e6e6" stroke-width="1.2"/><rect x="13.5" y="3" width="7" height="9" rx="2" fill="none" stroke="#e6e6e6" stroke-width="1.2"/><path d="M9.6 10.7L12.4 4.3" stroke="#ff6363" stroke-width="1.5" stroke-linecap="round"/></svg>'
            '<div class="d_big" style="font-size:120px">Vestigium</div><div style="font:500 36px Inter;color:#b9b9ba;margin-top:26px">The AI reads. <span style="color:#fff">The rules decide.</span></div>'
            '<div style="margin-top:62px;display:flex;gap:18px;justify-content:center;font:500 22px \'Geist Mono\',monospace;color:#cfcfd0"><span style="padding:12px 24px;border-radius:99px;box-shadow:0 0 0 1px #3a3b3e;background:#0b0c0e">vestigium-demo.vercel.app</span><span style="padding:12px 24px;border-radius:99px;box-shadow:0 0 0 1px #3a3b3e;background:#0b0c0e">github.com/samuel025/vestigium</span></div>'
            '<div class="d_eyebrow" style="margin-top:44px">built on Relate by Neo4j</div></div>')

# --- the script --------------------------------------------------------------------------------------
# Every scene is pre-timed: the cursor move / scroll starts BEFORE the cue so the spotlight lands on the word.
async def script():
    SO = lambda: D("__d.spotOff()")
    TAB = lambda r: f'.tab[data-tab="rule:{r}"]'
    # ---- S1 hero ---------------------------------------------------------------------------------
    await D("__d.curtain(0,1100)"); await snap("hero")
    await at(T("title summary", shift=-0.2)); await D("h=>__d.card(h)", QUOTE1); await snap("quote1")
    await at(T("But somewhere", shift=-0.1)); await D("h=>__d.card(h)", QUOTE2); await snap("quote2")
    await at(T("Vestigium finds")); await D("__d.cardOff()")
    await at(T("Vestigium finds", shift=-1.2)); await glide({"text": "Investigate it", "sel": "a,button"}, dur=1.0)
    await at(T("Vestigium finds", shift=0.4)); await D("__d.click()"); await snap("click-investigate")
    await nav(BASE + "app.html?case=prop-014"); await snap("app-top")

    # ---- S2 where it breaks, what proves it -------------------------------------------------------------
    await at(T("rebuilds the ownership", shift=0.3)); await spot("#chaincard", label="the ownership chain &middot; one sale at a time", lpos="top", pad=8); await snap("chain")
    await at(T("checks every past", shift=-0.1)); await spot("#qa", label="the verdict first", pad=10); await snap("answer")
    await at(T("Here the chain breaks", shift=-1.3)); await SO(); await glide("#g1", click=True, dur=0.8)
    await asyncio.sleep(0.15); await D("__d.scrollTo('#chaincard', 340, 800)")
    await spot(".tb.bad", color="red", label="sale <b>T5</b> &middot; PROP-AUTH", lpos="top", pad=10); await snap("t5")
    await at(T("An agent signed")); await spot("#attach .chipx.hot", color="red", label="power of attorney <b>ended 17 Jan 2019</b>", lpos="top", pad=8); await snap("poa-pill")
    await at(T("proof isn't", shift=-1.0)); await SO(); await glide("#g2", click=True, dur=0.8)
    await asyncio.sleep(0.15); await D("__d.scrollTo('#proofcard', 100, 900)")
    await at(T("two records out", shift=-0.2)); await spot(".proofnote", color="green", label="<i>2 of 18</i> records &middot; the other 16 can go", lpos="left", pad=8); await snap("minproof")
    await at(T("the deed and")); await spot([{"sel": "#evidence .pass", "nth": 0}, {"sel": "#evidence .pass", "nth": 1}], color="green", label="quoted word for word", lpos="left", pad=8); await snap("passages")

    # ---- S3 the five authority rules, and the damage ----------------------------------------------------
    await at(T("It asks what a title", shift=-1.5)); await SO(); await D("__d.scrollTo('#cytabs', 300, 1000)")
    await spot(["#cytabs", ".cygrid"], label="five rules &middot; five questions", lpos="top", pad=8); await snap("rules")
    for phrase, rule, lab, col in [("Was the power in force", "PROP-AUTH", "was it in force that day? <b>no</b>", "red"), ("Did the seller actually", "PROP-AUTH-PRINCIPAL", "did the seller grant it? <i>yes</i>", "green"),
                                   ("Does it cover selling", "PROP-AUTH-SCOPE", "does it cover selling? <i>yes</i>", "green"), ("Was it revoked", "PROP-AUTH-REVOKED", "was it revoked? <i>no</i>", "green")]:
        await at(T(phrase, shift=-0.45)); await glide(TAB(rule), click=True, dur=0.5); await asyncio.sleep(0.25 if rt else 0.2)
        await spot(["#cytabs", ".cygrid"], color=col, label=lab, lpos="top", pad=8); await snap("q-" + rule)
    await at(T("And one bad sale", shift=-0.6)); await SO(); await D("document.getElementById('gD').click()")
    await asyncio.sleep(0.2); await D("__d.scrollTo('#chaincard', 170, 900)")
    await at(T("seven later owners", shift=-0.3)); await spot(".affnote", color="red", label="<b>7 later sales</b> rest on T5", lpos="left", pad=8); await snap("later")

    # ---- S4 two kinds of time ---------------------------------------------------------------------
    await at(T("There are even two", shift=-0.9)); await SO(); await D("document.getElementById('g3').click()")
    await asyncio.sleep(0.2); await D("__d.scrollTo('#timecard', 110, 900)")
    await spot("#timecard", label="two kinds of time", lpos="top", pad=6); await snap("time")
    await at(T("Sale five was signed")); await spot("#ttnote", label="legally true <b>1 May</b> &middot; on the register <b>4 May</b>", lpos="top", pad=8); await snap("ttnote")
    await at(T("so anyone checking")); await spot("#heat", label="the verdict for every pair of dates", lpos="left", pad=8)
    await at(T("was told the chain was clean", shift=-0.1)); await spot(".tlrow", color="green", label="1 May &middot; not yet filed &rarr; <i>clean</i>", lpos="top", pad=8); await snap("clean-pair")
    await at(T("what could be known"))
    await D("()=>{const k=cur.kdates.indexOf('2019-05-04');step=k;vstep=idxLE(cur.vdates,'2019-05-01');LOCK=false;syncSliders();render()}")
    await spot(".tlrow", color="red", label="4 May &middot; on the register &rarr; <b>defective</b>", lpos="top", pad=8); await snap("defective-pair")

    # ---- S5 the graph -----------------------------------------------------------------------------------
    await at(T("All of this lives", shift=-0.9)); await SO(); await D("__d.scrollTo('#graphcard', 90, 1100)")
    await at(T("All of this lives", shift=0.5)); await spot("#labsvg", label="the same case, as Relate holds it", lpos="top", pad=6); await snap("graph")
    await at(T("every rule is", shift=-0.7)); await SO(); await D("__d.scrollTo('.cygrid', 380, 1000)")
    await at(T("every rule is", shift=0.4)); await spot(".cygrid", label="plain Cypher &middot; the exact query the engine runs", lpos="top", pad=8); await snap("cypher")
    await at(T("Hover to see", shift=-1.1)); await SO(); await D("__d.scrollTo('#labsvg', 210, 900)")
    await glide('#labsvg .n[data-n="T5"] rect:not(.pulse)', hover=True, dur=0.8); await snap("hover")
    await at(T("Replay the history", shift=-0.4)); await glide("#rpbtn", click=True, dur=0.6, fake=True)
    await D("""()=>{const flip=G.dates.indexOf('2019-05-04'),step=ms=>new Promise(r=>setTimeout(r,ms));(async()=>{for(let i=0;i<G.dates.length;i++){rpGo(i);await step(i<flip?210:i===flip?650:40)}rpGo(G.dates.length)})()}""") if rt else await D("rpGo(G.dates.indexOf('2019-05-04'))")
    await snap("replay")
    await at(T("Send a shockwave", shift=-0.5))
    if rt: await page.wait_for_function("G.t===null", timeout=4000)
    await glide("#dmgbtn", click=True, dur=0.6); await snap("damage")
    await at(T("Or delete one", shift=-0.4)); await D("()=>{const k=labBreakKey();$('rmsel').value=k;L.edge=k;L.node=null;labInspect();labDraw()}")
    await glide("#rmgo", click=True, dur=0.6); await D("()=>labRemove($('rmsel').value)")
    await asyncio.sleep(0.3 if rt else 0.4); await spot("#labsvg", color="amber", label="T5 &rarr; AU1 removed &middot; the verdict becomes <b>inconclusive</b>", lpos="top", pad=6); await snap("cut")
    await at(T("tells you exactly", shift=-0.3)); await SO(); await D("__d.scrollTo('#labres', 560, 900)")
    await spot("#labres", color="amber", label="the missing record is named &middot; nobody is accused", lpos="top", pad=10); await snap("removed")

    # ---- S6 reads anything, MCP, vehicles --------------------------------------------------------------
    await at(T("And it works on whatever", shift=-0.6)); await SO(); await nav(BASE + "index.html#intake")
    await D("__d.scrollTo('#intake', 40, 100)"); await snap("intake")
    await at(T("Paste deeds")); await spot(".modes .card:nth-child(1)", label="paste it", lpos="top", pad=6)
    await at(T("upload a PDF")); await spot(".modes .card:nth-child(2)", label="upload it", lpos="top", pad=6)
    await at(T("phone photo")); await spot(".modes .card:nth-child(3)", label="photograph it", lpos="top", pad=6); await snap("photo")
    await at(T("a reader copies", shift=-0.6)); await SO(); await D("__d.scrollBy(380, 900)")
    await at(T("a reader copies", shift=0.5)); await spot("#rd2", color="green", label="messy wording &middot; <i>17.5% &rarr; 100%</i> with the reader", lpos="top", pad=8); await snap("messy")
    await at(T("It never decides", shift=0.4)); await SO(); await D("h=>__d.card(h,{cls:'dark'})", MCP); await D("__d.type('.d_win .d_ln', 290)") if rt else await D("__d.type('.d_win .d_ln', 20)"); await snap("mcp")
    await at(T("and it works on vehicles", shift=0.2)); await D("__d.cardOff()"); await nav(BASE + "app.html?case=veh-010"); await snap("vehicle-top")
    await at(T("titled owners")); await spot("#qa", label="vehicles &middot; same engine, same proof", lpos="top", pad=10)
    await at(T("salvage brands")); await spot(".tb.bad", color="red", label="a salvage brand <b>dropped</b> from a later title", lpos="top", pad=10)
    await at(T("odometers that run", shift=-0.2)); await D("pick('veh-004')"); await asyncio.sleep(0.4)
    await spot("#qa", label="an odometer that <b>runs backwards</b>", lpos="top", pad=10); await snap("odo")

    # ---- S7 benchmark -------------------------------------------------------------------------------------
    await at(T("The AI only reads", shift=-0.9)); await SO(); await nav(BASE + "index.html#proof")
    await D("__d.scrollTo('#bench', 120, 100)"); await snap("bench")
    await at(T("Give an AI agent")); await spot("#bench", label="same model &middot; same evidence", lpos="top", pad=10)
    await at(T("it goes from", shift=-0.2)); await spot("#bench > :nth-child(2)", label="documents only &middot; <b>55.8%</b>", lpos="top", pad=12)
    await at(T("to a hundred percent")); await spot("#bench > :nth-child(4)", color="green", label="with the rule engine &middot; <i>100%</i> &middot; 0 defective chains called clean", lpos="top", pad=10); await snap("bench100")
    await at(T("That held on", shift=-0.7)); await SO(); await D("__d.scrollBy(620, 1000)")
    await at(T("That held on", shift=0.5)); await spot(".honest", label="two model families &middot; an independent author", lpos="top", pad=10); await snap("honest")
    await at(T("Reading documents alone")); await spot({"text": "THE SHARPEST RESULT", "sel": "i,h3", "closest": ".card"}, color="red", label="a missing record called &ldquo;clean&rdquo; <b>18 of 18</b>", lpos="top", pad=8); await snap("sharpest")

    # ---- S8 real records ------------------------------------------------------------------------------------
    await at(T("On thirty thousand", shift=-1.5)); await SO(); await nav(BASE + "index.html#real")
    await D("__d.scrollTo('#real', 40, 100)"); await snap("real")
    await at(T("On thirty thousand", shift=0.3)); await spot("#real .stats", label="real public deeds &middot; New York and Philadelphia", lpos="top", pad=8)
    await at(T("it caught all", shift=-1.3)); await SO(); await D("__d.scrollBy(480, 900)")
    await at(T("it caught all", shift=-0.2)); await spot({"text": "Checked against a person, not ourselves", "sel": "h3", "closest": ".card"}, color="green", label="blind test &middot; <i>45 of 45</i> real breaks caught", lpos="top", pad=8); await snap("blind")
    await at(T("hundreds of sales", shift=-1.1)); await SO(); await D("__d.scrollBy(-480, 800)")
    await at(T("hundreds of sales", shift=-0.1)); await spot("#real .stats > :nth-child(3)", color="amber", label="<b>445</b> sales with no record of how the seller got it", lpos="top", pad=8); await snap("445")

    # ---- S9 rule pack, end -----------------------------------------------------------------------------------
    await at(T("And because title law")); await SO(); await D("h=>__d.card(h,{cls:'dark'})", PACK); await D("__d.type('.d_win .d_ln', 420)") if rt else await D("__d.type('.d_win .d_ln', 20)"); await snap("pack")
    await at(T("Vestigium. Don't", shift=-0.3)); await D("h=>__d.card(h,{cls:'solid'})", END_CARD); await snap("end")
    await at(END + 3.2)

# --- recording plumbing -------------------------------------------------------------------------------
async def captions():
    chunks, cur = [], []
    for i, tok in enumerate(TEXT):
        cur.append(i)
        if tok[-1] in ",.?:" and len(cur) >= 3 or len(cur) >= 9: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for k, ch in enumerate(chunks):
        a = W[ch[0]]["start"]; txt = " ".join(TEXT[i] for i in ch); txt = txt.rstrip(",")
        await at(a - 0.05); state["cap"] = txt
        try: await D("t=>__d.cap(t)", txt)
        except Exception: pass
    await at(END + 0.3); state["cap"] = ""
    try: await D("__d.cap('')")
    except Exception: pass

async def main():
    global page, cdp, t0
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--hide-scrollbars"])
        ctx = await b.new_context(viewport={"width": 1920, "height": 1080})
        await ctx.add_init_script(path=f"{HERE}/director.js")
        page = await ctx.new_page(); cdp = await ctx.new_cdp_session(page)
        async def on(ev):
            frames.append((ev["metadata"]["timestamp"], ev["data"]))
            try: await cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception: pass
        cdp.on("Page.screencastFrame", lambda ev: asyncio.ensure_future(on(ev)))
        page.on("pageerror", lambda e: print("  page error:", str(e)[:160]))
        await page.goto(BASE + "index.html"); await wait_ready(); await asyncio.sleep(1.0)
        if rt: await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 93, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        t0 = time.time(); print("t0", t0)
        tasks = [asyncio.ensure_future(script())]
        if rt and os.environ.get("CAPTIONS"): tasks.append(asyncio.ensure_future(captions()))   # off by default: captions cover the UI
        await asyncio.gather(*tasks)
        if rt:
            await cdp.send("Page.stopScreencast"); await asyncio.sleep(0.3)
            out = f"{HERE}/frames"; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
            meta = []
            for i, (ts, data) in enumerate(frames):
                open(f"{out}/{i:06d}.jpg", "wb").write(base64.b64decode(data)); meta.append(ts)
            json.dump(dict(t0=t0, lead=LEAD, ts=meta, end=END), open(f"{HERE}/timeline.json", "w"))
            print(len(frames), "frames,", round(meta[-1] - meta[0], 1), "s")
        await b.close()
asyncio.run(main())
