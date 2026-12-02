"use client";

import { useState } from "react";

export type Projection = {
  method: "PCA" | "UMAP";
  source: string;
  revision: string;
  cohort: string;
  fit_scope: string;
  points: { identifier: string; group: string; x: number; y: number }[];
};

export function ArtifactProjection({ datasets, compound }: { datasets: Projection[]; compound?: string }) {
  const [index, setIndex] = useState(0);
  const [group, setGroup] = useState("");
  const dataset = datasets[index] ?? datasets[0];
  if (!dataset) return <p className="fine">Calculated PCA and UMAP coordinates are awaiting an approved, versioned import.</p>;
  const groups = [...new Set(dataset.points.map(p => p.group))].sort();
  const points = dataset.points.filter(p => !group || p.group === group);
  const bounds = (axis: "x" | "y") => {
    const values = dataset.points.map(p => p[axis]);
    const low = Math.min(...values), high = Math.max(...values);
    return (value: number) => (value - low) / (high - low || 1);
  };
  const x = bounds("x"), y = bounds("y");
  return <section className="v2-chart">
    <h3>Imported morphology projection</h3>
    <div className="form-row"><label>Projection<select value={index} onChange={event => { setIndex(+event.target.value); setGroup(""); }}>
      {datasets.map((row, i) => <option key={i} value={i}>{row.method} · {row.revision} · {row.cohort}</option>)}
    </select></label><label>Group<select value={group} onChange={event => setGroup(event.target.value)}>
      <option value="">All groups</option>{groups.map(value => <option key={value}>{value}</option>)}
    </select></label></div>
    <svg className="artifact-projection" viewBox="0 0 600 285" role="img" aria-label={`${dataset.method} scatter of ${points.length} imported coordinates`}>
      <path d="M30 20V252H570" fill="none" stroke="currentColor" opacity=".4"/>
      <text x="280" y="277" fill="currentColor">{dataset.method} 1</text>
      <text x="5" y="17" fill="currentColor">{dataset.method} 2</text>
      {points.map((point, i) => <circle key={i} cx={34 + x(point.x) * 530} cy={248 - y(point.y) * 220}
        r={point.identifier === compound ? 6 : 2.8} data-selected={point.identifier === compound}
        style={{fill: point.identifier === compound ? undefined : `hsl(${(145 + 76 * groups.indexOf(point.group)) % 360} 65% 60%)`}}>
        <title>{point.identifier} · {point.group}</title></circle>)}
    </svg>
    <p className="fine">{dataset.source} · {dataset.cohort} · Fit scope {dataset.fit_scope}</p>
    <details><summary>Coordinate table · {Math.min(points.length, 50)} of {points.length} points</summary>
      <div className="table-scroll"><table><thead><tr><th>Identifier</th><th>Group</th><th>Axis 1</th><th>Axis 2</th></tr></thead><tbody>
        {points.slice(0, 50).map((row, i) => <tr key={i}><td>{row.identifier}</td><td>{row.group}</td><td>{row.x.toPrecision(4)}</td><td>{row.y.toPrecision(4)}</td></tr>)}
      </tbody></table></div>
    </details>
  </section>;
}
