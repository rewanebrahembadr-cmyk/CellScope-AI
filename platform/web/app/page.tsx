"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import snapshot from "../../api/research_snapshot.json";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowDown, ArrowUpRight, Atom, Blend, Crosshair, Layers3, Microscope, Network, ScanLine } from "lucide-react";
import { useState } from "react";
import { Label, Wordmark, WorkspaceLink } from "./components/design";
import { MicroscopyPreview } from "./components/scientific-v2";
import type { Molecule } from "./components/scenes";
import fixtures from "./components/demo-molecules.json";

const Cell = dynamic(() => import("./components/scenes").then(m => m.CellScene), {
  ssr: false, loading: () => <div className="cell-fallback" />,
});
const MoleculeScene = dynamic(() => import("./components/scenes").then(m => m.MoleculeScene), { ssr: false });
const anatomy = [
  ["membrane", "Membrane", "Boundary of the illustrative cell. Shape and surface motion are procedural."],
  ["nucleus", "Nucleus", "The central compartment is shown with a distinct nucleolus."],
  ["mitochondria", "Mitochondria", "Fold-like details illustrate mitochondrial inner membranes."],
  ["golgi", "Golgi stacks", "Layered arcs illustrate stacked cisternae."],
] as const;
const phases = [
  ["Perturb", "Cellular perturbation", "Chemical or genetic changes provide the experimental starting point.", Atom],
  ["Capture", "Multichannel microscopy", "Images record different aspects of the cell. Raw-image transfer remains pending.", Microscope],
  ["Encode", "Morphology and chemistry", "OpenPhenom features, fingerprints and molecular graphs describe complementary inputs.", ScanLine],
  ["Combine", "Multimodal learning", "An adaptive gate combines morphology and graph features in the reconstruction experiment.", Blend],
  ["Rank", "Potential target prioritization", "Prioritization requires validated retrieval and a selected production model.", Crosshair],
  ["Review", "Biological evidence", "Researchers evaluate provenance and independent evidence before drawing conclusions.", Network],
] as const;

export default function LandingPage() {
  const [focus,setFocus]=useState(0);
  const [step,setStep]=useState(0);
  const [example,setExample]=useState(0);
  const [atom,setAtom]=useState(0);
  const [rotation,setRotation]=useState(0);
  const current = fixtures.compounds[example];
  const molecule = (fixtures.structures as unknown as Record<string,Molecule>)[current.smiles];
  const reduced=useReducedMotion();
  const Icon=phases[step][3];
  return <>
    <a className="skip" href="#main">Skip to main content</a>
    <header className="v2-public-header"><div className="page-width public-nav">
      <div className="v2-brand"><Wordmark/><span>AI RESEARCH</span></div>
      <nav aria-label="Public navigation"><a href="#workflow">Technology</a><a href="#evidence">Research evidence</a></nav>
      <WorkspaceLink>Enter workspace</WorkspaceLink>
    </div></header>
    <main id="main">
      <section className="v2-hero">
        <div className="page-width v2-hero-grid">
          <div className="v2-hero-copy">
            <Label><span className="label-line"/> CELLULAR INTELLIGENCE</Label>
            <h1>From cellular<br/>phenotypes to <em>molecular insights.</em></h1>
            <p>A research platform for connecting cellular morphology, molecular structure and evidence about potential drug targets.</p>
            <div className="hero-actions"><WorkspaceLink>Open workspace</WorkspaceLink><a href="#workflow" className="text-link">Explore the method <ArrowDown size={16}/></a></div>
          </div>
          <figure className="v2-cell">
            <div className="v2-reticle" aria-hidden="true"/>
            <div className="v2-cell-header"><span><i/> CELL ANATOMY</span><span>ILLUSTRATIVE 3D</span></div>
            <div className="v2-cell-stage"><Cell focus={anatomy[focus][0]}/></div>
            <div className="v2-cell-note" aria-live="polite"><strong>{anatomy[focus][1]}</strong><span>{anatomy[focus][2]}</span></div>
            <figcaption className="v2-cell-controls">{anatomy.map((item,i)=><button key={item[0]} aria-pressed={focus===i} onClick={()=>setFocus(i)}>{item[1]}</button>)}</figcaption>
          </figure>
        </div>
      </section>
      <section id="evidence" className="v2-evidence">
        <div className="page-width v2-evidence-grid">
          <div><Label>VALIDATION EVIDENCE</Label><h2>Research, with context.</h2></div>
          <div><strong>{snapshot.morphology_dimensions}</strong><span>OpenPhenom features</span></div>
          <div><strong>{snapshot.metrics.find(metric => metric.model === "Adaptive gated fusion")?.value.toFixed(4) ?? "—"}</strong><span>Team-reported gated fusion reconstruction cosine</span></div>
          <Link className="text-link" href="/workspace?module=Model%20Comparison">View model comparison <ArrowUpRight size={16}/></Link>
        </div>
      </section>
      <section id="workflow" className="page-width v2-story">
        <div className="v2-story-visual"><Label>RESEARCH PIPELINE</Label><h2>Trace a signal.</h2>
          <div className="v2-story-stage">{step===1 ? <MicroscopyPreview compact/> :
            <div className="v2-step-visual"><Icon size={70} strokeWidth={.85}/><strong>{phases[step][1]}</strong></div>}</div>
          <div className="v2-story-tabs" aria-label="Workflow stages">{phases.map(([name],i)=>
            <button aria-pressed={step===i} key={name} onClick={()=>setStep(i)}>{name}</button>)}</div>
        </div>
        <ol className="v2-story-list">
          {phases.map(([name,title,detail],i)=><motion.li key={name} viewport={{amount:.6}}
            onViewportEnter={()=>setStep(i)} initial={reduced ? false : {y:12}} whileInView={{y:0}}>
            <span className="mono">0{i+1}</span><div><h3>{title}</h3><p>{detail}</p></div>
          </motion.li>)}
        </ol>
      </section>
      <section className="page-width v2-landing-molecule" aria-labelledby="molecular-example">
        <div><Label>MOLECULAR REPRESENTATION</Label><h2 id="molecular-example">From structure<br/>to features.</h2>
          <p>Inspect three named compounds. RDKit computed the conformers; the coordinates are illustrative, with no assay outcomes attached.</p>
          <div className="form-row"><label>Example molecule<select value={example} onChange={e=>{setExample(+e.target.value);setAtom(0);}}>
            {fixtures.compounds.map((entry,i)=><option value={i} key={entry.id}>{entry.label.replace("Preview example: ","")}</option>)}</select></label>
            <label>Rotate conformer<input type="range" min="0" max="6.28" step=".04" value={rotation} onChange={e=>setRotation(+e.target.value)}/></label></div>
          <p className="mono">Formula {molecule.formula} · selected atom {atom+1} ({molecule.atoms[atom].element})</p>
        </div>
        <div className="v2-landing-molecule-stage"><MoleculeScene key={molecule.smiles} molecule={molecule} selected={atom}
          onSelect={setAtom} rotation={rotation} zoom={1}/></div>
      </section>
      <section className="v2-journey"><div className="page-width"><div><Label>RESEARCH WORKSPACE</Label><h2>Follow the evidence.</h2>
        <p>Inspect a compound, review model readiness and export a traceable research report.</p></div>
        <Link href="/workspace?module=Compound%20Intelligence" className="button secondary">Explore compound catalog <ArrowUpRight size={16}/></Link>
      </div></section>
    </main>
    <footer className="page-width public-footer"><Wordmark/><span>CellScope AI · Internal academic research</span><a href="#main">Back to top</a></footer>
  </>;
}
