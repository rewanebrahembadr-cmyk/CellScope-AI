/* CellScope AI — 2D visual builders (SVG / canvas). Illustrative unless fed recorded numbers. */
(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  const rng = seed => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  const C = { ink: "#13151A", ink2: "#363B45", muted: "#636872", faint: "#B6B2A9", dapi: "#4B57D1", actin: "#BD3C70", mito: "#147A6B", amber: "#B07916", bond: "#9A9384" };

  /* ---------- illustrative fluorescence microscopy field ---------- */
  function microscopy(canvas, seed, opt = {}) {
    const W = canvas.width = opt.w || 800, H = canvas.height = opt.h || 800; const x = canvas.getContext("2d"); const R = rng(seed);
    x.fillStyle = "#05060A"; x.fillRect(0, 0, W, H);
    x.globalCompositeOperation = "lighter";
    const n = opt.cells || 14;
    for (let i = 0; i < n; i++) {
      const cx = R() * W, cy = R() * H, r = (opt.r || 95) * (.7 + R() * .6), rot = R() * Math.PI;
      // cytoplasm / actin (magenta)
      x.save(); x.translate(cx, cy); x.rotate(rot);
      x.filter = "blur(6px)";
      const g = x.createRadialGradient(0, 0, r * .2, 0, 0, r);
      g.addColorStop(0, "rgba(201,69,122,.10)"); g.addColorStop(.75, "rgba(201,69,122,.28)"); g.addColorStop(1, "rgba(201,69,122,0)");
      x.fillStyle = g; x.beginPath();
      for (let a = 0; a <= Math.PI * 2 + .01; a += .2) { const rr = r * (1 + .18 * Math.sin(a * 3 + i) + .1 * Math.sin(a * 5 + i * 2)); x.lineTo(Math.cos(a) * rr * 1.25, Math.sin(a) * rr * .85); }
      x.fill();
      x.filter = "blur(1.2px)"; x.strokeStyle = "rgba(240,110,170,.55)"; x.lineWidth = 2.2; x.stroke();
      // mitochondria (green)
      x.filter = "blur(.8px)";
      for (let m = 0; m < 22; m++) { const a = R() * 6.28, d = r * (.35 + R() * .6); x.strokeStyle = `rgba(80,220,150,${.35 + R() * .4})`; x.lineWidth = 3.2; x.lineCap = "round"; x.beginPath(); const px = Math.cos(a) * d * 1.2, py = Math.sin(a) * d * .8; x.moveTo(px, py); x.lineTo(px + (R() - .5) * 16, py + (R() - .5) * 16); x.stroke(); }
      // nucleus (blue)
      x.filter = "blur(2px)";
      const ng = x.createRadialGradient(0, 0, 2, 0, 0, r * .42);
      ng.addColorStop(0, "rgba(120,140,255,.95)"); ng.addColorStop(.7, "rgba(80,100,240,.75)"); ng.addColorStop(1, "rgba(60,80,220,0)");
      x.fillStyle = ng; x.beginPath(); x.ellipse(R() * 10 - 5, R() * 10 - 5, r * .42, r * .34, R(), 0, 7); x.fill();
      x.restore();
    }
    x.filter = "none"; x.globalCompositeOperation = "source-over";
    const v = x.createRadialGradient(W / 2, H / 2, W * .3, W / 2, H / 2, W * .72); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.55)"); x.fillStyle = v; x.fillRect(0, 0, W, H);
  }

  /* ---------- 2D molecule (same illustrative skeleton as 3D) ---------- */
  const s = .866;
  const MA = [["C", 0, 1], ["C", s, .5], ["C", s, -.5], ["N", 0, -1], ["C", -s, -.5], ["N", -s, .5], ["N", 1.82, .81], ["C", 2.41, 0], ["N", 1.82, -.81], ["O", 0, 2], ["O", -1.73, -1], ["C", -1.73, 1], ["C", 0, -2], ["C", 2.25, 1.78]];
  const MB = [[0, 1, 1], [1, 2, 2], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1], [1, 6, 1], [6, 7, 1], [7, 8, 2], [8, 2, 1], [0, 9, 2], [4, 10, 2], [5, 11, 1], [3, 12, 1], [6, 13, 1]];
  const EC = { C: C.ink2, N: C.dapi, O: C.actin };
  function molecule(svg, o = {}) {
    const sc = o.scale || 60, ox = o.x || 0, oy = o.y || 0; const g = el("g", { class: "mol" }, svg);
    const P = MA.map(([e, x, y]) => [ox + (x - .7) * sc, oy - y * sc, e]);
    MB.forEach(([a, b, ord]) => {
      const [x1, y1] = P[a], [x2, y2] = P[b]; const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy), nx = -dy / L * 5, ny = dx / L * 5;
      (ord === 2 ? [-1, 1] : [0]).forEach(k => el("line", { x1: x1 + nx * k * .8, y1: y1 + ny * k * .8, x2: x2 + nx * k * .8, y2: y2 + ny * k * .8, stroke: o.bond || C.bond, "stroke-width": o.bw || 3.2, "stroke-linecap": "round" }, g));
    });
    P.forEach(([x, y, e], i) => {
      const c = el("circle", { cx: x, cy: y, r: (o.ar || 9) * (e === "C" ? 1 : 1.1), fill: o.mono ? (o.mono) : EC[e], class: "atom a" + i }, g);
      if (o.labels && e !== "C") { const t = el("text", { x, y: y + 5, "text-anchor": "middle", fill: "#fff", "font-size": 13, "font-weight": 600 }, g); t.textContent = e; }
    });
    return { g, P };
  }

  /* ---------- random small compound glyph (for neighbours) ---------- */
  function glyph(parent, cx, cy, seed, size, color) {
    const R = rng(seed); const g = el("g", { transform: `translate(${cx},${cy})` }, parent);
    const ring = (x0, y0, n, r, rot) => { const pts = []; for (let i = 0; i < n; i++) { const a = rot + i / n * Math.PI * 2; pts.push([x0 + Math.cos(a) * r, y0 + Math.sin(a) * r]); } return pts; };
    const r = size * .32; const p1 = ring(0, 0, 6, r, Math.PI / 6);
    const path = pts => "M" + pts.map(p => p.join(",")).join("L") + "Z";
    el("path", { d: path(p1), fill: "none", stroke: color, "stroke-width": 2.2, "stroke-linejoin": "round" }, g);
    if (R() > .35) { const k = Math.floor(R() * 6); const a = Math.PI / 6 + k * Math.PI / 3 + Math.PI / 6; const cx2 = Math.cos(a) * r * 1.732, cy2 = Math.sin(a) * r * 1.732; el("path", { d: path(ring(cx2, cy2, R() > .5 ? 6 : 5, r, a + Math.PI / 6)), fill: "none", stroke: color, "stroke-width": 2.2, "stroke-linejoin": "round" }, g); }
    const tails = 1 + Math.floor(R() * 2);
    for (let t = 0; t < tails; t++) { const v = p1[Math.floor(R() * 6)]; const a = Math.atan2(v[1], v[0]); el("polyline", { points: `${v[0]},${v[1]} ${v[0] + Math.cos(a) * r * .9},${v[1] + Math.sin(a) * r * .9} ${v[0] + Math.cos(a + .6) * r * 1.6},${v[1] + Math.sin(a + .6) * r * 1.6}`, fill: "none", stroke: color, "stroke-width": 2.2, "stroke-linecap": "round", "stroke-linejoin": "round" }, g); }
    return g;
  }

  /* ---------- embedding strip ---------- */
  function strip(canvas, seed, o = {}) {
    const n = o.n || 384, vertical = !!o.vertical; const W = canvas.width = o.w || 1200, H = canvas.height = o.h || 80; const x = canvas.getContext("2d"); const R = rng(seed);
    const cols = [[75, 87, 209], [246, 243, 236], [201, 69, 122]];
    let v = 0;
    for (let i = 0; i < n; i++) {
      v = v * .55 + (R() - .5) * 1.4; const t = Math.max(-1, Math.min(1, v));
      const a = t < 0 ? cols[0] : cols[2], b = cols[1], k = Math.abs(t);
      const c = [0, 1, 2].map(j => Math.round(b[j] + (a[j] - b[j]) * k));
      x.fillStyle = `rgb(${c})`;
      if (vertical) x.fillRect(0, i * H / n, W, H / n + .6); else x.fillRect(i * W / n, 0, W / n + .6, H);
    }
  }

  /* ---------- 2048-bit fingerprint grid ---------- */
  function fingerprint(svg, o = {}) {
    const cols = o.cols || 64, rows = o.rows || 32, cell = o.cell || 6.6, gap = 1.2; const R = rng(o.seed || 7);
    const g = el("g", { transform: `translate(${o.x || 0},${o.y || 0})` }, svg);
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const on = R() < .045;
      el("rect", { x: c * (cell + gap), y: r * (cell + gap), width: cell, height: cell, rx: 1, fill: on ? C.dapi : "#E7E2D8", class: on ? "bit on" : "bit" }, g);
    }
    return g;
  }

  /* ---------- 384-well plate ---------- */
  function plate(svg) {
    const R = rng(21); const rows = 16, cols = 24, W = 716, H = 466; const dx = W / cols, dy = H / rows;
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      const cx = dx * (c + .5), cy = dy * (r + .5); const k = R();
      const fill = k < .08 ? "#C9457A" : k < .16 ? "#4B57D1" : k < .22 ? "#178F7D" : k < .26 ? "#C98A22" : "#E3DDD1";
      el("circle", { cx, cy, r: Math.min(dx, dy) * .38, fill, opacity: fill === "#E3DDD1" ? 1 : .55 + R() * .45 }, svg);
      el("circle", { cx: cx - 1.5, cy: cy - 1.5, r: Math.min(dx, dy) * .38, fill: "none", stroke: "rgba(0,0,0,.06)", "stroke-width": 1 }, svg);
    }
  }

  /* ---------- horizontal bar chart ---------- */
  function hbars(svg, data, o) {
    const W = o.w, rowH = o.rowH || 64, labelW = o.labelW || 380, max = o.max, pad = o.valueW || 120;
    const g = el("g", { class: "bar-anim" }, svg);
    data.forEach((d, i) => {
      const y = i * rowH; const bw = (W - labelW - pad) * d.v / max;
      const lt = el("text", { x: 0, y: y + rowH / 2 + 7, "font-size": o.fs || 22, fill: d.hl ? C.ink : C.ink2, "font-weight": d.hl ? 600 : 400 }, g); lt.textContent = d.l;
      if (d.sub) { const st = el("tspan", { fill: C.muted, "font-size": (o.fs || 22) * .76, dx: 10, "font-family": "JetBrains Mono" }, lt); st.textContent = d.sub; }
      el("rect", { x: labelW, y: y + rowH * .26, width: W - labelW - pad, height: rowH * .48, rx: rowH * .24, fill: "rgba(21,23,28,.04)" }, g);
      const r = el("rect", { class: "bar", x: labelW, y: y + rowH * .26, width: Math.max(bw, 3), height: rowH * .48, rx: rowH * .24, fill: d.c || (d.hl ? C.dapi : "#C8C3B8") }, g);
      r.style.transitionDelay = (i * 0.07) + "s";
      const vt = el("text", { x: labelW + Math.max(bw, 3) + 16, y: y + rowH / 2 + 8, "font-size": o.vfs || 24, fill: d.hl ? C.ink : C.ink2, "font-family": "JetBrains Mono", "font-weight": 500 }, g); vt.textContent = d.t || d.v;
    });
    return g;
  }

  window.Vis = { el, rng, C, microscopy, molecule, glyph, strip, fingerprint, plate, hbars };
})();
