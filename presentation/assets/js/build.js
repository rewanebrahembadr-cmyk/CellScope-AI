/* CellScope AI — builds the 2D scenes. All numbers are from the final report / master notebook recorded outputs,
   except where a visual is explicitly tagged "Illustrative". */
(function () {
  "use strict";
  const { el, rng, C, microscopy, molecule, glyph, strip, fingerprint, plate, hbars } = window.Vis;
  const $ = id => document.getElementById(id);
  const txt = (parent, x, y, s, a = {}) => { const t = el("text", Object.assign({ x, y, "font-family": "Inter", fill: C.ink2, "font-size": 21 }, a), parent); t.textContent = s; return t; };

  /* ---------- workflow mini-art ---------- */
  (function () {
    const f = $("wf-feat"), R = rng(4);
    for (let i = 0; i < 26; i++) { const h = 30 + R() * 130; el("rect", { x: 14 + i * 7.6, y: 180 - h, width: 5, height: h, rx: 2.5, fill: i % 3 === 0 ? C.dapi : i % 3 === 1 ? "#8E96E6" : C.actin, opacity: .55 + R() * .45 }, f); }
    el("line", { x1: 8, y1: 186, x2: 212, y2: 186, stroke: C.faint, "stroke-width": 2 }, f);
    const m = $("wf-model"); const L = [[40, [50, 110, 170]], [110, [30, 80, 140, 190]], [180, [80, 140]]];
    for (let a = 0; a < 2; a++) L[a][1].forEach(y1 => L[a + 1][1].forEach(y2 => el("line", { x1: L[a][0], y1, x2: L[a + 1][0], y2, stroke: "#B9BDE8", "stroke-width": 1.6 }, m)));
    L.forEach(([x, ys], i) => ys.forEach(y => el("circle", { cx: x, cy: y, r: 12, fill: i === 2 ? C.mito : "#fff", stroke: i === 2 ? C.mito : C.dapi, "stroke-width": 3 }, m)));
    const r = $("wf-rank"); [150, 120, 92, 66, 44].forEach((w, i) => {
      const y = 30 + i * 36; txt(r, 18, y + 18, String(i + 1), { "font-family": "JetBrains Mono", "font-size": 18, fill: i < 3 ? C.ink : C.muted });
      el("rect", { x: 46, y: y, width: w, height: 22, rx: 11, fill: i === 0 ? C.dapi : i === 1 ? "#7C86E4" : i === 2 ? "#A9B0EE" : "#DAD5CB" }, r);
    });
  })();

  /* ---------- data collection ---------- */
  plate($("plate"));
  microscopy($("micro1"), 11, { w: 700, h: 700, cells: 9, r: 120 });
  strip($("strip1"), 5, { w: 1800, h: 116 });
  strip($("strip2"), 9, { w: 1240, h: 80 });

  /* ---------- EDA (recorded label ledger, training split) ---------- */
  hbars($("eda1"), [
    { l: "IC50", v: 1710, t: "1,710", hl: 1, c: C.dapi }, { l: "EC50 + IC50", v: 129, t: "129" }, { l: "EC50", v: 120, t: "120" }
  ], { w: 800, rowH: 64, labelW: 230, max: 1710, fs: 25, vfs: 26 });
  hbars($("eda2"), [
    { l: "ChEMBL", v: 1362, t: "1,362", hl: 1, c: C.mito }, { l: "Guide to Pharmacology + ChEMBL", v: 145, t: "145" }, { l: "ChEMBL + US Patent", v: 73, t: "73" },
    { l: "BindingDB (literature)", v: 65, t: "65" }, { l: "Guide to Pharmacology", v: 59, t: "59" }
  ], { w: 800, rowH: 56, labelW: 382, max: 1362, fs: 22, vfs: 24 });
  (function () {
    const s = $("eda3"); const g = el("g", { class: "bar-anim" }, s);
    [["Training", 1118, 277, "24.8%"], ["Validation", 239, 64, "26.8%"]].forEach(([n, tot, el2, pct], i) => {
      const y = i * 150, W = 740, w = W * tot / 1118;
      txt(g, 0, y + 26, n, { "font-size": 24, fill: C.ink, "font-weight": 500 });
      txt(g, 160, y + 26, `${tot.toLocaleString()} groups`, { "font-family": "JetBrains Mono", "font-size": 18, fill: C.muted });
      el("rect", { x: 0, y: y + 46, width: w, height: 44, rx: 8, fill: "#E7E2D8" }, g);
      const b = el("rect", { class: "bar", x: 0, y: y + 46, width: w * el2 / tot, height: 44, rx: 8, fill: C.actin }, g); b.style.transitionDelay = (.2 + i * .15) + "s";
      txt(g, Math.max(w * el2 / tot, 0) + 14, y + 76, `${el2} with a candidate · ${pct}`, { "font-family": "JetBrains Mono", "font-size": 18, fill: C.ink });
    });
  })();

  /* ---------- preprocessing ---------- */
  (function () {
    const s = $("funnel");
    const defs = el("defs", {}, s); const lg = el("linearGradient", { id: "fg", x1: 0, x2: 1 }, defs);
    el("stop", { offset: 0, "stop-color": "#C9CDF6" }, lg); el("stop", { offset: 1, "stop-color": "#BFE6DD" }, lg);
    el("path", { d: "M0 40 C 400 40, 520 110, 900 110 L 1680 110 L 1680 190 L 900 190 C 520 190, 400 260, 0 260 Z", fill: "url(#fg)", opacity: .8 }, s);
    txt(s, 30, 140, "222,601", { "font-family": "Instrument Serif", "font-size": 84, fill: C.ink });
    txt(s, 30, 186, "aligned wells (all perturbations)", { "font-size": 22, fill: C.ink2 });
    txt(s, 960, 162, "52,382", { "font-family": "Instrument Serif", "font-size": 70, fill: C.ink });
    txt(s, 1190, 140, "compound wells retained", { "font-size": 22, fill: C.ink2 });
    txt(s, 1190, 172, "in 1,596 structural groups", { "font-size": 22, fill: C.ink2 });
    txt(s, 1190, 236, "CRISPR query cohort kept separately (76,629 wells)", { "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted });
  })();
  (function () {
    const d = $("split");
    const parts = [["Training", 36674, 1118, C.dapi], ["Validation", 7734, 239, C.amber], ["Test", 7974, 239, C.actin]];
    const tot = 52382;
    d.innerHTML = `<div class="eyebrow" style="color:var(--ink2);margin-bottom:22px">Split by structural group</div>
      <div style="display:flex;height:54px;border-radius:12px;overflow:hidden">${parts.map(p => `<div style="width:${p[1] / tot * 100}%;background:${p[3]};opacity:.85"></div>`).join("")}</div>
      <div style="display:flex;margin-top:20px">${parts.map(p => `<div style="width:${Math.max(p[1] / tot * 100, 22)}%;padding-right:10px"><div class="num" style="font-size:44px">${p[1].toLocaleString()}</div><div class="small" style="color:var(--ink2)">${p[0]} wells · ${p[2].toLocaleString()} groups</div></div>`).join("")}</div>`;
    // fix widths so they fit: training dominates; use flex for labels
    d.lastElementChild.style.justifyContent = "space-between";
    [...d.lastElementChild.children].forEach(c => c.style.width = "auto");
  })();
  (function () {
    const s = $("groups"); const fam = [C.dapi, C.actin, C.mito, C.amber, "#7C5BC9"];
    const panel = (x0, title, mixed) => {
      const g = el("g", { transform: `translate(${x0},0)` }, s);
      txt(g, 0, 26, title, { "font-size": 22, fill: C.ink, "font-weight": 500 });
      el("line", { x1: 165, y1: 52, x2: 165, y2: 238, stroke: C.faint, "stroke-dasharray": "5 6", "stroke-width": 2 }, g);
      txt(g, 20, 64, "TRAIN", { "font-family": "JetBrains Mono", "font-size": 13, fill: C.muted, "letter-spacing": "2" });
      txt(g, 200, 64, "TEST", { "font-family": "JetBrains Mono", "font-size": 13, fill: C.muted, "letter-spacing": "2" });
      const R = rng(mixed ? 3 : 8); const pts = [];
      fam.forEach((c, f) => {
        const side = mixed ? null : (f < 3 ? 0 : 1);
        for (let k = 0; k < 4; k++) {
          const sd = mixed ? (k % 2) : side;
          const x = sd === 0 ? 30 + R() * 110 : 190 + R() * 110, y = 90 + (mixed ? R() * 140 : (f % 3) * 48 + R() * 30);
          pts.push([x, y, f, sd]); el("circle", { cx: x, cy: y, r: 10, fill: c, opacity: .85 }, g);
        }
      });
      if (mixed) fam.forEach((c, f) => { const a = pts.filter(p => p[2] === f); const l = a.find(p => p[3] === 0), r = a.find(p => p[3] === 1); if (l && r) el("line", { x1: l[0], y1: l[1], x2: r[0], y2: r[1], stroke: C.actin, "stroke-width": 1.6, "stroke-dasharray": "4 4", opacity: .7 }, g); });
      txt(g, 0, 278, mixed ? "Siblings on both sides → leakage" : "Each family stays on one side", { "font-size": 19, fill: mixed ? C.actin : C.mito });
    };
    panel(0, "Random split", true); panel(390, "Structural-group split", false);
  })();

  /* ---------- feature lanes ---------- */
  (function () {
    const mk = (id) => { const s = el("svg", { width: "100%", height: "470", viewBox: "0 0 520 470" }); $(id).appendChild(s); return s; };
    const arrow = (s, y) => { el("line", { x1: 260, y1: y, x2: 260, y2: y + 34, stroke: C.faint, "stroke-width": 2 }, s); el("path", { d: `M252 ${y + 28} L260 ${y + 40} L268 ${y + 28}`, fill: "none", stroke: C.faint, "stroke-width": 2 }, s); };
    // lane 0
    const l0 = $("lane0"); const cv = document.createElement("canvas"); microscopy(cv, 31, { w: 520, h: 520, cells: 7, r: 85 });
    Object.assign(cv.style, { position: "absolute", left: "130px", top: "0", width: "260px", height: "260px", borderRadius: "50%", boxShadow: "0 24px 50px -20px rgba(20,20,40,.5),0 0 0 7px #fff" });
    l0.appendChild(cv); const s0 = mk("lane0"); s0.style.position = "absolute"; s0.style.left = 0; s0.style.top = 0; arrow(s0, 284);
    const st = document.createElement("canvas"); strip(st, 13, { w: 880, h: 90 }); Object.assign(st.style, { position: "absolute", left: "40px", top: "350px", width: "440px", height: "46px", borderRadius: "8px" }); l0.appendChild(st);
    const lb = document.createElement("div"); lb.className = "small mono"; lb.style.cssText = "position:absolute;left:0;right:0;top:410px;font-size:15px"; lb.textContent = "[ 0.12, −0.48, 0.91, … ] × 384"; l0.appendChild(lb);
    // lane 1
    const s1 = mk("lane1"); const m1 = molecule(s1, { x: 268, y: 120, scale: 40, ar: 7.5, bw: 2.6 });
    const c0 = m1.P[1]; el("circle", { cx: c0[0], cy: c0[1], r: 46, fill: "rgba(75,87,209,.07)", stroke: C.dapi, "stroke-width": 1.6, "stroke-dasharray": "4 4" }, s1);
    el("circle", { cx: c0[0], cy: c0[1], r: 86, fill: "none", stroke: C.dapi, "stroke-width": 1.2, "stroke-dasharray": "3 6", opacity: .6 }, s1);
    arrow(s1, 226); fingerprint(s1, { x: 42, y: 278, cols: 64, rows: 24, cell: 5.6, seed: 19 });
    txt(s1, 260, 470, "0 0 1 0 0 0 1 0 … 2,048 bits", { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted });
    // lane 2
    const s2 = mk("lane2"); molecule(s2, { x: 268, y: 120, scale: 40, ar: 7.5, bw: 2.6 }); arrow(s2, 226);
    const g2 = el("g", {}, s2); const sc = 46, ox = 268, oy = 360;
    const MA = [[0, 1], [.866, .5], [.866, -.5], [0, -1], [-.866, -.5], [-.866, .5], [1.82, .81], [2.41, 0], [1.82, -.81], [0, 2], [-1.73, -1], [-1.73, 1], [0, -2], [2.25, 1.78]];
    const el2 = "CCCNCNNCNOOCCC";
    const MB = [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 0], [1, 6], [6, 7], [7, 8], [8, 2], [0, 9], [4, 10], [5, 11], [3, 12], [6, 13]];
    const P = MA.map(([x, y]) => [ox + (x - .7) * sc * .95, oy - y * sc * .5]);
    MB.forEach(([a, b]) => el("line", { x1: P[a][0], y1: P[a][1], x2: P[b][0], y2: P[b][1], stroke: "#B9BDE8", "stroke-width": 2 }, g2));
    P.forEach(([x, y], i) => el("circle", { cx: x, cy: y, r: 10, fill: "#fff", stroke: el2[i] === "N" ? C.dapi : el2[i] === "O" ? C.actin : C.ink2, "stroke-width": 3 }, g2));
    txt(s2, 260, 470, "nodes = atoms · edges = bonds", { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted });
  })();

  /* ---------- KNN ---------- */
  (function () {
    const s = $("knn"); const cx = 470, cy = 380; const R = rng(77);
    const field = el("g", { class: "knn-field" }, s); const lines = el("g", { class: "knn-lines" }, s); const ring = el("g", { class: "knn-ring" }, s);
    const nb = [];
    for (let i = 0; i < 22; i++) {
      const sim = i < 10 ? .88 - i * .035 : .5 - (i - 10) * .03; const d = 90 + (1 - sim) * 420; const a = i * 2.399 + R() * .3;
      const x = cx + Math.cos(a) * d * 1.1, y = cy + Math.sin(a) * d * .78; nb.push({ x, y, sim, top: i < 10 });
    }
    nb.forEach((n, i) => {
      const l = el("line", { x1: cx, y1: cy, x2: n.x, y2: n.y, stroke: C.dapi, "stroke-width": 1 + n.sim * 3, opacity: n.top ? .35 : 0 }, lines);
      const g = glyph(field, n.x, n.y, i + 3, 54, n.top ? C.dapi : "#B7B2A8"); g.setAttribute("class", n.top ? "nb top" : "nb");
    });
    el("ellipse", { cx, cy, rx: 410, ry: 300, fill: "rgba(75,87,209,.04)", stroke: C.dapi, "stroke-width": 1.5, "stroke-dasharray": "6 8" }, ring);
    txt(ring, cx + 300, cy - 268, "k = 10 nearest", { "font-family": "JetBrains Mono", "font-size": 18, fill: C.dapi });
    const q = el("g", {}, s); el("circle", { cx, cy, r: 62, fill: "#fff", stroke: C.ink, "stroke-width": 2 }, q); glyph(q, cx, cy, 2, 70, C.ink);
    txt(q, cx, cy + 96, "new compound", { "text-anchor": "middle", "font-size": 20, fill: C.ink, "font-weight": 500 });
    // right: target votes
    const tv = el("g", { class: "knn-votes", transform: "translate(1120,140)" }, s);
    txt(tv, 0, 0, "Targets of the neighbours", { "font-family": "JetBrains Mono", "font-size": 16, fill: C.muted, "letter-spacing": "2" });
    const tg = [["Target A", 1], ["Target B", .72], ["Target C", .46], ["Target D", .25], ["Target E", .12]];
    tg.forEach(([n, v], i) => {
      const y = 40 + i * 70; txt(tv, 0, y + 30, String(i + 1), { "font-family": "JetBrains Mono", "font-size": 20, fill: i < 3 ? C.ink : C.muted });
      txt(tv, 40, y + 30, n, { "font-size": 24, fill: C.ink });
      el("rect", { x: 200, y: y + 10, width: 330 * v, height: 28, rx: 14, fill: i === 0 ? C.dapi : i < 3 ? "#8E96E6" : "#D6D1C6", class: "vb" }, tv);
    });
    txt(tv, 0, 440, "score = Σ similarity × known candidate", { "font-family": "JetBrains Mono", "font-size": 19, fill: C.ink2 });
    txt(tv, 0, 474, "2,048-bit Morgan fingerprints · Tanimoto similarity", { "font-size": 18, fill: C.muted });
    s.dataset.st = 0;
    const style = document.createElement("style");
    style.textContent = `#knn .knn-lines,#knn .knn-ring,#knn .knn-votes{opacity:0;transition:opacity .9s}
      #knn .nb{transition:opacity .8s}#knn[data-st="0"] .nb.top path,#knn[data-st="0"] .nb.top polyline{stroke:#B7B2A8}
      #knn[data-st="1"] .knn-lines,#knn[data-st="1"] .knn-ring,#knn[data-st="2"] .knn-lines,#knn[data-st="2"] .knn-ring,#knn[data-st="2"] .knn-votes{opacity:1}
      #knn[data-st="1"] .nb:not(.top),#knn[data-st="2"] .nb:not(.top){opacity:.35}
      #knn path,#knn polyline{transition:stroke .8s}`;
    document.head.appendChild(style);
  })();

  /* ---------- fusion ---------- */
  (function () {
    const s = $("fusion"); const gx = 980, gy = 290;
    const src = [["Morphology", "384-d OpenPhenom profile", C.mito, 80], ["Fingerprint", "2,048-bit Morgan", C.dapi, 300], ["Molecular graph", "GNN representation", C.amber, 520]];
    const st = document.createElement("style");
    st.textContent = `#fusion .flow{stroke-dasharray:2 18;stroke-linecap:round;animation:flowdash 1.2s linear infinite}
      @keyframes flowdash{to{stroke-dashoffset:-40}}
      #fusion .w0{animation:w0 6s ease-in-out infinite}#fusion .w1{animation:w1 6s ease-in-out infinite}#fusion .w2{animation:w2 6s ease-in-out infinite}
      @keyframes w0{0%,100%{stroke-width:6}50%{stroke-width:26}}@keyframes w1{0%,100%{stroke-width:30}50%{stroke-width:10}}@keyframes w2{0%,100%{stroke-width:10}50%{stroke-width:20}}`;
    document.head.appendChild(st);
    src.forEach(([n, sub, c, y], i) => {
      el("circle", { cx: 60, cy: y, r: 40, fill: "#fff", stroke: c, "stroke-width": 3 }, s);
      el("circle", { cx: 60, cy: y, r: 14, fill: c, opacity: .85 }, s);
      txt(s, 120, y - 4, n, { "font-family": "Instrument Serif", "font-size": 40, fill: C.ink });
      txt(s, 120, y + 28, sub, { "font-family": "JetBrains Mono", "font-size": 16, fill: C.muted });
      const d = `M420 ${y} C 700 ${y}, 760 ${gy}, ${gx - 120} ${gy}`;
      el("path", { d, fill: "none", stroke: c, opacity: .18, "stroke-width": 30, class: "w" + i }, s);
      el("path", { d, fill: "none", stroke: c, "stroke-width": 5, class: "flow" }, s);
    });
    el("circle", { cx: gx, cy: gy, r: 120, fill: "#fff", stroke: C.ink, "stroke-width": 2 }, s);
    el("circle", { cx: gx, cy: gy, r: 96, fill: "none", stroke: C.faint, "stroke-width": 1, "stroke-dasharray": "3 5" }, s);
    txt(s, gx, gy - 6, "Gate", { "text-anchor": "middle", "font-family": "Instrument Serif", "font-size": 54, fill: C.ink });
    txt(s, gx, gy + 30, "weights per source", { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted });
    el("path", { d: `M${gx + 120} ${gy} L 1420 ${gy}`, stroke: C.ink2, "stroke-width": 5, class: "flow", fill: "none" }, s);
    txt(s, 1440, gy - 8, "Fused profile", { "font-family": "Instrument Serif", "font-size": 40, fill: C.ink });
    txt(s, 1440, gy + 26, "→ target scores", { "font-family": "JetBrains Mono", "font-size": 18, fill: C.muted });
    const cap = el("g", { "data-step": "1" }, s);
    txt(cap, gx, 625, "The gate learns how much to trust each source — compound by compound.", { "text-anchor": "middle", "font-size": 26, fill: C.ink2, "font-weight": 300 });
  })();

  /* ---------- evaluation (recorded) ---------- */
  hbars($("eval1"), [
    { l: "Chemical KNN", v: .305, t: "0.305", hl: 1 },
    { l: "Fusion · linear", v: .102, t: "0.102" },
    { l: "Adaptive gated fusion", sub: "3 seeds", v: .095, t: "0.095", c: "#9FA6EC" },
    { l: "Fusion · MLP", v: .091, t: "0.091" },
    { l: "Chemistry · linear", v: .086, t: "0.086" },
    { l: "Molecular GNN", sub: "3 seeds", v: .034, t: "0.034", c: "#9FA6EC" },
    { l: "Morphology · linear", v: .025, t: "0.025" },
    { l: "OpenPhenom cosine", sub: "baseline", v: .018, t: "0.018" },
    { l: "Random", sub: "baseline", v: .014, t: "0.014" }
  ], { w: 1020, rowH: 64, labelW: 430, max: .32, fs: 25, vfs: 27 });
  (function () {
    const t = $("knntab");
    const rows = [["", "Validation", "Historical test"], ["", "64 compounds", "60 compounds · opened once"], ["Macro AP", "0.305", "0.248"], ["Recall@5", "0.315", "0.313"], ["Recall@10", "0.395", "0.399"], ["MRR", "0.366", "0.313"], ["AP 95% CI", "0.217–0.406", "0.171–0.331"]];
    t.innerHTML = rows.map((r, i) => `<tr style="border-bottom:${i > 1 ? "1px solid var(--line)" : "0"}">${r.map((c, j) => i === 0 ? `<th style="text-align:${j ? "right" : "left"};font:500 15px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding:6px 0">${c}</th>` : i === 1 ? `<td style="text-align:${j ? "right" : "left"};font:400 14px var(--mono);color:var(--faint);padding:0 0 12px">${c}</td>` : `<td style="text-align:${j ? "right" : "left"};padding:16px 0;${j ? `font:400 ${i === 6 ? 26 : 46}px/1 var(--serif);color:${j === 1 && i === 2 ? "var(--dapi)" : "var(--ink)"}` : "font:400 21px var(--sans);color:var(--ink2)"}">${c}</td>`).join("")}</tr>`).join("");
  })();

  /* ---------- error analysis (recorded) ---------- */
  $("err-gap").innerHTML = `<div class="eyebrow" style="color:var(--ink2)">Paired AP difference vs KNN · validation</div>
    <div style="display:flex;gap:70px;margin-top:30px">
      <div><div class="num" style="font-size:104px;color:var(--actin)">−0.271</div><div class="small" style="color:var(--ink);font-size:21px;margin-top:10px">Molecular GNN</div><div class="small mono" style="font-size:14px">95% CI −0.374 to −0.180</div></div>
      <div><div class="num" style="font-size:104px;color:var(--actin)">−0.210</div><div class="small" style="color:var(--ink);font-size:21px;margin-top:10px">Adaptive gated fusion</div><div class="small mono" style="font-size:14px">95% CI −0.290 to −0.140</div></div>
    </div>`;
  $("gate").innerHTML = `<div style="display:flex;height:64px;border-radius:14px;overflow:hidden;box-shadow:inset 0 0 0 1px var(--line)">
      <div style="width:95.2%;background:var(--dapi);display:flex;align-items:center;padding-left:22px;color:#fff;font:500 20px var(--mono)">Fingerprint 0.952</div>
      <div style="width:2.7%;background:var(--amber)"></div><div style="width:2.1%;background:var(--mito)"></div></div>
    <div style="display:flex;justify-content:flex-end;gap:30px;margin-top:14px" class="small"><span><b style="color:var(--amber)">■</b> Graph 0.027</span><span><b style="color:var(--mito)">■</b> Morphology 0.021</span></div>`;
  hbars($("mask"), [
    { l: "Full model", v: .0952, t: "0.095", hl: 1, c: C.ink2 },
    { l: "Without morphology", v: .0812, t: "0.081" },
    { l: "Without graph", v: .0935, t: "0.093" },
    { l: "Without fingerprint", v: .0204, t: "0.020", hl: 1, c: C.actin }
  ], { w: 800, rowH: 62, labelW: 300, max: .1, fs: 23, vfs: 25 });

  /* ---------- XAI (illustrative layout) ---------- */
  (function () {
    const s = $("xai"); const qx = 170, qy = 300;
    el("circle", { cx: qx, cy: qy, r: 84, fill: "#fff", stroke: C.ink, "stroke-width": 2 }, s); glyph(s, qx, qy, 2, 96, C.ink);
    txt(s, qx, qy + 124, "Query compound", { "text-anchor": "middle", "font-size": 22, fill: C.ink, "font-weight": 500 });
    const nb = [[.82, 1, C.dapi], [.74, 0, null], [.61, 1, "#7C86E4"], [.55, 1, "#AEB4EF"]];
    let acc = 0; const bx = 1240, bw = 440, total = .82 + .61 + .55;
    nb.forEach(([sim, has, col], i) => {
      const y = 70 + i * 140, x = 640;
      el("line", { x1: qx + 84, y1: qy, x2: x - 60, y2: y, stroke: C.dapi, "stroke-width": 1 + sim * 4, opacity: .35 }, s);
      el("circle", { cx: x, cy: y, r: 52, fill: "#fff", stroke: has ? C.dapi : C.faint, "stroke-width": 2 }, s); glyph(s, x, y, 11 + i * 5, 60, has ? C.dapi : "#B7B2A8");
      txt(s, x + 80, y - 8, `Neighbour ${i + 1}`, { "font-size": 22, fill: C.ink });
      txt(s, x + 80, y + 22, `similarity ${sim.toFixed(2)}`, { "font-family": "JetBrains Mono", "font-size": 17, fill: C.muted });
      txt(s, x + 300, y + 8, has ? "✓ known candidate for A" : "— no record for A", { "font-size": 19, fill: has ? C.mito : C.muted });
      if (has) {
        const w = bw * sim / total; const g = el("g", { "data-step": "1" }, s);
        el("rect", { x: bx + acc, y: 250, width: w - 3, height: 54, rx: 6, fill: col }, g);
        txt(g, bx + acc + w / 2, 284, sim.toFixed(2), { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 17, fill: "#fff" });
        acc += w;
      }
    });
    const g = el("g", { "data-step": "1" }, s);
    txt(g, bx, 190, "TARGET A", { "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted, "letter-spacing": "3" });
    txt(g, bx, 228, "score = 0.82 + 0.61 + 0.55", { "font-family": "JetBrains Mono", "font-size": 18, fill: C.ink2 });
    txt(g, bx, 350, "Neighbour 1 contributes the most.", { "font-size": 22, fill: C.ink });
  })();

  /* ---------- tracking ledger (recorded) ---------- */
  $("ledger").innerHTML = [
    ["30 Nov 2026 · 02:27 UTC", "MLflow experiment <span class=mono>cellscope_member04</span>", "Baselines, Phase 07 search, Chemical KNN"],
    ["01 Dec 2026 · 12:08 UTC", "MLflow experiment <span class=mono>cellscope_advanced_validation</span>", "GNN and adaptive gated fusion · 3 seeds each"],
    ["Frozen split", "SHA-256 <span class=mono>fafd2b42…a92959d2ed</span>", "The same split fingerprint behind every comparison"],
    ["Checkpoints", "6 original neural checkpoint records", "Run IDs, validation AP, best epochs, verified hashes"],
    ["Replay", "124 frozen compounds · 600 top-ten positions", "Historical KNN replay matched the saved results"],
    ["Notebook", "Recorded outputs copied verbatim", "Each with its source notebook and SHA-256"]
  ].map(([a, b, c]) => `<div style="display:grid;grid-template-columns:330px 760px 1fr;gap:30px;align-items:baseline;padding:22px 0;border-bottom:1px solid var(--line)">
      <div class="mono" style="font-size:17px;color:var(--muted);letter-spacing:.04em">${a}</div><div style="font:400 34px/1.15 var(--serif);color:var(--ink)">${b}</div><div class="small" style="color:var(--ink2)">${c}</div></div>`).join("");

  /* ---------- architecture (as deployed) ---------- */
  (function () {
    const s = $("arch");
    const st = document.createElement("style"); st.textContent = `#arch .pk{animation:pk 2.6s linear infinite}@keyframes pk{from{offset-distance:0%}to{offset-distance:100%}}`; document.head.appendChild(st);
    const nodes = [[90, "Researcher", "web browser", C.ink2], [470, "Next.js web app", "Vercel · Three.js viewer", C.dapi], [850, "Server proxy", "/api/cellscope", "#7C86E4"], [1230, "FastAPI + RDKit", "Vercel · research API", C.mito], [1590, "PostgreSQL", "Neon · notes", C.amber]];
    nodes.slice(0, -1).forEach(([x], i) => {
      const x2 = nodes[i + 1][0]; const d = `M${x + 78} 140 L${x2 - 78} 140`;
      el("path", { d, stroke: C.faint, "stroke-width": 2, fill: "none" }, s);
      const p = el("circle", { r: 6, fill: nodes[i + 1][3], class: "pk" }, s); p.style.offsetPath = `path("${d}")`; p.style.animationDelay = (i * .4) + "s";
    });
    nodes.forEach(([x, n, sub, c]) => {
      el("circle", { cx: x, cy: 140, r: 70, fill: "#fff", stroke: c, "stroke-width": 2.5 }, s);
      el("circle", { cx: x, cy: 140, r: 16, fill: c, opacity: .9 }, s);
      txt(s, x, 260, n, { "text-anchor": "middle", "font-family": "Instrument Serif", "font-size": 36, fill: C.ink });
      txt(s, x, 292, sub, { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 15, fill: C.muted });
    });
    txt(s, 1040, 196, "team token for research routes", { "text-anchor": "middle", "font-family": "JetBrains Mono", "font-size": 13, fill: C.actin });
  })();

  /* ---------- achievements (documented) ---------- */
  $("ach").innerHTML = `<div style="display:grid;grid-template-columns:repeat(4,1fr);column-gap:60px;row-gap:56px">${[
    ["14", "Research pipeline", "phases documented in the master notebook"],
    ["9", "Model comparison", "models &amp; baselines on the same 64 validation compounds"],
    ["0.305", "Best ranking", "validation Macro AP · Chemical KNN (test 0.248)"],
    ["2", "Explainable AI", "neighbour contributions &amp; cosine coordinate terms"],
    ["18", "Research platform", "workspace modules · Next.js, FastAPI, PostgreSQL"],
    ["SHA-256", "Documentation", "report, notebook and provenance for every recorded output"],
    ["33", "Testing", "automated tests in 11 modules · CI on GitHub Actions"],
    ["Live", "Deployment", "on Vercel · browser-verified 3 Dec 2026"]
  ].map(([n, t, d]) => `<div style="border-top:1px solid var(--ink);padding-top:22px"><div class="num" style="font-size:${n.length > 5 ? 64 : 92}px;color:var(--ink);height:84px;display:flex;align-items:flex-end">${n}</div><div style="font:500 22px var(--sans);margin-top:18px">${t}</div><div class="small" style="margin-top:8px;color:var(--ink2)">${d}</div></div>`).join("")}</div>`;
})();
