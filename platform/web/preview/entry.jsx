import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Landing from "../app/page";
import Workspace from "../app/workspace/page";
import fixtures from "../app/components/demo-molecules.json";
import snapshot from "../../api/research_snapshot.json";

const { metrics, ...summary } = snapshot;

const illustrative = {
  id: "preview-edge", source_id: "demo-ethanol", source_kind: "compound",
  target_id: "DEMO-GENE-01", target_kind: "gene", relation: "example link",
  kind: "illustrative", statement: "Synthetic example for testing the graph and evidence filters. No biological relationship is asserted.",
};
const catalog = {
  offline: true, preview_mode: true, workspace_storage: false, snapshot: summary,
  reported_metrics: metrics.map(row => ({ ...row, metric: "morphology_reconstruction_cosine",
    split: "validation", source: summary.source, status: summary.status })),
  artifacts: [{
    id: "offline-preview", revision: "visual-review", source: "Synthetic preview records. Molecule geometry computed from named SMILES.",
    compounds: fixtures.compounds, evidence: [illustrative,
      { ...illustrative, id: "preview-edge-protein", source_id: "DEMO-GENE-01", source_kind: "gene",
        target_id: "DEMO-PROTEIN-01", target_kind: "protein", relation: "example node connection" },
      { ...illustrative, id: "preview-edge-pathway", source_id: "DEMO-PROTEIN-01", source_kind: "protein",
        target_id: "DEMO-PATHWAY-01", target_kind: "pathway", relation: "example node connection" }
    ], metrics: [],
    runs: [{ id: "DEMO-UI-ONLY", model: "Illustrative experiment record", split_revision: "none",
      purpose: "Synthetic navigation example. No model ran and no scientific metric or MLflow result exists.", mlflow_run_id: null }],
  }],
};
function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
}
window.fetch = async (input, init) => {
  const path = typeof input === "string" ? input : String(input);
  switch (path) {
    case "/api/cellscope/v1/research/catalog": return json(internalDemo ? {
      ...catalog, reported_metrics: internalDemo.artifact.metrics.length ? [] : catalog.reported_metrics, internal_demo: true, demonstration_compound: internalDemo.demonstration_compound, artifacts: [internalDemo.artifact],
    } : catalog);
    case "/api/cellscope/v1/workspace": return json({ model: null });
    case "/api/cellscope/v1/research/molecule": {
      const value = (JSON.parse(String(init?.body)).smiles || "").trim();
      const structure = internalDemo ? (Object.hasOwn(internalDemo.structures, value) ? internalDemo.structures[value] : undefined) : fixtures.structures[value];
      return structure ? json(structure) : json({ detail: "No computed conformer is available for this structure in the offline bundle." }, 422);
    }
    case "/api/cellscope/v1/rankings": {
      const compound_id = JSON.parse(String(init?.body)).compound_id;
      if (internalDemo?.demonstration_compound === compound_id) return json({
        compound_id, mode: "precomputed_similarity", candidate_count: internalDemo.candidate_count,
        model: { model_id: "openphenom-cosine", revision: "1", data_revision: internalDemo.artifact.revision,
          score_semantics: "Original-space cosine [-1, 1]" },
        targets: internalDemo.ranking.map(row => ({ ...row, evidence_ids: [] })),
        warnings: ["Results were computed during Colab export. No inference runs in the browser.", "Untested pairs remain unknown."],
        interpretation: "Similarity hypotheses. Direct molecular binding requires independent evidence.",
      });
      return json({ detail: "Target ranking is unavailable in this offline design preview. No model ran and no targets were generated." }, 503);
    }
    default:
      return json({ detail: "Persistent research storage and external services are unavailable in this offline preview." }, 503);
  }
};
let internalDemo = null;

function readBundle(data) {
  const { artifact, candidate_count, demonstration_compound, rankings, structures } = data ?? {};
  const list = artifact?.compounds;
  const ranking = rankings && Object.hasOwn(rankings, demonstration_compound) ? rankings[demonstration_compound] : null;
  const selection = list?.find?.(row => row.id === demonstration_compound);
  const conformer = selection && structures && Object.hasOwn(structures, selection.smiles) ? structures[selection.smiles] : null;
  const finite = Number.isFinite;
  if (data?.format !== "cellscope-internal-demo-v1" || artifact?.id !== "internal-v03-demo"
    || !/^[a-f0-9]{16}$/.test(artifact.revision) || artifact.morphology_space !== "OpenPhenom: original ordered 384 features"
    || !Array.isArray(list) || list.length < 3 || list.length > 40
    || !list.every(row => typeof row.id === "string" && typeof row.label === "string" && typeof row.smiles === "string"
      && Array.isArray(row.morphology) && row.morphology.length === 384 && row.morphology.every(finite)
      && Array.isArray(row.dose_um) && row.dose_um.every(finite)
      && Object.values(row.descriptors ?? {}).every(finite))
    || new Set(list.map(row => row.id)).size !== list.length
    || !Number.isInteger(candidate_count) || candidate_count < 1 || candidate_count > 2000
    || !Array.isArray(ranking) || ranking.length !== Math.min(candidate_count, 10)
    || !ranking.every(row => typeof row.gene_id === "string" && finite(row.score) && Math.abs(row.score) <= 1
      && Array.isArray(row.contributions) && row.contributions.length <= 5
      && row.contributions.every(term => Number.isInteger(term.dimension) && term.dimension >= 0 && term.dimension < 384 && finite(term.value)))
    || !conformer || conformer.smiles == null || !Array.isArray(conformer.atoms) || !conformer.atoms.length || conformer.atoms.length > 60
    || !conformer.atoms.every(atom => typeof atom.element === "string" && atom.position.length === 3 && atom.position.every(finite))
    || !Array.isArray(conformer.bonds) || !conformer.bonds.every(bond => bond.length === 3 && bond.every(finite)
       && bond.slice(0, 2).every(index => Number.isInteger(index) && index >= 0 && index < conformer.atoms.length))
    || !Array.isArray(artifact.projections) || artifact.projections.length !== 1
    || artifact.projections[0].method !== "PCA" || !Array.isArray(artifact.projections[0].points)
    || artifact.projections[0].points.length !== list.length
    || !artifact.projections[0].points.every(point => typeof point.identifier === "string" && point.group === "train" && finite(point.x) && finite(point.y))) {
    throw Error("Load the offline_demo.json produced by the internal V03 Colab export.");
  }
  const reconstruction = Array.isArray(artifact.metrics) ? artifact.metrics.filter(row => row &&
    row.metric === "morphology_reconstruction_cosine" && row.split === "validation" && row.status === "team_reported"
    && typeof row.model === "string" && typeof row.source === "string" && finite(row.value) && Math.abs(row.value) <= 1) : [];
  const runs = Array.isArray(artifact.runs) ? artifact.runs.filter(row => row &&
    [row.id, row.model, row.split_revision, row.purpose, row.mlflow_run_id].every(value => typeof value === "string"))
    .map(({ id, model, split_revision, purpose, mlflow_run_id }) => ({ id, model, split_revision, purpose, mlflow_run_id })) : [];
  return { artifact: { ...artifact, metrics: reconstruction, runs, evidence: [] }, candidate_count, demonstration_compound, ranking, structures };
}

const embedded = document.getElementById("cellscope-private-data");
if (embedded) {
  internalDemo = readBundle(JSON.parse(embedded.textContent));
  if (!window.location.hash) window.location.hash = "/workspace?demo=1";
}
const pageState = () => window.location.hash.startsWith("#/workspace");
function Preview() {
  const [workspace, setWorkspace] = useState(pageState);
  const [bundleVersion, setBundleVersion] = useState(0);
  const [notice, setNotice] = useState("");
  async function load(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      if (file.size > 2_000_000) throw Error("Choose the bounded offline_demo.json (under 2 MB).");
      internalDemo = readBundle(JSON.parse(await file.text()));
      setBundleVersion(version => version + 1);
      setNotice("Internal package loaded in memory. Keep this data within the authorized team.");
      window.location.hash = "/workspace?demo=1";
    } catch (error) {
      setNotice(error instanceof SyntaxError ? "The selected file is invalid JSON." : error.message);
    }
  }
  const [query, setQuery] = useState(window.location.hash);
  useEffect(() => {
    const onRoute = () => {
      const nextWorkspace = pageState();
      if (nextWorkspace || nextWorkspace !== workspace) {
        setQuery(window.location.hash);
        setWorkspace(nextWorkspace);
        window.scrollTo(0, 0);
      }
    };
    window.addEventListener("hashchange", onRoute);
    return () => window.removeEventListener("hashchange", onRoute);
  }, [workspace]);
  return <div className="offline-page">
    {workspace ? <Workspace key={`${query}:${bundleVersion}`} /> : <>
      <Landing />
      <p className="offline-disclosure">Offline preview · Cell scene is illustrative · No external services</p>
    </>}
    <section className="offline-disclosure" aria-label="Internal demo file">
      <label>Load internal offline_demo.json <input type="file" accept=".json,application/json" onChange={load} /></label>
      {notice && <p role="status">{notice}</p>}
    </section>
  </div>;
}
createRoot(document.getElementById("cellscope-root")).render(<Preview />);
