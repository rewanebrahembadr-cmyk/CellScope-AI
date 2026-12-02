"use client";

import { Activity, ArrowRight, Atom, Blend, ChevronRight, CircleDot, Crosshair, Database, FileCheck2, Fingerprint, FlaskConical, GitBranch, Microscope, Network, ScanLine, SlidersHorizontal } from "lucide-react";
import { useEffect, useRef, useState } from "react";

type Metric = { model: string; value: number; metric: string; split: string; source: string; status: string };
const channels = [
  {label:"Nuclear", color:"#b7b6eb", shades:["#b3a9e7","#8077b6"]},
  {label:"Cytoplasm", color:"#7addba", shades:["#7bd1a7","#40937d"]},
  {label:"Organelle", color:"#e8bb78", shades:["#efb56c","#a36b52"]},
];
const fields = [17, 39, 83];
const oscillation = (n: number) => ((Math.sin(n * 9.157 + 2.132) * 8723.149) % 1 + 1) % 1;

export function MicroscopyPreview({ compact = false }: { compact?: boolean }) {
  const canvas=useRef<HTMLCanvasElement>(null);
  const [selected,setSelected]=useState([true,true,true]);
  const [field,setField]=useState(0);
  useEffect(()=>{
    const ctx=canvas.current?.getContext("2d"); if(!ctx)return;
    const w=640,h=410,key=fields[field];
    ctx.fillStyle="#071e1b";ctx.fillRect(0,0,w,h);
    ctx.globalCompositeOperation="screen";
    for(let i=0;i<47;i++){
      const x=oscillation(i*7+key)*w,y=oscillation(i*8+key)*h,r=8+oscillation(i+key)*17;
      const angle=oscillation(i*78+key)*Math.PI;
      ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.scale(1,.65+oscillation(i+8)*.4);
      if(selected[1]){
        const halo=ctx.createRadialGradient(0,0,r*.35,0,0,r*1.7);
        halo.addColorStop(0,"#315b4850");halo.addColorStop(.68,channels[1].shades[i%2]+"70");halo.addColorStop(1,"#183e3300");
        ctx.fillStyle=halo;ctx.beginPath();ctx.ellipse(0,0,r*1.72,r*1.35,0,0,Math.PI*2);ctx.fill();
        ctx.strokeStyle="#76b99e45";ctx.lineWidth=.9;ctx.stroke();
      }
      if(selected[0]){
        const nucleus=ctx.createRadialGradient(-2,-2,1,0,0,r*.63);
        nucleus.addColorStop(0,channels[0].shades[i%2]+"db");nucleus.addColorStop(1,"#4e426500");
        ctx.fillStyle=nucleus;ctx.beginPath();ctx.ellipse(0,0,r*.73,r*.54,0,0,Math.PI*2);ctx.fill();
      }
      if(selected[2]) for(let k=0;k<8;k++){
        const a=oscillation(i+k*3+key)*6.28, d=r*(.5+oscillation(i*3+k)*.8);
        ctx.fillStyle=channels[2].shades[k%2]+"aa";ctx.beginPath();
        ctx.ellipse(Math.cos(a)*d,Math.sin(a)*d,1.8,.85,a,0,6.28);ctx.fill();
      }
      ctx.restore();
    }
    ctx.globalCompositeOperation="source-over";
  },[selected,field]);
  return <div className={`v2-micro ${compact?"compact":""}`}>
    <div className="v2-micro-graphic"><canvas ref={canvas} width={640} height={410} role="img" aria-label="Synthetic microscopy-inspired field with selectable channels"/>
      <span className="v2-image-tag">ILLUSTRATIVE FIELD · NO MICROSCOPY DATA</span>
    </div>
    <div className="v2-micro-controls"><div>{channels.map((ch,i)=><button key={ch.label} aria-pressed={selected[i]}
      onClick={()=>setSelected(selected.map((v,j)=>j===i?!v:v))}><i style={{background:ch.color}}/>{ch.label}</button>)}</div>
      {!compact&&<label>Illustrative field<select value={field} onChange={e=>setField(+e.target.value)}>
        {fields.map((_,i)=><option key={i} value={i}>Field {i+1}</option>)}</select></label>}
    </div>
  </div>;
}

export type ResearchSnapshot = {
  id: string;
  revision: string;
  source: string;
  morphology_dimensions: number;
  partitions: { split: string; wells: number; groups: number }[];
};

function CoverageChart({ snapshot }: { snapshot?: ResearchSnapshot }) {
  const [mode,setMode]=useState<"wells"|"groups">("wells");
  const [selected,setSelected]=useState(0);
  if (!snapshot?.partitions.length) return <div className="v2-chart"><h3>Frozen compound split</h3><p>Awaiting a cohort summary.</p></div>;
  const knownSplits = snapshot.partitions;
  const total=knownSplits.reduce((a,b)=>a+b[mode],0);
  return <div className="v2-chart v2-coverage">
    <div className="v2-inline-title"><div><span className="eyebrow">TEAM-REPORTED COHORT</span><h3>Frozen compound split</h3></div>
    <label>Measure<select value={mode} onChange={e=>setMode(e.target.value as "wells"|"groups")}>
      <option value="wells">Compound wells</option><option value="groups">Structural groups</option></select></label></div>
    <div className="v2-stacked" aria-label="Split proportions">{knownSplits.map((entry,i)=><button key={entry.split}
      title={`${entry.split}: ${entry[mode].toLocaleString()}`} aria-pressed={i===selected} onClick={()=>setSelected(i)}
      style={{width:`${entry[mode]/total*100}%`}}><span className="sr-only">{entry.split}</span></button>)}</div>
    <div className="v2-chart-footer" role="status"><strong>{knownSplits[selected].split} · {knownSplits[selected][mode].toLocaleString()} {mode}</strong>
      <span>{total.toLocaleString()} total</span></div>
    <p className="fine">{snapshot.source} · {snapshot.revision}</p>
  </div>;
}

function ResearchScores({ rows }: { rows: Metric[] }) {
  const matches=rows.filter(x=>x.metric==="morphology_reconstruction_cosine" && x.split==="validation" && x.status==="team_reported");
  const [selected,setSelected]=useState(0);
  const [range,setRange]=useState<"full"|"detail">("detail");
  if (!matches.length) return <div className="v2-chart"><h3>Validation reconstruction</h3><p>Waiting for available metric records.</p></div>;
  const active=matches[Math.min(selected,matches.length-1)];
  const lower=range==="detail"?Math.floor(Math.min(...matches.map(row=>row.value))*100)/100:-1;
  return <div className="v2-chart v2-scores">
    <div className="v2-inline-title"><div><span className="eyebrow">VALIDATION · TEAM REPORTED</span><h3>Morphology reconstruction</h3></div>
      <label>Scale<select value={range} onChange={e=>setRange(e.target.value as "full"|"detail")}><option value="detail">Detail</option><option value="full">Full range</option></select></label></div>
    <div className="v2-bar-chart">{matches.map((row,i)=><button key={row.model} onClick={()=>setSelected(i)}
      aria-pressed={selected===i} title={row.value.toFixed(10)}>
      <span>{row.model}</span><span className="v2-bar-track"><span style={{width:`${Math.min(100,Math.max(0,(row.value-lower)/(1-lower)*100))}%`}}/></span>
      <b>{row.value.toFixed(4)}</b></button>)}</div>
    <div className="v2-chart-footer" role="status"><strong>{active.model} · {active.value.toFixed(10)}</strong><span>Axis {lower.toFixed(2)}–1.00</span></div>
    <p className="fine">Reconstruction cosine measures feature recovery. Retrieval accuracy is a separate evaluation.</p>
  </div>;
}

function ProjectionPreview({ mode = "cells" }: { mode?: "cells" | "molecules" }) {
  const [layout,setLayout]=useState("PCA");
  const [group,setGroup]=useState("all");
  const [point,setPoint]=useState(8);
  const canvas=useRef<HTMLCanvasElement>(null);
  const dots=Array.from({length:105},(_,i)=>{
    const category=i%3, spread=layout==="PCA"?1:.72;
    const x=70+category*190+(oscillation(i*3+2)-.5)*172*spread;
    const y=148+(category===1?-37:category===2?25:0)+(oscillation(i*5+9)-.5)*146*spread;
    return {x,y,category,i};
  });
  useEffect(()=>{
    const ctx=canvas.current?.getContext("2d");if(!ctx)return;
    ctx.fillStyle="#0f2622";ctx.fillRect(0,0,600,300);
    ctx.strokeStyle="#39534b";ctx.lineWidth=1;
    for(let x=40;x<600;x+=40){ctx.beginPath();ctx.moveTo(x,12);ctx.lineTo(x,279);ctx.stroke();}
    for(let y=30;y<280;y+=36){ctx.beginPath();ctx.moveTo(20,y);ctx.lineTo(584,y);ctx.stroke();}
    for(const dot of dots){
      if(group!=="all" && String(dot.category)!==group)continue;
      ctx.fillStyle=["#87edbb","#eab478","#adbae9"][dot.category];
      ctx.beginPath();ctx.arc(dot.x+42,dot.y,dot.i===point?6:3.1,0,6.28);ctx.fill();
      if(dot.i===point){ctx.strokeStyle="#fff";ctx.lineWidth=2;ctx.beginPath();ctx.arc(dot.x+42,dot.y,9,0,6.28);ctx.stroke();}
    }
  },[dots,group,point]);
  const shown=dots.filter(d=>group==="all"||String(d.category)===group);
  return <div className="v2-chart v2-projection"><div className="v2-inline-title"><div><span className="eyebrow">ILLUSTRATIVE · SYNTHETIC COORDINATES</span>
    <h3>{mode==="molecules"?"Molecular similarity map":"Morphology projection viewer"}</h3></div>
    <label>Display<select aria-label="Projection display" value={layout} onChange={e=>setLayout(e.target.value)}><option>PCA</option><option>UMAP</option></select></label></div>
    <div className="v2-plot"><canvas ref={canvas} width={600} height={300} role="img" aria-label={`Illustrative ${layout} layout, not a calculated projection`}
      onClick={event=>{const bounds=event.currentTarget.getBoundingClientRect(),x=(event.clientX-bounds.left)*600/bounds.width,y=(event.clientY-bounds.top)*300/bounds.height;
        const closest=shown.reduce((best, d)=>Math.hypot(d.x+42-x,d.y-y)<Math.hypot(best.x+42-x,best.y-y)?d:best);setPoint(closest.i);}}/>
      <span>{layout} layout example</span></div>
    <div className="v2-micro-controls"><label>Example cluster<select value={group} onChange={e=>{setGroup(e.target.value);setPoint(e.target.value==="all"?8:+e.target.value);}}>
      <option value="all">All clusters</option><option value="0">A · mint</option><option value="1">B · amber</option><option value="2">C · lilac</option></select></label>
      <label>Inspect point<select value={point} onChange={e=>setPoint(+e.target.value)}>{shown.map(d=><option key={d.i} value={d.i}>Example {d.i+1}</option>)}</select></label></div>
    <p className="fine">Example {point+1} is selected. Neither layout is fitted to CellScope data.</p>
  </div>;
}

function Heatmap() {
  const [selected,setSelected]=useState([0,0]);
  const rows=["Morphology","Fingerprint","Graph","Fusion"];
  const levels=["Low","Moderate","Elevated","High"];
  return <div className="v2-chart"><span className="eyebrow">ILLUSTRATIVE · NO MODEL ATTRIBUTIONS</span><h3>Feature contribution matrix</h3>
    <div className="v2-heatmap" aria-label="Illustrative feature contribution heatmap">{rows.map((r,i)=>
      <div key={r}><span>{r}</span>{levels.map((_,j)=><button key={j} aria-pressed={selected[0]===i&&selected[1]===j}
        aria-label={`${r}, example feature ${j+1}`} title={levels[(i*7+j*3)%4]}
        data-level={(i*7+j*3)%4} onClick={()=>setSelected([i,j])}>{j+1}</button>)}</div>)}</div>
    <p className="fine" role="status">{rows[selected[0]]} · Example feature {selected[1]+1} · {levels[(selected[0]*7+selected[1]*3)%4]} illustrative intensity.</p>
  </div>;
}

function DoseSketch() {
  const [setting,setSetting]=useState(4);
  const canvas=useRef<HTMLCanvasElement>(null);
  useEffect(()=>{
    const ctx=canvas.current?.getContext("2d");if(!ctx)return;
    ctx.fillStyle="#102723";ctx.fillRect(0,0,640,220);
    ctx.strokeStyle="#426258";ctx.lineWidth=1;
    for(let i=1;i<7;i++){ctx.beginPath();ctx.moveTo(i*90,15);ctx.lineTo(i*90,204);ctx.stroke();}
    for(let i=1;i<5;i++){ctx.beginPath();ctx.moveTo(18,i*43);ctx.lineTo(618,i*43);ctx.stroke();}
    const curve=(x:number)=>182-143/(1+Math.exp(-(x-260-setting*10)/62));
    ctx.beginPath();ctx.moveTo(35,curve(35));
    for(let x=36;x<610;x++)ctx.lineTo(x,curve(x));
    ctx.strokeStyle="#89efbf";ctx.lineWidth=3;ctx.stroke();
    ctx.fillStyle="#e9b477";ctx.beginPath();ctx.arc(260+setting*10,curve(260+setting*10),5,0,6.28);ctx.fill();
  },[setting]);
  return <div className="v2-chart"><span className="eyebrow">ILLUSTRATIVE · UNITLESS</span><h3>Dose–response view</h3>
    <div className="v2-plot"><canvas width={640} height={220} ref={canvas} role="img" aria-label="Illustrative sigmoid curve, unrelated to any compound"/></div>
    <label>Example transition position<input type="range" min="0" max="10" value={setting} onChange={e=>setSetting(+e.target.value)}/></label>
    <p className="fine">No measured dose–response curves are available in this design preview.</p>
  </div>;
}

export const contexts: Record<string,{label:string; summary:string; icon:typeof Activity}> = {
  "Research Workspace":{label:"PRIVATE NOTES",summary:"Persistent storage is unavailable in this preview.",icon:FileCheck2},
  "Research Report Generator":{label:"REPRODUCIBLE OUTPUT",summary:"Generate a local report with available provenance and scope labels.",icon:FileCheck2},
  "Dataset Explorer":{label:"FROZEN DATA STRUCTURE",summary:"The provided partitions preserve structural-group boundaries.",icon:Database},
  "Cell Morphology Explorer":{label:"IMAGE & EMBEDDING VIEWS",summary:"Inspect a synthetic channel overlay and try the projection controls.",icon:Microscope},
  "Compound Intelligence":{label:"COMPOUND IDENTITIES",summary:"Select a named example to open its computed structure.",icon:FlaskConical},
  "Interactive Molecular Viewer":{label:"COMPUTED CONFORMERS",summary:"Rotate and zoom. Inspect atoms by clicking them or using the selector.",icon:Atom},
  "Compound Comparison":{label:"MATCHED STRUCTURES",summary:"Compare named examples and inspect a clearly illustrative similarity map.",icon:Fingerprint},
  "Dose Analysis":{label:"DOSE SEMANTICS",summary:"Record measured concentration separately from dose–response effects.",icon:Activity},
  "AI Target Prioritization":{label:"REVIEWED MODEL REQUIRED",summary:"Ranking and uncertainty remain unavailable until a reviewed model is connected.",icon:Crosshair},
  "Explainable AI Center":{label:"MODEL EVIDENCE",summary:"The matrix rehearses interaction patterns without claiming attributions.",icon:ScanLine},
  "Gene and Pathway Explorer":{label:"BIOLOGICAL CONTEXT",summary:"Inspect relation provenance before drawing a biological conclusion.",icon:Network},
  "Biological Knowledge Graph":{label:"RELATIONSHIP EXPLORER",summary:"Select nodes and filter edge evidence. The built-in edge is synthetic.",icon:Network},
  "Research Assistant":{label:"EVIDENCE RETRIEVAL",summary:"Search locally available records. The preview does not generate biological claims.",icon:Crosshair},
  "Model Comparison":{label:"METRIC PROVENANCE",summary:"Reconstruction and retrieval are evaluated separately.",icon:Blend},
  "Experiment History":{label:"REPRODUCIBLE EXPERIMENTS",summary:"Review run metadata and partition lineage before comparing outputs.",icon:GitBranch},
  "Methodology and Scientific Evidence":{label:"METHODS & LIMITATIONS",summary:"Distinguish implemented encoders from pending real-data experiments.",icon:Activity},
};

export function ContextStrip({ module }: { module:string }) {
  const item=contexts[module]; if(!item)return null;
  const Icon=item.icon;
  return <div className="v2-context"><Icon size={21}/><span className="eyebrow">{item.label}</span><p>{item.summary}</p></div>;
}

export function SpecializedView({ module, rows, snapshot, importedProjection }: {module:string;rows:Metric[];snapshot?:ResearchSnapshot;importedProjection:boolean}) {
  switch(module) {
    case "Dataset Explorer": return <CoverageChart snapshot={snapshot}/>;
    case "Cell Morphology Explorer": return <div className="v2-viz-grid"><MicroscopyPreview/>{!importedProjection && <ProjectionPreview/>}</div>;
    case "Compound Comparison": return <ProjectionPreview mode="molecules"/>;
    case "Dose Analysis": return <DoseSketch/>;
    case "Explainable AI Center": return <Heatmap/>;
    case "Model Comparison": return <ResearchScores rows={rows}/>;
    default: return null;
  }
}

export function ResearchJourney({ go, compound }: { go:(module:string)=>void; compound:string|null }) {
  const steps=[
    ["Compound","Compound Intelligence"],["Structure","Interactive Molecular Viewer"],
    ["Morphology","Cell Morphology Explorer"],["Ranking","AI Target Prioritization"],
    ["Explanation","Explainable AI Center"],["Evidence","Biological Knowledge Graph"],
    ["Report","Research Report Generator"],
  ];
  return <section className="v2-journey-rail" aria-label="Compound research journey">
    <div><span className="eyebrow">RESEARCH JOURNEY</span><strong>{compound??"Select a compound to begin"}</strong></div>
    <nav aria-label="Research stages">{steps.map(([label,module],i)=><button key={module} onClick={()=>go(module)}>
      <span>{i+1}</span>{label}<ChevronRight size={13} aria-hidden="true"/></button>)}</nav>
  </section>;
}

export function DashboardV2({ rows, go, models, snapshot, runs }: {
  rows:Metric[]; go:(module:string)=>void; models:boolean; snapshot?:ResearchSnapshot;
  runs: {id:string; model:string}[];
}) {
  const wells = snapshot?.partitions.reduce((total, row) => total + row.wells, 0);
  const groups = snapshot?.partitions.reduce((total, row) => total + row.groups, 0);
  return <>
    <section className="v2-command">
      <div><span className="eyebrow"><CircleDot size={13}/> CELLSCOPE AI · RESEARCH WORKSPACE</span>
        <h1>Research command center</h1><p>Follow compounds, inspect scientific representations and review validation evidence.</p></div>
      <button className="button primary" onClick={()=>go("Compound Intelligence")}>Explore compounds <ArrowRight size={16}/></button>
    </section>
    <div className="v2-kpis">
      <button onClick={()=>go("Dataset Explorer")}><span>Compound wells</span><strong>{wells?.toLocaleString() ?? "—"}</strong><small>Team-reported retained cohort</small></button>
      <button onClick={()=>go("Dataset Explorer")}><span>Structural groups</span><strong>{groups?.toLocaleString() ?? "—"}</strong><small>Frozen split</small></button>
      <button onClick={()=>go("Cell Morphology Explorer")}><span>Morphology features</span><strong>{snapshot?.morphology_dimensions ?? "—"}</strong><small>OpenPhenom vector</small></button>
      <button onClick={()=>go("AI Target Prioritization")}><span>Research inference</span><strong className="v2-status">{models?"Connected":"Pending"}</strong><small>Catalog research retrieval</small></button>
    </div>
    <div className="v2-dashboard-grid">
      <ResearchScores rows={rows}/>
      <section className="v2-chart v2-progress"><span className="eyebrow">PROJECT STATE</span><h3>Research progress</h3>
        <ul><li><i/> Curated handoff prepared</li><li><i/> Validation reconstruction reported</li>
          <li><i data-pending/> Raw microscopy transfer pending</li><li><i data-pending/> {models ? "Research retrieval ready" : "Research catalog pending"}</li></ul>
        {runs.length ? <p className="fine">Latest catalog entry · {runs[0].model} · {runs[0].id}</p> : <p className="fine">No imported experiment records.</p>}
        <button className="link-button" onClick={()=>go("Experiment History")}>Explore experiment history <ArrowRight size={15}/></button>
      </section>
      <CoverageChart snapshot={snapshot}/>
      <section className="v2-chart v2-tools"><span className="eyebrow">VISUAL ANALYSIS</span><h3>Research instruments</h3>
        <button onClick={()=>go("Cell Morphology Explorer")}><Microscope size={18}/> Morphology and channels <ChevronRight size={15}/></button>
        <button onClick={()=>go("Interactive Molecular Viewer")}><Atom size={18}/> Molecular viewer <ChevronRight size={15}/></button>
        <button onClick={()=>go("Biological Knowledge Graph")}><Network size={18}/> Evidence relationships <ChevronRight size={15}/></button>
        <button onClick={()=>go("Model Comparison")}><SlidersHorizontal size={18}/> Model comparisons <ChevronRight size={15}/></button>
      </section>
    </div>
  </>;
}

export function RankingFlow ({ connected }: {connected:boolean}) {
  const [details,setDetails]=useState(false);
  return <div className="v2-chart v2-ranking"><span className="eyebrow">TARGET SCORING FLOW</span><h3>From query to ranked candidates</h3>
    <div className="v2-pipeline-preview">{[[Atom,"Compound representation"],[Blend,"Reviewed inference adapter"],[Crosshair,"Target scores"],[FileCheck2,"Evidence review"]].map(([Icon,label],i)=>{
      const Stage=Icon as typeof Atom; return <div key={String(label)} data-blocked={i>0&&!connected}><Stage size={24}/><span>{String(label)}</span></div>;
    })}</div>
    <button className="link-button" aria-expanded={details} onClick={()=>setDetails(!details)}>{details?"Hide score interpretation":"How scores and uncertainty are shown"}</button>
    {details&&<p className="fine">A connected adapter must supply score semantics and any calibrated interval. Uncertainty estimates are unavailable in this preview.</p>}
  </div>;
}

type Connection = {source_id:string;target_id:string;source_kind:string;target_kind:string;relation:string;id:string};
export function SchematicNetwork({ items, active, select }: {items:Connection[];active:Connection|undefined;select:(item:Connection)=>void}) {
  const canvas=useRef<HTMLCanvasElement>(null);
  const nodes=[...new Set(items.flatMap(item=>[item.source_id,item.target_id]))];
  const points=nodes.map((_,i)=>{
    if(nodes.length===2)return [i===0?28:72,52];
    const angle=i/nodes.length*Math.PI*2-.9;
    return [50+Math.cos(angle)*34,51+Math.sin(angle)*34];
  });
  useEffect(()=>{
    const ctx=canvas.current?.getContext("2d"); if(!ctx)return;
    ctx.clearRect(0,0,700,330);
    for(const edge of items) {
      const a=points[nodes.indexOf(edge.source_id)], b=points[nodes.indexOf(edge.target_id)];
      ctx.beginPath();ctx.moveTo(a[0]*7,a[1]*3.3);ctx.lineTo(b[0]*7,b[1]*3.3);
      ctx.lineWidth=edge.id===active?.id?2.8:1.15;ctx.strokeStyle=edge.id===active?.id?"#87dfb4":"#567d71";ctx.stroke();
    }
  },[items,active,nodes,points]);
  return <div className="v2-network"><canvas ref={canvas} width={700} height={330} aria-hidden="true"/>
    {nodes.map((node,i)=>{
      const edge=items.find(e=>e.source_id===node||e.target_id===node)!;
      const kind=edge.source_id===node?edge.source_kind:edge.target_kind;
      return <button key={node} style={{left:points[i][0]+"%",top:points[i][1]+"%"}}
        aria-label={`Network node ${node}`} onClick={()=>select(edge)}><span>{kind}</span>{node}</button>;
    })}
  </div>;
}
