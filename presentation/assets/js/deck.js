/* CellScope AI — deck engine: scaling, steps, keyboard navigation, full screen. */
(function () {
  "use strict";
  const stage = document.getElementById("stage");
  const slides = [...document.querySelectorAll(".slide")];
  const bgs = [...document.querySelectorAll("#bg > div")];
  const progress = document.getElementById("progress");
  const count = document.getElementById("count");
  let idx = 0, step = 0;

  function fit() {
    const w = innerWidth, h = innerHeight, s = Math.min(w / 1920, h / 1080);
    stage.style.transform = `translate(${(w - 1920 * s) / 2}px,${(h - 1080 * s) / 2}px) scale(${s})`;
    document.documentElement.style.setProperty("--s", s);
  }
  addEventListener("resize", fit); fit();

  const maxStep = s => +(s.dataset.steps || 0);

  function render() {
    const s = slides[idx];
    slides.forEach((x, i) => { x.classList.toggle("active", i === idx); x.classList.toggle("past", i < idx); x.setAttribute("aria-hidden", i === idx ? "false" : "true"); });
    s.dataset.cur = step;
    s.querySelectorAll("[data-step]").forEach(e => e.classList.toggle("on", step >= +e.dataset.step));
    s.querySelectorAll("[data-only]").forEach(e => e.classList.toggle("on", e.dataset.only.split(",").includes(String(step))));
    s.querySelectorAll("[data-flow]").forEach(e => e.classList.toggle("on", step >= +e.dataset.flow));
    const gl = document.getElementById("gl"); if (gl) gl.classList.toggle("dim", (s.dataset.dim3d || "").split(",").includes(String(step)));
    const bg = s.dataset.bg || "pearl"; bgs.forEach(b => b.classList.toggle("on", b.dataset.bg === bg));
    const knn = s.querySelector("#knn"); if (knn) knn.dataset.st = step;
    const wfTrack = s.querySelector(".wf-track"); if (wfTrack) wfTrack.style.width = (step / 5 * 1400) + "px";
    if (window.Scenes3D) { if (s.dataset.clear) window.Scenes3D.clearZone(...s.dataset.clear.split(",").map(Number)); window.Scenes3D.set(s.dataset.scene || null, step); }
    document.querySelectorAll("video").forEach(v => { if (!s.contains(v) && !v.paused) v.pause(); });
    progress.style.width = ((idx + (maxStep(s) ? step / (maxStep(s) + 1) : 0)) / (slides.length - 1) * 100) + "%";
    count.textContent = String(idx + 1).padStart(2, "0") + " / " + slides.length;
    // Embedding contexts such as a srcdoc iframe refuse history writes; position tracking
    // in the URL is a convenience, never a reason to stop rendering.
    try { history.replaceState(null, "", "#" + (idx + 1) + (step ? "." + step : "")); } catch (err) { /* not available here */ }
  }

  function next() { const s = slides[idx]; if (step < maxStep(s)) step++; else if (idx < slides.length - 1) { idx++; step = 0; } render(); }
  function prev() { if (step > 0) step--; else if (idx > 0) { idx--; step = maxStep(slides[idx]); } render(); }
  function go(i, st = 0) { idx = Math.max(0, Math.min(slides.length - 1, i)); step = Math.max(0, Math.min(maxStep(slides[idx]), st)); render(); }

  function fullscreen() {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen && document.documentElement.requestFullscreen().catch(() => {});
    else document.exitFullscreen && document.exitFullscreen();
  }

  addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const tag = (e.target.tagName || "").toLowerCase();
    const k = e.key;
    if (["ArrowRight", "ArrowDown", "PageDown"].includes(k) || (k === " " && tag !== "video" && tag !== "button" && tag !== "a")) { e.preventDefault(); next(); }
    else if (["ArrowLeft", "ArrowUp", "PageUp"].includes(k)) { e.preventDefault(); prev(); }
    else if (k === "Home") { e.preventDefault(); go(0); }
    else if (k === "End") { e.preventDefault(); go(slides.length - 1); }
    else if (k === "f" || k === "F") { e.preventDefault(); fullscreen(); }
  });
  document.getElementById("bNext").onclick = e => { e.currentTarget.blur(); next(); };
  document.getElementById("bPrev").onclick = e => { e.currentTarget.blur(); prev(); };
  document.getElementById("bFs").onclick = e => { e.currentTarget.blur(); fullscreen(); };

  // video: arrow keys still navigate; after play/pause return focus to the page
  document.querySelectorAll("video").forEach(v => { v.addEventListener("play", () => setTimeout(() => v.blur(), 50)); v.addEventListener("pause", () => v.blur()); });

  // controls appear only while the mouse moves
  let mt;
  addEventListener("mousemove", () => { document.body.classList.add("mouse"); document.body.classList.remove("hide-cursor"); clearTimeout(mt); mt = setTimeout(() => { document.body.classList.remove("mouse"); if (document.fullscreenElement) document.body.classList.add("hide-cursor"); }, 2200); });

  // touch swipe
  let tx = null;
  addEventListener("touchstart", e => { tx = e.touches[0].clientX; }, { passive: true });
  addEventListener("touchend", e => { if (tx === null) return; const dx = e.changedTouches[0].clientX - tx; if (Math.abs(dx) > 50) (dx < 0 ? next : prev)(); tx = null; });

  window.Deck = { go, next, prev };
  let m = null;
  try { m = /^#(\d+)(?:\.(\d+))?$/.exec(location.hash); } catch (err) { /* not available here */ }
  if (m) go(+m[1] - 1, +(m[2] || 0)); else go(0);
})();
