# CellScope AI — Final Defense Presentation

A 23-scene cinematic web presentation of the CellScope AI research project, built as a
self-contained static page with real-time WebGL (Three.js) scientific visuals.

## How to open it

| Option | What to do |
| --- | --- |
| **Online** | <https://claude.ai/artifact/V56BAg86PgomyFKu7Mz94D> |
| **Local folder build** | Open `index.html` in Chrome or Edge. Everything is local — no server and no internet needed. |
| **Single-file offline build** | Open `CellScope-AI-Presentation-Offline.html`. One file, all fonts, images, video and 3D inlined. Safe to copy to a USB stick. |
| **PowerPoint** | `docs/submission/CellScope-AI-Final-Presentation.pptx` — the same 23 scenes as 32 slides (one per reveal step), with clickable live-demo links and the recorded walkthrough embedded. The 3D scenes are captured as still images. |

## Controls

| Key | Action |
| --- | --- |
| `→` `↓` `Space` `PageDown` | Next step / next scene |
| `←` `↑` `PageUp` | Previous step / previous scene |
| `Home` / `End` | First / last scene |
| `F` | Full screen |

The URL hash tracks position (`#12.2` = scene 12, step 2), so you can reload straight back
to where you were.

## Requirements

A current Chromium-based browser (Chrome, Edge) or Firefox with WebGL enabled. Designed for
1920×1080 and scaled automatically; verified at 1920×1080, 1680×1050 and 1366×768.

## Scene order

1. Opening · 2. The problem & what we built · 3. Inside the cell · 4. Research workflow ·
5. Data collection · 6. Data understanding · 7. Data preprocessing · 8. Feature engineering ·
9. Hyperparameter tuning · 10–12. Model training (Chemical KNN, Molecular GNN, Adaptive Gated
Fusion) · 13. Model evaluation · 14. Error analysis · 15. Explainable AI · 16. Experiment
tracking · 17. The platform · 18. Architecture · **19. Live demo (links)** · 20. Recorded
walkthrough · 21. Limitations & future work · 22. Achievements · 23. Team

## Scientific integrity notes

* Every number shown comes from the Final Master Notebook, the Final Scientific Report or the
  deployed platform. Nothing is invented.
* Macro AP is presented as ranking quality, never as accuracy.
* Reconstruction cosine is labelled explicitly as a separate feature-recovery experiment — not
  prediction accuracy and not target ranking.
* OpenPhenom is a pretrained feature extractor released by Recursion; it was used as input and
  was **not** trained by this team. OpenPhenom cosine retrieval appears only as a reference
  baseline.
* Illustrative 3D and diagram scenes carry an on-screen "Illustrative" marker and are never
  presented as experimental results.
* The platform is presented as a research prioritization tool, not an approved medical system.

## Source of the visuals

3D scenes are generated at runtime by `assets/js/scenes3d.js` (Three.js r0.187, bundled locally
at `assets/lib/three.min.js`). 2D scientific diagrams and charts are drawn to canvas/SVG by
`assets/js/visuals.js` and populated with real figures in `assets/js/build.js`. Notebook figures
in `assets/fig/` and platform screenshots in `assets/platform/` are unmodified captures.
