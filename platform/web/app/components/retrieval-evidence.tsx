"use client";

import { useState } from "react";
import historical from "../../../research/member05_historical.json";

export function RetrievalEvidence() {
  const [view, setView] = useState<keyof typeof historical.tables>("test");
  const [measure, setMeasure] = useState<"macro_ap" | "recall_at_5" | "recall_at_10" | "mrr">("macro_ap");
  const rows = [...historical.tables[view]].sort((a, b) => b[measure] - a[measure]);
  return <section className="panel">
    <h2>Member 05 · historical annotation recovery</h2>
    <p>Saved aggregate tables. Values and uncertainty intervals await independent replay. The scaffold contrast describes subsets of the saved test results.</p>
    <div className="form-row">
      <label>Historical view<select value={view} onChange={event => setView(event.target.value as typeof view)}>
        <option value="validation">Validation</option><option value="test">Test</option>
        <option value="ablation">Ablation</option><option value="scaffold">Scaffold</option>
      </select></label>
      <label>Recovery metric<select value={measure} onChange={event => setMeasure(event.target.value as typeof measure)}>
        <option value="macro_ap">Macro AP</option><option value="recall_at_5">Recall@5</option>
        <option value="recall_at_10">Recall@10</option><option value="mrr">MRR</option>
      </select></label>
    </div>
    <div className="table-scroll"><table><caption className="sr-only">Historical Member 05 retrieval results</caption>
      <thead><tr><th>Model</th><th>Subset</th><th>Compounds</th><th>Estimate</th><th>Saved interval</th></tr></thead>
      <tbody>{rows.map((row, index) => {
        const values = row as Record<string, unknown>;
        const low = values[`${measure}_ci_low`], high = values[`${measure}_ci_high`];
        return <tr key={index}><td>{row.model}</td><td>{"subset" in row ? row.subset : view}</td><td>{row.n_compounds}</td>
          <td>{row[measure].toFixed(6)}</td><td>{typeof low === "number" && typeof high === "number"
            ? `[${low.toFixed(6)}, ${high.toFixed(6)}]` : "Unavailable"}</td></tr>;
      })}</tbody>
    </table></div>
    <p className="fine">{historical.source} · revision {historical.revision}. {historical.uncertainty}</p>
  </section>;
}
