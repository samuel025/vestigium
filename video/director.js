/* Director layer: injected into every page of the recording. Spotlights, labels, a gliding cursor, captions, cards.
   The page is zoomed 1.3333 so the UI reads well on video; the overlay is counter-zoomed, so its units are real pixels. */
(() => {
  if (window.__d) return;
  const Z = 1.3333;
  const zoomPage = () => { if (document.documentElement) document.documentElement.style.zoom = Z; };
  zoomPage(); new MutationObserver(zoomPage).observe(document, { childList: true });
  const CSS = `
  html{scroll-behavior:auto!important}
  #__d{position:fixed;left:0;top:0;width:${1920}px;height:${1080}px;zoom:${1 / Z};z-index:2147483000;pointer-events:none;font-family:Inter,system-ui,sans-serif;overflow:hidden}
  #__d *{box-sizing:border-box}
  #__d .d_spot{position:absolute;left:0;top:0;width:10px;height:10px;border-radius:18px;opacity:0;
    box-shadow:0 0 0 200vmax rgba(3,4,6,.68),0 0 0 2px rgba(255,255,255,.92),0 0 70px 8px rgba(255,255,255,.16);
    transition:left .75s cubic-bezier(.65,0,.25,1),top .75s cubic-bezier(.65,0,.25,1),width .75s cubic-bezier(.65,0,.25,1),height .75s cubic-bezier(.65,0,.25,1),opacity .5s,box-shadow .5s}
  #__d .d_spot.red{box-shadow:0 0 0 200vmax rgba(3,4,6,.68),0 0 0 2px rgba(255,99,99,.98),0 0 80px 10px rgba(255,99,99,.30)}
  #__d .d_spot.green{box-shadow:0 0 0 200vmax rgba(3,4,6,.68),0 0 0 2px rgba(89,212,153,.98),0 0 80px 10px rgba(89,212,153,.26)}
  #__d .d_spot.amber{box-shadow:0 0 0 200vmax rgba(3,4,6,.68),0 0 0 2px rgba(232,176,74,.98),0 0 80px 10px rgba(232,176,74,.26)}
  #__d .d_spot.on{opacity:1}
  #__d .d_lab{position:absolute;left:0;top:0;white-space:nowrap;padding:10px 18px;border-radius:9999px;background:rgba(9,10,12,.94);color:#fff;
    font:600 15px 'Geist Mono',ui-monospace,monospace;letter-spacing:.07em;text-transform:uppercase;box-shadow:0 0 0 1px rgba(255,255,255,.2),0 14px 50px rgba(0,0,0,.6);
    opacity:0;transform:translateY(8px);transition:opacity .45s,transform .45s}
  #__d .d_lab.on{opacity:1;transform:none}
  #__d .d_lab b{color:#ff6363;font-weight:600}#__d .d_lab i{font-style:normal;color:#59d499}
  #__d .d_cur{position:absolute;left:0;top:0;width:34px;height:34px;opacity:0;filter:drop-shadow(0 5px 10px rgba(0,0,0,.65));transition:transform .95s cubic-bezier(.4,0,.2,1),opacity .4s}
  #__d .d_cur.inst{transition:opacity .4s}
  #__d .d_rip{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;border:3px solid #fff;opacity:0}
  #__d .d_rip.go{animation:d_rip .7s ease-out}
  @keyframes d_rip{0%{opacity:.9;transform:scale(.3)}100%{opacity:0;transform:scale(2.6)}}
  #__d .d_cap{position:absolute;left:50%;bottom:34px;transform:translateX(-50%);max-width:1360px;padding:13px 28px;border-radius:16px;background:rgba(7,8,10,.78);backdrop-filter:blur(14px);
    color:#f4f4f4;font:500 27px/1.35 Inter,system-ui,sans-serif;text-align:center;opacity:0;transition:opacity .3s;box-shadow:0 0 0 1px rgba(255,255,255,.09),0 18px 60px rgba(0,0,0,.5)}
  #__d .d_cap.on{opacity:1}
  #__d .d_card{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:0;transition:opacity .7s;background:rgba(4,5,6,.62);backdrop-filter:blur(10px)}
  #__d .d_card.dark{background:rgba(4,5,6,.95);backdrop-filter:none}
  #__d .d_card.solid{background:radial-gradient(1100px 600px at 50% 38%,rgba(40,70,160,.28),transparent 65%),radial-gradient(900px 500px at 70% 70%,rgba(255,99,99,.10),transparent 60%),#040506;backdrop-filter:none}
  #__d .d_card.on{opacity:1}
  #__d .d_curtain{position:absolute;inset:0;background:#040506;opacity:1;transition:opacity .7s ease}
  #__d .d_big{font:500 96px/1.05 Inter,system-ui,sans-serif;color:#fff;letter-spacing:-.02em;text-align:center}
  #__d .d_eyebrow{font:500 17px 'Geist Mono',monospace;letter-spacing:.14em;text-transform:uppercase;color:#8a8b8d;text-align:center}
  #__d .d_win{width:1240px;border-radius:22px;background:#07080a;box-shadow:0 0 0 1px #2a2b2e,0 40px 140px rgba(0,0,0,.8);overflow:hidden}
  #__d .d_win .d_bar{display:flex;gap:9px;align-items:center;padding:16px 22px;border-bottom:1px solid #1d1e20;color:#6a6b6c;font:500 15px 'Geist Mono',monospace;letter-spacing:.08em;text-transform:uppercase}
  #__d .d_win .d_bar i{width:12px;height:12px;border-radius:50%;background:#2a2b2e;display:block}
  #__d .d_win .d_body{padding:30px 38px 34px;font:400 25px/1.62 'Geist Mono',ui-monospace,monospace;color:#d6d6d7;white-space:pre-wrap;min-height:420px}
  #__d .d_win .d_body .d_ln{opacity:0;transform:translateY(6px);transition:opacity .5s,transform .5s}
  #__d .d_win .d_body .d_ln.on{opacity:1;transform:none}
  #__d .d_k{color:#9aa4ff}#__d .d_s{color:#8fd9b0}#__d .d_c{color:#6a6b6c}#__d .d_r{color:#ff6363}#__d .d_g{color:#59d499}#__d .d_y{color:#e8b04a}#__d .d_w{color:#fff}
  `;
  const el = (cls, parent, tag = 'div') => { const e = document.createElement(tag); e.className = cls; parent.appendChild(e); return e; };
  let root, spot, lab, cur, rip, cap, card, curtain, curPos = { x: 960, y: 540 }, curT, tk = 0;
  const build = () => {
    if (root || !document.documentElement) return;
    const st = document.createElement('style'); st.textContent = CSS; document.documentElement.appendChild(st);
    root = document.createElement('div'); root.id = '__d'; document.documentElement.appendChild(root);
    spot = el('d_spot', root); lab = el('d_lab', root); cur = el('d_cur', root); rip = el('d_rip', root); cap = el('d_cap', root); card = el('d_card', root); curtain = el('d_curtain', root);
    cur.innerHTML = '<svg viewBox="0 0 34 34" width="34" height="34"><path d="M5 3 L5 27 L11.2 21.4 L15.4 31 L19.6 29.2 L15.4 19.8 L24 19.8 Z" fill="#fff" stroke="#0a0a0a" stroke-width="2" stroke-linejoin="round"/></svg>';
    cur.style.transform = `translate(${curPos.x}px,${curPos.y}px)`;
  };
  build(); new MutationObserver(build).observe(document, { childList: true });

  const findText = (text, sel = '*') => {
    let best = null, bl = 1e9;
    document.querySelectorAll(sel).forEach(e => { if (e.closest('#__d')) return; const t = e.textContent || ''; if (t.includes(text) && t.length < bl && e.getBoundingClientRect().width > 0) { best = e; bl = t.length; } });
    return best;
  };
  const one = t => {
    if (typeof t === 'string') return document.querySelector(t);
    if (t && t.text) { let e = findText(t.text, t.sel); if (e && t.closest) e = e.closest(t.closest); for (let i = 0; e && i < (t.up || 0); i++) e = e.parentElement; return e; }
    if (t && t.nth !== undefined) return document.querySelectorAll(t.sel)[t.nth] || null;
    return null;
  };
  const rectOf = t => {
    if (t && t.w !== undefined && t.x !== undefined) return { left: t.x, top: t.y, width: t.w, height: t.h };
    const list = Array.isArray(t) ? t : [t]; let L = 1e9, T = 1e9, R = -1e9, B = -1e9;
    list.forEach(x => { const e = one(x); if (!e) return; const r = e.getBoundingClientRect(); L = Math.min(L, r.left); T = Math.min(T, r.top); R = Math.max(R, r.right); B = Math.max(B, r.bottom); });
    return L > 1e8 ? null : { left: L, top: T, width: R - L, height: B - T };
  };
  const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

  window.__d = {
    rect: rectOf,
    exists: t => !!rectOf(t),
    spot(t, o = {}) {
      build(); const r = rectOf(t); if (!r) return false; const pad = o.pad ?? 12;
      const x = r.left - pad, y = r.top - pad, w = r.width + pad * 2, h = r.height + pad * 2;
      const fresh = !spot.classList.contains('on');
      if (fresh) { spot.style.transition = 'none'; spot.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px;border-radius:${o.r ?? 18}px;transition:none`; void spot.offsetWidth; }
      spot.className = 'd_spot on ' + (o.color || '');
      spot.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px;border-radius:${o.r ?? 18}px`;
      const my = ++tk;
      if (o.label) {
        lab.innerHTML = o.label; lab.classList.remove('on');
        requestAnimationFrame(() => { if (my !== tk) return;
          const lw = lab.offsetWidth, lh = lab.offsetHeight; let lx = x + w / 2 - lw / 2, ly;
          const pos = o.lpos || 'top';
          if (pos === 'top') ly = y - lh - 16; else if (pos === 'bottom') ly = y + h + 16; else if (pos === 'right') { lx = x + w + 16; ly = y + h / 2 - lh / 2; } else { lx = x - lw - 16; ly = y + h / 2 - lh / 2; }
          if (ly < 10) ly = y + h + 16; if (ly + lh > 1060) ly = y - lh - 16;
          lx = Math.max(16, Math.min(1920 - lw - 16, lx));
          lab.style.left = lx + 'px'; lab.style.top = ly + 'px'; lab.classList.add('on');
        });
      } else lab.classList.remove('on');
      return true;
    },
    spotOff() { tk++; spot.classList.remove('on'); lab.classList.remove('on'); },
    cursor(x, y, o = {}) {
      build(); cur.classList.toggle('inst', !!o.instant); cur.style.opacity = o.hide ? 0 : 1; curPos = { x, y }; clearTimeout(curT); if (!o.hide) curT = setTimeout(() => { cur.style.opacity = 0; }, o.stay || 2600);
      cur.style.transform = `translate(${x}px,${y}px)`;
    },
    click() { rip.style.left = curPos.x + 'px'; rip.style.top = curPos.y + 'px'; rip.classList.remove('go'); void rip.offsetWidth; rip.classList.add('go'); cur.animate([{ scale: 1 }, { scale: .82 }, { scale: 1 }], { duration: 260 }); },
    cap(t) { build(); if (!t) { cap.classList.remove('on'); return; } cap.textContent = t; cap.classList.add('on'); },
    curtain(v, ms = 700) { build(); curtain.style.transitionDuration = ms + 'ms'; curtain.style.opacity = v; },
    card(html, o = {}) { build(); card.className = 'd_card ' + (o.cls || ''); card.innerHTML = html; void card.offsetWidth; card.classList.add('on'); },
    cardOff() { card.classList.remove('on'); },
    reveal(sel, step = 650) { document.querySelectorAll('#__d ' + sel).forEach((e, i) => setTimeout(() => e.classList.add('on'), i * step)); },
    scrollTo(t, desiredTop = 120, ms = 1100) {
      const e = one(t); if (!e) return false; const r0 = e.getBoundingClientRect().top, t0 = performance.now();
      return new Promise(res => { const f = now => { const p = Math.min(1, (now - t0) / ms), want = r0 + (desiredTop - r0) * ease(p), err = e.getBoundingClientRect().top - want;
        window.scrollBy({ top: err / Z, behavior: 'instant' }); if (p < 1) requestAnimationFrame(f); else { const fin = e.getBoundingClientRect().top - desiredTop; window.scrollBy({ top: fin / Z, behavior: 'instant' }); res(true); } }; requestAnimationFrame(f); });
    },
    scrollBy(dy, ms = 1200) {   // dy in viewport px, eased
      const t0 = performance.now(); let done = 0;
      return new Promise(res => { const f = now => { const p = Math.min(1, (now - t0) / ms), tgt = dy * ease(p), d = tgt - done; done = tgt; window.scrollBy({ top: d / Z, behavior: 'instant' }); if (p < 1) requestAnimationFrame(f); else res(true); }; requestAnimationFrame(f); });
    },
    type(sel, ms = 22) {   // typewriter for pre-rendered text spans (.tw)
      const nodes = [...document.querySelectorAll('#__d ' + sel)]; let i = 0;
      return new Promise(res => { const tick = () => { if (i >= nodes.length) return res(true); nodes[i++].classList.add('on'); setTimeout(tick, ms); }; tick(); });
    },
  };
})();
