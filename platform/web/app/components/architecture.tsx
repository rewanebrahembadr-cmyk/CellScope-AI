"use client";

import { useState } from "react";
import { Atom, Blend, Crosshair, Droplets, Fingerprint, Network, ScanLine } from "lucide-react";

const stages = [
  { name: "Morphology encoder", icon: ScanLine, status: "Implemented", detail: "OpenPhenom embeddings represent cellular phenotypes. Inputs must share the same representation space as reference profiles." },
  { name: "Fingerprint encoder", icon: Fingerprint, status: "Evaluated", detail: "The fingerprint baseline has team-reported morphology reconstruction metrics on the validation split." },
  { name: "Graph neural network", icon: Network, status: "Evaluated", detail: "Atoms and bonds feed a message-passing encoder. The graph encoder was evaluated for reconstruction and separately for historical validation retrieval. The three-seed validation mean AP was 0.033755." },
  { name: "Dose representation", icon: Droplets, status: "Proposed", detail: "A dose branch would require verified units and an eligible repeated-dose design." },
  { name: "Adaptive fusion", icon: Blend, status: "Evaluated", detail: "The retrieval model gates morphology, fingerprints and graph features. Three-seed validation mean AP was 0.095220. The mean fingerprint gate was 0.951947; inference masking is a model diagnostic." },
  { name: "Target retrieval", icon: Crosshair, status: "Research", detail: "OpenPhenom cosine uses original-space profiles. Chemical KNN was selected on historical validation. Its separate authenticated service requires a parity-checked artifact; independent assay review is a separate gate." },
];
export function Architecture() {
  const [index, setIndex] = useState(0);
  const stage = stages[index];
  return <section className="architecture-v3" aria-labelledby="architecture-title">
    <div className="architecture-heading"><Atom aria-hidden="true"/><div>
      <span className="eyebrow">REPRESENTATION & RETRIEVAL</span><h2 id="architecture-title">AI architecture explorer</h2>
    </div></div>
    <div className="architecture-grid">
      {stages.map(({ name, icon: Icon, status }, i) => <button key={name} type="button" data-stage={i}
        aria-pressed={i === index} onClick={() => setIndex(i)}>
        <Icon size={20} aria-hidden="true"/><span>{name}</span><small data-status={status}>{status}</small>
      </button>)}
    </div>
    <div className="architecture-detail" key={stage.name} aria-live="polite">
      <strong>{stage.name}</strong><p>{stage.detail}</p>
    </div>
  </section>;
}
