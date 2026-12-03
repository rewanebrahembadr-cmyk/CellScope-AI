"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { ArrowDownToLine, ArrowUpRight, ChevronDown, FlaskConical, Menu, Moon, Sun } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Label, State, Wordmark } from "../components/design";
import type { Molecule } from "../components/scenes";
import { contexts, ContextStrip, DashboardV2, RankingFlow, ResearchJourney, SchematicNetwork, SpecializedView, type ResearchSnapshot } from "../components/scientific-v2";

import { RetrievalEvidence } from "../components/retrieval-evidence";
import advancedValidation from "../../../research/advanced_validation_summary.json";
import member05 from "../../../research/member05_historical.json";
import { Architecture } from "../components/architecture";
import fixtures from "../components/demo-molecules.json";
import publicSnapshot from "../../../api/research_snapshot.json";
import { ArtifactProjection, type Projection } from "../components/artifact-projection";

const MolecularScene = dynamic(() => import("../components/scenes").then(m => m.MoleculeScene), { ssr: false });

const sections = [
  ["WORKSPACE", ["Dashboard", "Research Workspace", "Research Report Generator"]],
  ["EXPLORE", ["Dataset Explorer", "Cell Morphology Explorer", "Compound Intelligence", "Interactive Molecular Viewer", "Compound Comparison", "Dose Analysis"]],
  ["EVIDENCE", ["AI Target Prioritization", "Explainable AI Center", "Gene and Pathway Explorer", "Biological Knowledge Graph", "Research Assistant"]],
  ["VALIDATE", ["Model Comparison", "AI Architecture Explorer", "Experiment History", "Methodology and Scientific Evidence"]],
] as const;

type Metric = { model: string; value: number; metric: string; split: string; source: string; status: string };
type Compound = { id: string; label: string; smiles: string | null; morphology: number[] | null; dose_um: number[]; profile_wells?: number; descriptors?: Record<string, number> };
type Evidence = { id: string; source_id: string; source_kind: string; target_id: string; target_kind: string; relation: string;
  citation?: string; statement: string; kind: "experimental" | "predicted" | "illustrative" };
type Run = { id: string; model: string; split_revision: string; purpose: string; mlflow_run_id: string | null; source_kind?: "checkpoint_archive"; mlflow_experiment_id?: string; dataset_revision?: string; parameters?: Record<string,string>; artifact_paths?: string[]; logged_metrics?: Record<string, number>; checkpoint_sha256?: Record<string, string> };
type Artifact = { id: string; revision: string; source: string; compounds: Compound[]; evidence: Evidence[]; metrics: Metric[]; runs: Run[]; projections?: Projection[]; morphology_space?: string; source_files?: Record<string,string>; validation_status?: string; demonstration_compound?: string; historical_knn_ready?: boolean; reviewed_knn_ready?: boolean; reference_count?: number; evaluation_notes?: {reference_coverage_status?:string; candidate_targets?:number} };
type Catalog = { reported_metrics: Metric[]; artifacts: Artifact[]; workspace_storage: boolean; preview_mode?: boolean; offline?: boolean; internal_demo?: boolean; demonstration_compound?: string; snapshot?: ResearchSnapshot };
type Workspace = { model: { model_id: string; revision: string } | null; similarity_configured?: boolean };
type Ranking = { compound_id: string; model: { model_id: string; revision: string; score_semantics: string; data_revision: string };
  mode?: "supervised" | "historical_research_knn" | "live_similarity" | "precomputed_similarity";
  warnings?: string[]; candidate_count?: number;
  targets: { gene_id: string; score: number; evidence_ids: string[]; neighbors?: {structural_group:string; canonical_structure:string; tanimoto:number; contribution:number}[]; contributions?: {dimension: number; value: number}[] }[]; interpretation: string };
type Note = { id: number; text: string; created_at: string };

const endpoint = "/api/cellscope";
const { metrics: publicMetrics, ...publicSummary } = publicSnapshot;
const publicCatalog: Catalog = {
  snapshot: publicSummary,
  reported_metrics: publicMetrics.map(row => ({
    ...row, metric: "morphology_reconstruction_cosine", split: "validation",
    source: publicSummary.source, status: publicSummary.status,
  })),
  workspace_storage: false,
  artifacts: [{
    id: "public-demo", revision: "v1", source: "Public molecule examples and recorded aggregate results.",
    compounds: fixtures.compounds, evidence: [], metrics: [], runs: [],
  }],
};
const publicStructures = new Map<string, Molecule>(
  Object.entries(fixtures.structures).map(([key, value]) => [key, {
    ...value,
    atoms: value.atoms.map(({ element, position: [x, y, z] }) => ({ element, position: [x, y, z] })),
    bonds: value.bonds.map(([first, second, order]) => [first, second, order]),
  }]),
);

class RequestError extends Error {
  constructor(readonly status: number) { super(`Request failed (${status}).`); }
}

const metricsLabel: Record<string, string> = { morphology_reconstruction_cosine: "Morphology reconstruction cosine", macro_ap: "Retrieval macro AP",
  recall_at_5: "Retrieval recall at 5", recall_at_10: "Retrieval recall at 10", mrr: "Retrieval mean reciprocal rank" };
const availableModules = sections.flatMap(([, list]) => [...list]);
const noRows = "Import an approved research artifact to populate this view.";

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return <section className="panel"><h2>{title}</h2>{children}</section>;
}

function Metrics({ rows, compact = false }: { rows: Metric[]; compact?: boolean }) {
  if (!rows.length) return <State>{noRows}</State>;
  const groups = [...new Set(rows.map(row => JSON.stringify([row.metric, row.split, row.source])))];
  return <>{groups.slice(0, compact ? 1 : undefined).map(key => {
    const [metric, split, source] = JSON.parse(key) as [string, string, string];
    const entries = rows.filter(row => row.metric === metric && row.split === split && row.source === source);
    return <section className="metric-section" key={key}>
      <div className="metric-caption"><h3>{metricsLabel[metric] ?? metric}</h3><span>{split} split</span></div>
      <ul className="metrics">{entries.map((row, i) => <li key={i}>
        <div><span>{row.model}</span><output>{row.value.toFixed(6)}</output></div>
        <meter min={metric === "morphology_reconstruction_cosine" ? -1 : 0} max={1} value={row.value}
          aria-label={`${row.model} ${metricsLabel[metric] ?? metric}`} />
      </li>)}</ul>
      <p className="fine">{source}. {entries.map(x => x.status.replaceAll("_", " ")).filter((x, i, a) => a.indexOf(x) === i).join(", ")}.</p>
    </section>;
  })}</>;
}

function AdvancedRankingEvidence() {
  const names: Record<string,string> = {chem_knn:"Chemical KNN",gnn:"GNN",gated_fusion:"Adaptive gated fusion"};
  const models = [...advancedValidation.models].sort((a,b)=>b.ap-a.ap).map(m=>({...m,name:names[m.id] ?? m.id,low:m.ci[0],high:m.ci[1]}));
  const gates = Object.entries(advancedValidation.gates).map(([name,value])=>({name,value}));
  const ablations = [{name:"Full fusion",value:advancedValidation.models.find(m=>m.id==="gated_fusion")!.ap},{name:"Without morphology",value:advancedValidation.ablation.without_morphology},{name:"Without fingerprint",value:advancedValidation.ablation.without_fingerprint},{name:"Without graph",value:advancedValidation.ablation.without_graph}];
  return <><Panel title="Final validation selection"><p className="chip">Chemical KNN · selected research model</p><p>64 validation compounds. Three seeds per neural model; one KNN run. Historical rule-based IC50 candidate annotations, not independently reviewed. No new test evaluation. Historical serving parity is verified for the frozen catalog.</p>
  <ul className="metrics">{models.map(m=><li key={m.name}><div><strong>{m.name}</strong><output>{m.ap.toFixed(6)}</output></div><meter min={0} max={1} value={m.ap} aria-label={m.name+" validation macro AP"}/><p className="fine">AP interval [{m.low.toFixed(4)}, {m.high.toFixed(4)}] · R@5 {m.r5.toFixed(4)} · R@10 {m.r10.toFixed(4)} · MRR {m.mrr.toFixed(4)}</p></li>)}</ul></Panel>
  <Panel title="Learned modality gates"><ul className="metrics">{gates.map(g=><li key={g.name}><div><span>{g.name}</span><output>{(100*g.value).toFixed(2)}%</output></div><meter min={0} max={1} value={g.value}/></li>)}</ul><p className="fine">Mean validation gate weights; not causal biological attribution.</p></Panel>
  <Panel title="Inference modality ablation"><ul className="metrics">{ablations.map(a=><li key={a.name}><div><span>{a.name}</span><output>{a.value.toFixed(6)}</output></div><meter min={0} max={1} value={a.value}/></li>)}</ul><p className="fine">Validation macro AP after masking a modality at inference, without retraining. Source: advanced_validation.json, V03, run advanced-20261201T121049239066Z.</p></Panel></>;
}

function ModelMetrics({ rows }: { rows: Metric[] }) {
  const [split, setSplit] = useState("");
  const [family, setFamily] = useState("");
  return <>
    <div className="form-row">
      <label>Metric family<select value={family} onChange={event => setFamily(event.target.value)}>
        <option value="">All families</option><option value="reconstruction">Morphology reconstruction</option><option value="retrieval">Target retrieval</option>
      </select></label>
      <label>Evaluation split<select value={split} onChange={event => setSplit(event.target.value)}>
        <option value="">All splits</option><option value="validation">Validation</option><option value="test">Test</option><option value="train">Train</option>
      </select></label>
    </div>
    <Metrics rows={rows.filter(row => (!split || row.split === split)
      && (!family || (row.metric === "morphology_reconstruction_cosine") === (family === "reconstruction")))} />
  </>;
}

function EvidenceList({ items }: { items: Evidence[] }) {
  return items.length ? <ul className="evidence-list">{items.map(item => <li key={item.id}>
    <p className="chip">{item.kind === "illustrative" ? "Illustrative · synthetic" : item.kind === "predicted" ? "Model-predicted" : "Experimentally documented"}</p>
    <strong>{item.source_id} · {item.relation} · {item.target_id}</strong><p>{item.statement}</p>
    {item.citation && <a href={item.citation} target="_blank" rel="noreferrer">Open evidence source <ArrowUpRight size={13} /></a>}
  </li>)}</ul> : <State>No verified evidence matches this view.</State>;
}

function Graph({ items, selectedId }: { items: Evidence[]; selectedId?: string }) {
  const [linkedOnly, setLinkedOnly] = useState(Boolean(selectedId && items.some(row => [row.source_id, row.target_id].includes(selectedId))));
  const [filter, setFilter] = useState("all");
  const [nodeFilter, setNodeFilter] = useState("all");
  const [idx, setIdx] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [node, setNode] = useState("");
  const matched = items.filter(row => (!linkedOnly || [row.source_id, row.target_id].includes(selectedId ?? "")) && (filter === "all" || row.kind === filter)
    && (nodeFilter === "all" || [row.source_kind, row.target_kind].includes(nodeFilter)));
  const entry = matched[idx];
  if (!items.length) return <State>Import reviewed relationships to inspect compounds, genes, proteins and pathways.</State>;
  return <><div className="form-row">{selectedId && <label className="graph-scope"><input type="checkbox" checked={linkedOnly} onChange={event => { setLinkedOnly(event.target.checked); setIdx(0); setNode(""); }}/> Selected compound only</label>}<label>Relationship<select value={filter} onChange={e => { setFilter(e.target.value); setIdx(0); setNode(""); }}>
    <option value="all">All</option><option value="experimental">Experimental</option><option value="predicted">Predicted</option>{items.some(row => row.kind === "illustrative") && <option value="illustrative">Illustrative</option>}
  </select></label><label>Node type<select value={nodeFilter} onChange={e => { setNodeFilter(e.target.value); setIdx(0); setNode(""); }}>
    {["all", "compound", "gene", "protein", "pathway"].map(x => <option key={x}>{x}</option>)}
  </select></label><label>Edge<select value={idx} onChange={e => { setIdx(+e.target.value); setNode(""); }}>
    {matched.map((x, i) => <option key={x.id} value={i}>{x.source_id} → {x.target_id}</option>)}
  </select></label><label>Graph zoom<input type="range" min=".7" max="1.3" step=".1" value={zoom} onChange={e => setZoom(+e.target.value)} /></label></div>
    {entry ? <><div className="v2-network-frame" style={{zoom}}>
      <SchematicNetwork items={matched} active={entry} select={edge=>setIdx(matched.findIndex(x=>x.id===edge.id))}/>
      </div><div className="graph-surface"><div className="graph-row" style={{ transform: `scale(${zoom})` }}>
      <button onClick={() => setNode(`${entry.source_kind} · ${entry.source_id}`)}>{entry.source_id}</button>
      <span>{entry.relation}</span><button onClick={() => setNode(`${entry.target_kind} · ${entry.target_id}`)}>{entry.target_id}</button></div></div>
      {node && <p role="status">Selected {node}</p>}<EvidenceList items={[entry]} /></> : <State>No matching edges.</State>}</>;
}

export default function WorkspacePage() {
  const [active, setActive] = useState("Dashboard");
  const [finalDemo, setFinalDemo] = useState(false);
  const [dark, setDark] = useState(true);
  const [menu, setMenu] = useState(true);
  const [privateCatalog, setCatalog] = useState<Catalog | null>(null);
  const catalog = privateCatalog ?? publicCatalog;
  const publicDemo = privateCatalog === null;
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [connection, setConnection] = useState("Public demo");
  const [token, setToken] = useState("");
  const [access, setAccess] = useState({ token: "", attempt: 0 });
  const acceptedToken = access.token;
  const [offlineShell, setOfflineShell] = useState(false);
  const notesRequest = useRef(0);
  const [globalSearch, setGlobalSearch] = useState("");
  const moleculeRequest = useRef(0);
  const rankingRequest = useRef(0);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<Compound | null>(null);
  const [retrievalMethod, setRetrievalMethod] = useState<"openphenom_cosine" | "chemical_knn" | "historical_chemical_knn">("openphenom_cosine");
  const [ranking, setRanking] = useState<Ranking | null>(null);
  const [rankingStatus, setRankingStatus] = useState("");
  const [smiles, setSmiles] = useState("");
  const [mol, setMol] = useState<Molecule | null>(null);
  const [molStatus, setMolStatus] = useState("");
  const [atom, setAtom] = useState(0);
  const [angle, setAngle] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [comparison, setComparison] = useState("");
  const [question, setQuestion] = useState("");
  const [answered, setAnswered] = useState("");
  const [note, setNote] = useState("");
  const [notesBusy, setNotesBusy] = useState(false);
  const [notes, setNotes] = useState<Note[]>([]);
  const [noteStatus, setNoteStatus] = useState("");

  useEffect(() => {
    const offlineRoute = window.location.hash.startsWith("#/workspace") &&
      (window.location.protocol === "file:" || Boolean(document.getElementById("cellscope-root")));
    setOfflineShell(offlineRoute);
    const params = new URLSearchParams(offlineRoute ? window.location.hash.split("?")[1] : window.location.search);
    const query = params.get("module");
    setFinalDemo(params.get("demo") === "1");
    if (query && availableModules.includes(query as never)) setActive(query);
    try { setDark(localStorage.getItem("cellscope-v2-theme") !== "light"); } catch { setDark(true); }
    const desktop = window.matchMedia("(min-width: 760px)");
    const syncMenu = () => setMenu(desktop.matches);
    syncMenu();
    desktop.addEventListener("change", syncMenu);
    return () => desktop.removeEventListener("change", syncMenu);
  }, []);
  async function request<T>(path: string, init: RequestInit = {}, access = acceptedToken): Promise<T> {
    const response = await fetch(`${endpoint}${path}`, {
      cache: "no-store", ...init, headers: { "Content-Type": "application/json", ...(access ? { "X-Research-Token": access } : {}) },
    });
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      const error = new RequestError(response.status);
      if (typeof payload.detail === "string") error.message = payload.detail;
      throw error;
    }
    return response.json() as Promise<T>;
  }
  useEffect(() => {
    if (!offlineShell && !acceptedToken) return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort("timeout"), 12000);
    const init = { signal: controller.signal };
    request<Catalog>("/v1/research/catalog", init, acceptedToken)
      .then(async data => {
        if (controller.signal.aborted) return;
        selectCompound(null);
        setComparison("");
        setCatalog(data);
        setConnection(data.offline ? "Offline preview" : data.preview_mode ? "Local preview" : "Connected");
        try {
          const state = await request<Workspace>("/v1/workspace", init);
          if (!controller.signal.aborted) setWorkspace(state);
        } catch {
          // Catalog access does not depend on the optional workspace status endpoint.
        }
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted && controller.signal.reason !== "timeout") return;
        setCatalog(null);
        setConnection(error instanceof RequestError && [401, 403].includes(error.status)
          ? "Access token rejected. Check your token and retry."
          : "Research catalog is unavailable. Try again or continue with the public demo.");
      })
      .finally(() => window.clearTimeout(timeout));
    return () => { window.clearTimeout(timeout); controller.abort(); };
    // Only an explicit access attempt or the standalone offline shell loads the catalog.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [access, offlineShell]);
  function changeAccess(nextToken: string) {
    notesRequest.current++;
    setCatalog(null); setWorkspace(null); setNotes([]); setNote(""); setNoteStatus(""); setNotesBusy(false);
    setGlobalSearch(""); setSearch(""); setComparison(""); setAnswered(""); setQuestion("");
    setRetrievalMethod("openphenom_cosine"); selectCompound(null);
    setConnection(nextToken ? "Connecting" : "Public demo");
    setAccess(previous => ({ token: nextToken, attempt: previous.attempt + 1 }));
    setToken("");
  }
  function go(module: string) {
    setActive(module); setSearch("");
    if (module === "Interactive Molecular Viewer" && selected?.smiles && !mol && !molStatus) void inspect(selected.smiles);
    if (window.innerWidth < 760) setMenu(false);
  }
  const artifacts = catalog?.artifacts ?? [];
  const compoundsById = new Map<string, Compound>();
  for (const row of artifacts.flatMap(a => a.compounds)) {
    const current = compoundsById.get(row.id);
    if (!current || (!current.morphology && row.morphology && row.smiles === current.smiles)) compoundsById.set(row.id, row);
  }
  const compounds = [...compoundsById.values()];
  const evidence = [...new Map(artifacts.slice().reverse().flatMap(a => a.evidence).map(row => [row.id, row])).values()];
  const importedMetrics = artifacts.flatMap(a => a.metrics);
  const hasLeaderReconstruction = importedMetrics.some(row => row.source.startsWith("Leader validation report "));
  const rows = [...(hasLeaderReconstruction ? [] : catalog?.reported_metrics ?? []), ...importedMetrics];
  const runsById = new Map<string, Run>();
  for (const run of artifacts.flatMap(a => a.runs)) {
    const id = run.mlflow_run_id ?? run.id;
    const existing = runsById.get(id);
    if (!existing || (existing.source_kind === "checkpoint_archive" && !run.source_kind)) runsById.set(id, run);
  }
  const runs = [...runsById.values()];
  const archiveRuns = runs.filter(run => run.source_kind === "checkpoint_archive");
  const projections = artifacts.flatMap(a => a.projections ?? []);
  const globalMatches = globalSearch.trim() ? compounds.filter(c => `${c.id} ${c.label}`.toLowerCase().includes(globalSearch.trim().toLowerCase())).slice(0, 6) : [];
  const compoundOwners = new Map(artifacts.slice().reverse().flatMap(artifact =>
    artifact.compounds.filter(compound => compound.morphology).map(compound => [compound.id, artifact] as const)));
  const filtered = compounds.filter(c => `${c.id} ${c.label}`.toLowerCase().includes(search.toLowerCase()));
  const linked = selected ? evidence.filter(e => e.source_id === selected.id || e.target_id === selected.id) : [];
  function selectCompound(c: Compound | null) {
    moleculeRequest.current++;
    rankingRequest.current++;
    setSelected(c); setSmiles(c?.smiles ?? ""); setMol(null); setMolStatus("");
    setRanking(null); setRankingStatus("");
  }
  function pick(c: Compound) { selectCompound(c); setGlobalSearch(""); go("Compound Intelligence"); }
  async function inspect(value = smiles) {
    if (!value.trim()) return;
    const generation = ++moleculeRequest.current;
    setMol(null); setMolStatus("Computing molecular properties…"); setAtom(0); setAngle(0); setZoom(1);
    if (publicDemo) {
      const structure = publicStructures.get(value.trim());
      setMol(structure ?? null);
      setMolStatus(structure ? "" : "The public demo offers stored conformers for the example molecules.");
      return;
    }
    try {
      const result = await request<Molecule>("/v1/research/molecule", { method: "POST", body: JSON.stringify({ smiles: value }) });
      if (generation === moleculeRequest.current) { setMol(result); setMolStatus(""); }
    } catch (error) {
      if (generation === moleculeRequest.current) setMolStatus((error as Error).message);
    }
  }
  async function rank() {
    if (!selected) return;
    const generation = ++rankingRequest.current;
    const source = artifacts.find(artifact => {
      const row = artifact.compounds.find(compound => compound.id === selected.id && compound.smiles === selected.smiles);
      if (!row) return false;
      if (retrievalMethod === "historical_chemical_knn") return artifact.historical_knn_ready;
      if (retrievalMethod === "chemical_knn") return artifact.reviewed_knn_ready;
      return Boolean(row.morphology && (artifact.reference_count || catalog?.internal_demo));
    });
    if (!source) { setRanking(null); setRankingStatus("This compound has no eligible artifact for the selected retrieval method."); return; }
    setRankingStatus("Requesting ranking…"); setRanking(null);
    try {
      const result = await request<Ranking>("/v1/rankings", { method: "POST",
        body: JSON.stringify({ compound_id: selected.id, morphology: selected.morphology, smiles: selected.smiles, top_k: 10, method: retrievalMethod,
          artifact_id: source.id, artifact_revision: source.revision }) });
      if (generation === rankingRequest.current) { setRanking(result); setRankingStatus(""); }
    } catch (error) {
      if (generation === rankingRequest.current) setRankingStatus((error as Error).message);
    }
  }
  async function updateNotes(event?: FormEvent) {
    event?.preventDefault();
    if (!catalog.workspace_storage) return;
    const generation = ++notesRequest.current;
    try {
      setNotesBusy(true); setNoteStatus(event ? "Saving note…" : "Loading notes…");
      if (event && note.trim()) {
        await request("/v1/research/notes", { method: "POST", body: JSON.stringify({ text: note }) });
        if (generation !== notesRequest.current) return;
        setNote("");
      }
      const result = await request<Note[]>("/v1/research/notes");
      if (generation === notesRequest.current) { setNotes(result); setNoteStatus(""); }
    } catch (error) {
      if (generation === notesRequest.current) setNoteStatus((error as Error).message);
    } finally {
      if (generation === notesRequest.current) setNotesBusy(false);
    }
  }
  const demoCompound = compounds.find(compound => compound.id === (catalog?.demonstration_compound ?? artifacts.find(artifact => artifact.reference_count && artifact.demonstration_compound)?.demonstration_compound)) ?? compounds.find(compound => compound.morphology);
  const historicalDemo = artifacts.find(artifact => artifact.historical_knn_ready)?.demonstration_compound;
  const historicalCompound = compounds.find(compound => compound.id === historicalDemo);
  const currentRanking = ranking?.compound_id === selected?.id ? ranking : null;
  function reportText() {
    return ["# CellScope research report", `Generated ${new Date().toISOString()}`,
      `Compound: ${selected?.label ?? "No compound selected"}`,
      ...(catalog?.snapshot ? [`Cohort summary: ${catalog.snapshot.id} @ ${catalog.snapshot.revision} · ${catalog.snapshot.source}`] : []),
      ...artifacts.map(a => `Artifact: ${a.id} @ ${a.revision} · ${a.source} · ${a.validation_status ?? "status unavailable"}`),
      `Historical Member 05 source: ${member05.source} · ${member05.revision}`,
      ...member05.tables.test.filter(row => row.model === "chem_knn").map(row => `Chemical KNN historical test Macro AP ${row.macro_ap} (${row.n_compounds} compounds). Historical replay recorded with rule-based IC50 candidates.`),
      ...rows.map(r => `${r.model}: ${metricsLabel[r.metric] ?? r.metric} = ${r.value} (${r.split}; ${r.source}; ${r.status})`),
      ...(currentRanking ? [`Ranking model: ${currentRanking.model.model_id} @ ${currentRanking.model.revision} · ${currentRanking.model.score_semantics} · ${currentRanking.mode ?? "supervised"} · ${currentRanking.model.data_revision}`,
        ...(currentRanking.candidate_count ? [`Eligible reference candidates: ${currentRanking.candidate_count}`] : []),
        ...(currentRanking.warnings ?? []),
        ...currentRanking.targets.map(x => `${x.gene_id}: ${x.score}`)] : ["No model ranking recorded."]),
      ...linked.map(e => `${e.kind}: ${e.statement}${e.citation ? " · " + e.citation : ""}`),
      "Exploratory prioritization. Direct binding requires orthogonal evidence."].join("\n\n");
  }
  function download() {
    const url = URL.createObjectURL(new Blob([reportText()], { type: "text/markdown" }));
    const link = document.createElement("a"); link.href = url; link.download = "cellscope-research-report.md"; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const table = (list: Compound[]) => list.length ? <div className="table-scroll"><table><caption className="sr-only">Compounds</caption>
    <thead><tr><th>Compound</th><th>Identifier</th><th>Structure</th></tr></thead><tbody>
      {list.map(c => <tr key={c.id}><td><button className="link-button" onClick={() => pick(c)}>{c.label}</button></td>
        <td className="mono">{c.id}</td><td>{c.smiles ? "Available" : "Unavailable"}</td></tr>)}
    </tbody></table></div> : <State>{search ? "No compounds match this search." : noRows}</State>;

  let content: ReactNode;
  switch (active) {
    case "Dashboard":
      content = <DashboardV2 rows={rows} go={go} models={Boolean(workspace?.model || artifacts.some(a => a.historical_knn_ready || a.reference_count) || catalog?.internal_demo)} snapshot={catalog?.snapshot} runs={runs} />;
      break;
    case "Dataset Explorer":
      content = <><Panel title="Artifact provenance">{artifacts.length ? <ul className="plain-list">{artifacts.map(a =>
        <li key={`${a.id}:${a.revision}`}><strong>{a.id} · {a.revision}</strong><p>{a.source} · {a.validation_status ?? "status unavailable"}</p>
        {(a.reference_count ?? a.evaluation_notes?.candidate_targets) && <p className="fine">
          {a.compounds.length} bounded training profiles · {a.reference_count ?? a.evaluation_notes?.candidate_targets} reference gene profiles · {a.morphology_space}
        </p>}
        {a.source_files && <details><summary>Input SHA-256 fingerprints</summary><pre>{JSON.stringify(a.source_files, null, 2)}</pre></details>}</li>)}</ul> : <State>{noRows}</State>}</Panel>
        <Panel title="Search compound records"><label>Find a compound<input value={search} onChange={e => setSearch(e.target.value)} type="search" /></label>{table(filtered)}</Panel></>;
      break;
    case "Compound Intelligence":
      content = <><Panel title="Compound collection"><label>Find a compound<input value={search} onChange={e => setSearch(e.target.value)} type="search" /></label>{table(filtered)}</Panel>
        {selected && <Panel title={selected.label}><p className="mono">{selected.id}</p><p>{selected.smiles ?? "Structure missing."}</p>
          {selected.profile_wells && <p className="fine">{selected.profile_wells} wells contribute to the original-space profile. Aggregation can mask dose and batch effects.</p>}
          {selected.descriptors && Object.keys(selected.descriptors).length > 0 && <dl className="properties">
            {Object.entries(selected.descriptors).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value.toFixed(3)}</dd></div>)}
          </dl>}
          <div className="form-row"><button className="button primary" disabled={!selected.smiles} onClick={() => go("Interactive Molecular Viewer")}>Inspect structure</button>
          <button className="button secondary" onClick={() => go("AI Target Prioritization")}>Target prioritization</button></div><EvidenceList items={linked} /></Panel>}</>;
      break;
    case "Interactive Molecular Viewer":
      content = <Panel title="Molecular structure"><form onSubmit={e => { e.preventDefault(); void inspect(); }} className="form-row">
        <label>Authorized SMILES<input value={smiles} onChange={e => setSmiles(e.target.value)} maxLength={2048} /></label>
        <button className="button primary" type="submit" disabled={!smiles.trim() || molStatus.startsWith("Computing")}>Inspect molecule</button></form>
        {molStatus && <State role="status">{molStatus}</State>}
        {mol && <><dl className="properties"><div><dt>Formula</dt><dd>{mol.formula}</dd></div><div><dt>Molecular weight</dt><dd>{mol.molecular_weight} g/mol</dd></div><div><dt>Coordinates</dt><dd>{mol.geometry}</dd></div></dl>
          {mol.atoms.length ? <><p className="fine">Computed 3D geometry. Experimental coordinates were not supplied.</p>
          <div className="molecule-stage"><MolecularScene key={mol.smiles} molecule={mol} selected={atom} onSelect={setAtom} rotation={angle} zoom={zoom} /></div>
          <div className="form-row"><label>Rotate<input type="range" min="0" max="6.28" step=".05" value={angle} onChange={e => setAngle(+e.target.value)} /></label>
            <label>Zoom<input type="range" min=".5" max="2" step=".05" value={zoom} onChange={e => setZoom(+e.target.value)} /></label>
            <label>Inspect atom<select value={atom} onChange={e => setAtom(+e.target.value)}>{mol.atoms.map((a, index) => <option key={index} value={index}>{index + 1} · {a.element}</option>)}</select></label></div>
          <p className="mono">Atom {atom + 1} · {mol.atoms[atom].element} · {mol.atoms[atom].position.map(x => x.toFixed(2)).join(", ")} Å</p></> : <State>Properties available. No conformer was generated.</State>}</>}
        {!mol && !molStatus && <State>Select an imported compound or enter its authorized structure.</State>}</Panel>;
      break;
    case "AI Target Prioritization":
      content = <><RankingFlow connected={Boolean(workspace?.model || (retrievalMethod === "historical_chemical_knn" && historicalCompound) || (selected?.morphology && (catalog?.internal_demo || workspace?.similarity_configured)))} /><Panel title="Request a ranking">
        <label>Retrieval method<select value={retrievalMethod} onChange={event => {
          rankingRequest.current++; setRanking(null); setRankingStatus("");
          setRetrievalMethod(event.target.value as typeof retrievalMethod);
        }}>
          <option value="openphenom_cosine">OpenPhenom cosine</option><option value="historical_chemical_knn" disabled={!artifacts.some(a => a.historical_knn_ready)}>Chemical KNN · historical IC50 research</option><option value="chemical_knn" disabled={!artifacts.some(a => a.reviewed_knn_ready)}>Chemical KNN · independently reviewed</option>
        </select></label><p>{selected ? `Selected compound: ${selected.label}` : "Select an imported compound first."}</p>
        <div className="form-row"><button className="button secondary" onClick={() => go("Compound Intelligence")}>Choose compound</button>
        <button className="button primary" disabled={publicDemo || !selected || (catalog?.internal_demo && selected.id !== catalog.demonstration_compound) || rankingStatus.startsWith("Requesting")} onClick={() => void rank()}>Request target ranking</button></div>
        {!workspace?.model && <State>{catalog?.internal_demo
          ? "This package contains a precomputed similarity analysis for the selected demonstration compound."
          : historicalCompound ? "Historical Chemical KNN is available for frozen catalog compounds. Candidate IC50 labels lack independent review."
          : workspace?.similarity_configured ? "Eligible catalog profiles can use the morphology-similarity adapter."
          : "Import an authorized original-space reference bundle to run similarity retrieval."}</State>}
        {rankingStatus && <State role="status">{rankingStatus}</State>}
        {currentRanking && <><p>{currentRanking.model.model_id} @ {currentRanking.model.revision} · {currentRanking.model.score_semantics}</p>
          <p>{currentRanking.mode === "live_similarity" ? "Live similarity retrieval" : currentRanking.mode === "precomputed_similarity" ? "Precomputed similarity retrieval" : currentRanking.mode === "historical_research_knn" ? "Historical IC50 research retrieval" : "Supervised prediction"} · {currentRanking.model.data_revision}{currentRanking.candidate_count ? ` · ${currentRanking.candidate_count} candidate genes` : ""}</p>
          <ul>{currentRanking.warnings?.map(warning => <li key={warning}>{warning}</li>)}</ul><ol>{currentRanking.targets.map(target =>
          <li key={target.gene_id}>{target.gene_id} · <span className="mono">{target.score}</span></li>)}</ol>
          <p>{currentRanking.interpretation}</p><button className="link-button" onClick={() => go("Explainable AI Center")}>Inspect linked evidence <ArrowUpRight size={14} /></button></>}</Panel></>;
      break;
    case "Explainable AI Center":
      content = <Panel title="Ranking evidence">
        {currentRanking?.targets.some(target => target.contributions?.length) && <><h3>Cosine contributions by candidate gene</h3>
          <p>Each term is a product of normalized embedding coordinates. These dimensions have no established biological interpretation.</p>
          {currentRanking.targets.map(target => <details key={target.gene_id}><summary>{target.gene_id} · cosine {target.score.toFixed(4)}</summary>
            <ul>{target.contributions?.map(item => <li key={item.dimension}>Feature {item.dimension} · {item.value.toFixed(6)}</li>)}</ul>
          </details>)}</>}
        {currentRanking?.targets.some(target => target.neighbors?.length) && <>
          <h3>Training-neighbor score contributions</h3>
          <p>Each term is the original scorer's weight for a training compound with a recorded positive. A term concerns the training neighbor. Historical rule-based IC50 candidates lack independent review and do not establish query binding.</p>
          {currentRanking.targets.map(target => <details key={target.gene_id}><summary>{target.gene_id} · {target.score.toFixed(4)}</summary>
            <ul>{target.neighbors?.map(neighbor => <li key={neighbor.structural_group}>
              {neighbor.structural_group} · {neighbor.canonical_structure} · Tanimoto {neighbor.tanimoto.toFixed(4)} · contribution {neighbor.contribution.toFixed(6)}
            </li>)}</ul></details>)}
        </>}
        <p>Evidence is shown only when the adapter supplies traceable IDs.</p>
        <EvidenceList items={currentRanking ? evidence.filter(item => currentRanking.targets.some(t => t.evidence_ids.includes(item.id))) : []} /></Panel>;
      break;
    case "Model Comparison":
      content = <><AdvancedRankingEvidence /><RetrievalEvidence /><Panel title="Reported and imported metrics"><p>Reconstruction cosine measures feature recovery. Retrieval AP measures recovery of annotated associations. Compare results only within the same metric, split and documented cohort.</p><ModelMetrics rows={rows} /></Panel><Panel title="Research evaluation records"><p>Use the catalog to inspect evidence for model behavior and held-out generalization.</p><div className="form-row"><button className="button secondary" onClick={() => go("Experiment History")}>Experiments and MLflow</button><button className="button secondary" onClick={() => go("Explainable AI Center")}>Explainability</button></div><p className="fine">Ablation, error analysis and scaffold robustness require approved run records with a defined cohort and split.</p></Panel><Architecture /></>;
      break;
    case "AI Architecture Explorer":
      content = <Architecture />;
      break;
    case "Experiment History":
      content = <Panel title="Experiment records">
        <p><strong>Advanced validation · {advancedValidation.run}</strong></p>
        <p className="mono">Split SHA-256 {advancedValidation.split_sha256}</p>
        <p>GNN and gated fusion ran with three final seeds each. {archiveRuns.length
          ? "The verified checkpoint archive supplies original MLflow run references and logged validation AP. The full file-store was not supplied."
          : "The advanced validation identifier comes from the summary. Import the verified archive to display its original run references."}</p><p>Member 05 saved aggregate tables. No original run ID is present in the attachment. Retrospective runs are logged by the Colab completion notebook.</p>{runs.length ? <ul className="plain-list">{runs.map((run, i) => <li key={i}>
        <strong>{run.model} · {run.id}</strong><p>{run.purpose}</p><span className="mono">Split {run.split_revision}{run.mlflow_run_id ? ` · MLflow${run.source_kind === "checkpoint_archive" ? " reference" : ""} ${run.mlflow_run_id}` : ""}</span>
        {run.dataset_revision && <p>Dataset {run.dataset_revision}</p>}
        {run.mlflow_experiment_id && <p>Supplied MLflow experiment {run.mlflow_experiment_id} · Checkpoint archive verified</p>}
        {run.parameters && Object.keys(run.parameters).length > 0 && <details><summary>{run.source_kind === "checkpoint_archive" ? "Recorded epoch and summary configuration" : "Run configuration"}</summary><pre>{JSON.stringify(run.parameters, null, 2)}</pre></details>}
        {Object.keys(run.logged_metrics ?? {}).length > 0 && <details><summary>Logged MLflow metrics</summary><pre>{JSON.stringify(run.logged_metrics, null, 2)}</pre></details>}
        {run.artifact_paths?.length ? <details><summary>Artifact references and checkpoint hashes</summary><ul>
          {run.artifact_paths.map(path => <li key={path}>{path}{run.checkpoint_sha256?.[path] && <code> · SHA-256 {run.checkpoint_sha256[path]}</code>}</li>)}
        </ul></details> : null}
      </li>)}</ul> : <State>Import approved experiment metadata or MLflow run IDs.</State>}</Panel>;
      break;
    case "Biological Knowledge Graph":
      content = <Panel title="Relationship explorer">{selected && <p className="fine">Selected compound: {selected.label} · {linked.length} linked records.</p>}<Graph key={selected?.id} items={evidence} selectedId={selected?.id} /></Panel>;
      break;
    case "Gene and Pathway Explorer":
      content = <Panel title="Gene, protein and pathway evidence"><label>Search identifiers<input value={search} onChange={e => setSearch(e.target.value)} type="search" /></label>
        <EvidenceList items={evidence.filter(row => (row.source_kind !== "compound" || row.target_kind !== "compound")
          && `${row.source_id} ${row.target_id}`.toLowerCase().includes(search.toLowerCase()))} /></Panel>;
      break;
    case "Research Assistant": {
      const terms = answered.toLowerCase().match(/[a-z0-9_-]{3,}/g)?.filter(t => !["the","for","are","what","which","about","show","with"].includes(t)) ?? [];
      const hits = evidence.filter(e => terms.some(term => `${e.source_id} ${e.target_id} ${e.relation} ${e.statement}`.toLowerCase().includes(term))).slice(0, 8);
      content = <Panel title="Evidence-grounded search"><p>Search imported citations by gene, compound or topic. Results quote the available evidence.</p>
        <form className="form-row" onSubmit={e => { e.preventDefault(); setAnswered(question); }}><label>Research question<input value={question} onChange={e => setQuestion(e.target.value)} /></label>
          <button className="button primary" type="submit" disabled={!question.trim()}>Find evidence</button></form>
        {answered ? <EvidenceList items={hits} /> : <State>Enter a research question to look for supporting records.</State>}</Panel>;
      break;
    }
    case "Cell Morphology Explorer":
      content = <Panel title="OpenPhenom feature inspection"><p>Inspect the original embedding coordinates for imported compounds. A feature dimension is an embedding coordinate.</p>
        <label>Compound<select value={selected?.id ?? ""} onChange={e => selectCompound(compounds.find(c => c.id === e.target.value) ?? null)}>
          <option value="">Choose a compound</option>{compounds.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select></label>
        <label>Compare phenotype<select value={comparison} onChange={event => setComparison(event.target.value)}>
          <option value="">Select a reference compound</option>{compounds.filter(c => c.morphology && c.id !== selected?.id).map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
        </select></label>
        {(() => {
          const reference = compounds.find(c => c.id === comparison && c.id !== selected?.id);
          const source = compoundOwners.get(selected?.id ?? "");
          const sameArtifact = source && source === compoundOwners.get(reference?.id ?? "");
          if (!selected?.morphology || !reference?.morphology || !sameArtifact || !source.morphology_space) return <p className="fine">Comparison requires both profiles from the same artifact with a declared embedding space.</p>;
          const a = selected.morphology, b = reference.morphology;
          const norm = Math.hypot(...a) * Math.hypot(...b);
          const similarity = norm > 0 ? a.reduce((sum, value, i) => sum + value * b[i], 0) / norm : NaN;
          return <p className="mono">{Number.isFinite(similarity) ? `Phenotype cosine ${similarity.toFixed(4)} · ${source.morphology_space} · ${source.revision}` : "Cosine undefined for zero-length profiles."}</p>;
        })()}
        {selected?.morphology ? <details><summary>Inspect 384 feature values</summary><div className="feature-list">{selected.morphology.map((n, i) => <span key={i}>F{i} · {n.toFixed(4)}</span>)}</div></details> : <State>No embedding is available for this selection.</State>}<ArtifactProjection key={catalog?.artifacts.map(a => `${a.id}:${a.revision}`).join("|")} datasets={projections} compound={selected?.id} /></Panel>;
      break;
    case "Dose Analysis":
      content = <Panel title="Recorded dose coverage"><p>Values are displayed in µM. Dose–response effects require a verified repeated design.</p>
        {compounds.some(c => c.dose_um.length) ? <ul className="plain-list">{compounds.filter(c => c.dose_um.length).map(c => <li key={c.id}>
          <strong>{c.label}</strong><p className="mono">{[...new Set(c.dose_um)].sort((a,b) => a-b).join(", ")} µM</p></li>)}</ul> : <State>No approved dose records have been imported.</State>}</Panel>;
      break;
    case "Compound Comparison":
      content = <Panel title="Compare two compounds"><div className="form-row"><label>First compound<select value={selected?.id ?? ""} onChange={e => selectCompound(compounds.find(c => e.target.value === c.id) ?? null)}>
        <option value="">Choose compound</option>{compounds.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select></label>
        <label>Second compound<select value={comparison} onChange={e => setComparison(e.target.value)}><option value="">Choose compound</option>
          {compounds.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}</select></label></div>
        {selected?.id === comparison && <State>Select two distinct compounds.</State>}
        {table(compounds.filter(c => c.id === selected?.id || c.id === comparison))}
        {selected && comparison && selected.id !== comparison && (() => {
          const other = compounds.find(c => c.id === comparison);
          const descriptors = Object.entries(selected.descriptors ?? {}).filter(([key]) => typeof other?.descriptors?.[key] === "number");
          return descriptors.length ? <div className="table-scroll"><table><caption>Shared molecular descriptors</caption>
            <thead><tr><th>Descriptor</th><th>{selected.label}</th><th>{other?.label}</th></tr></thead>
            <tbody>{descriptors.map(([key, value]) => <tr key={key}><th>{key}</th><td>{value.toFixed(3)}</td>
              <td>{other!.descriptors![key].toFixed(3)}</td></tr>)}</tbody></table></div>
            : <State>No shared molecular descriptors for this pair.</State>;
        })()}</Panel>;
      break;
    case "Research Workspace":
      content = <Panel title="Private research notes"><p>Notes require internal authentication and configured PostgreSQL storage.</p>
        <form onSubmit={updateNotes}><label>Research note<textarea disabled={!catalog.workspace_storage} value={note} onChange={e => setNote(e.target.value)} maxLength={5000} rows={4} /></label>
          <div className="form-row"><button className="button primary" type="submit" disabled={!catalog.workspace_storage || notesBusy || !note.trim()}>Save note</button>
          <button className="button secondary" type="button" disabled={!catalog.workspace_storage || notesBusy} onClick={() => void updateNotes()}>Load notes</button></div></form>
        {noteStatus && <State role="status">{noteStatus}</State>}<ul className="plain-list">{notes.map(n => <li key={n.id}><span className="mono">{n.created_at}</span><p>{n.text}</p></li>)}</ul></Panel>;
      break;
    case "Research Report Generator":
      content = <Panel title="Export research report"><p>Includes the current selection, available metrics, artifact revisions and linked evidence.</p>
        <button className="button primary" onClick={download}>Download Markdown <ArrowDownToLine size={16} /></button>
        <details><summary>Preview report</summary><pre>{reportText()}</pre></details></Panel>;
      break;
    default:
      content = <><Panel title="Scientific evidence and limitations"><p>CellScope AI explores compound–gene hypotheses using cell morphology and molecular representations. Morphological similarity does not establish direct binding.</p>
        <p>Raw microscopy experiments and supervised Siamese retrieval remain pending. Unknown interactions stay unlabeled.</p>
        <Link href="/#workflow">Open the scientific workflow <ArrowUpRight size={14} /></Link></Panel><Architecture /></>;
  }

  return <div className={`workspace ${dark ? "theme-dark" : ""}`}>
    <a className="skip" href="#workspace-main">Skip to main content</a>
    <header className="workspace-header"><button className="icon-button" aria-label="Toggle navigation" aria-expanded={menu} onClick={() => setMenu(!menu)}><Menu size={20} /></button>
      <Wordmark /><span className="workspace-heading">Research workspace</span><div className="header-tools"><span className="connection" role="status"><i />{connection}</span>
      <button className="icon-button" aria-label={dark ? "Use light theme" : "Use dark theme"} onClick={() => {
        try { localStorage.setItem("cellscope-v2-theme", dark ? "light" : "dark"); } catch { /* Keep theme in memory. */ }
        setDark(!dark);
      }}>{dark ? <Sun size={18} /> : <Moon size={18} />}</button></div></header>
    <div className={`workspace-body ${menu ? "menu-open" : ""}`}>
      {menu && <aside className="sidebar"><nav aria-label="Research modules">{sections.map(([group, list]) => <section key={group}>
        <h2>{group}</h2>{list.map(module => <button key={module} onClick={() => go(module)}
          aria-current={active === module ? "page" : undefined}>{(() => {
            const Icon = contexts[module]?.icon ?? FlaskConical; return <Icon size={16} aria-hidden="true"/>;
          })()}{module}</button>)}</section>)}</nav>
      </aside>}
      <main id="workspace-main" className="workspace-main" data-module={active}>
        <div className="breadcrumbs"><Link href="/">CellScope AI</Link><span>/</span><span>{active}</span></div>
        <div className="global-compound-search">
          <label>Global compound search<input type="search" value={globalSearch} placeholder="Search the compound catalog"
            onChange={event => setGlobalSearch(event.target.value)} onKeyDown={event => { if (event.key === "Escape") setGlobalSearch(""); }} /></label>
          {globalSearch.trim() && <div className="global-compound-results">
            {globalMatches.length ? globalMatches.map(compound => <button type="button" key={compound.id} onClick={() => pick(compound)}>
              {compound.label}<span>{compound.id}</span></button>) : <p role="status">No matching catalog compounds.</p>}
          </div>}
        </div>
        {!offlineShell && <details className="access"><summary>Internal access <ChevronDown size={14} aria-hidden="true" /></summary>
          <form className="form-row" onSubmit={e => { e.preventDefault(); if (token.trim()) changeAccess(token.trim()); }}>
            <label>Research access token<input type="password" value={token} autoComplete="off" onChange={e => setToken(e.target.value)} /></label>
            <button className="button secondary" disabled={!token.trim() || connection === "Connecting"}>Connect catalog</button>
            {acceptedToken && <button type="button" className="button secondary" onClick={() => changeAccess("")}>Return to public demo</button>}
          </form>
          <p className="fine">Use a token issued by the project team to open the private catalog.</p>
        </details>}
        {publicDemo && !offlineShell && <State>
          <strong>Public demonstration.</strong> Explore example molecules and recorded aggregate evaluation results. Example conformers are computed geometry. Live ranking, research records and saved notes require internal access.
          <div className="form-row">
            <button className="button secondary" onClick={() => pick(compounds[0])}>Explore example molecules</button>
            <button className="button secondary" onClick={() => go("Model Comparison")}>View recorded evaluation</button>
          </div>
        </State>}
        {catalog?.preview_mode && !catalog.internal_demo && <State>
          <strong>{catalog.offline ? "Offline design preview." : "Local preview."}</strong> Example catalog records are illustrative. Molecule geometry is computed from named SMILES.
          Live rankings, experimental evidence and research storage are unavailable in preview mode.
          {active === "Dashboard" && compounds[0] && <div><button className="link-button" onClick={() => pick(compounds[0])}>Open demonstration compound <ArrowUpRight size={14} /></button></div>}
        </State>}
        {((finalDemo && !publicDemo) || catalog?.internal_demo) && <State>
          <strong>Competition demonstration.</strong> Research use only. Follow the research journey from structure to explanation and report.
          {demoCompound ? <div><button className="link-button" onClick={() => { setRetrievalMethod("openphenom_cosine"); pick(demoCompound); }}>Open internal demonstration compound <ArrowUpRight size={14}/></button></div>
            : <p>No original-space demo bundle is connected.</p>}
          {historicalCompound && <div><button className="link-button" onClick={() => {
            setRetrievalMethod("historical_chemical_knn"); selectCompound(historicalCompound); go("AI Target Prioritization");
          }}>Open historical KNN demonstration <ArrowUpRight size={14}/></button></div>}
        </State>}
        {active !== "Dashboard" && <h1 className="module-title">{active}</h1>}
        {connection === "Connecting" && <div className="v2-loading" role="status"><span/>Loading research workspace…</div>}
        {!["Connected", "Offline preview", "Local preview", "Connecting", "Public demo"].includes(connection) && <State role="alert">{connection}</State>}
        <ResearchJourney go={go} compound={selected?.label??null}/>
        {active !== "Dashboard" && <ContextStrip module={active}/>}
        <div className="v2-view" key={active}>{!(active === "Explainable AI Center" && currentRanking?.targets.some(target => target.contributions?.length || target.neighbors?.length))
          && <SpecializedView module={active} rows={rows} snapshot={catalog?.snapshot} importedProjection={projections.length > 0} />}{content}</div>
      </main>
    </div>
  </div>;
}
