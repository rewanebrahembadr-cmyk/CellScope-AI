"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { useReducedMotion } from "framer-motion";
import { OrbitControls } from "three-stdlib";
import { Component, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { CatmullRomCurve3, Group, MathUtils, SphereGeometry, Vector3 } from "three";

type Atom = { element: string; position: [number, number, number] };
export type Molecule = { atoms: Atom[]; bonds: [number, number, number][]; formula: string;
  molecular_weight: number; smiles: string; geometry: string };

class SceneBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

function Scene({ children, fallback, camera }: { children: ReactNode; fallback: ReactNode; camera: number }) {
  const container = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  const [activated, setActivated] = useState(false);
  const [supported, setSupported] = useState(false);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (!container.current) return;
    const observer = new IntersectionObserver(([entry]) => {
      setVisible(entry.isIntersecting);
      if (entry.isIntersecting) setActivated(true);
    });
    observer.observe(container.current);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    if (!activated) return;
    const context = document.createElement("canvas").getContext("webgl2");
    setSupported(Boolean(context));
    context?.getExtension("WEBGL_lose_context")?.loseContext();
  }, [activated]);
  return <div ref={container} className="scene-surface">
    <div className="scene-fallback">{fallback}</div>
    {supported && <div className="scene-canvas"><SceneBoundary fallback={null}>
      <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0, camera], fov: 38 }}
        frameloop={visible && !reduced ? "always" : "demand"} gl={{ alpha: true, antialias: true }}>
        {children}
      </Canvas>
    </SceneBoundary></div>}
  </div>;
}

const cellTargets: Record<string, [number, number, number]> = {
  membrane:[1.6, .65, .2], nucleus:[-.30,.04,.36], mitochondria:[.92,-.53,.6], golgi:[.66,.65,.4],
};

function CellAnatomy({ focus }: { focus: string }) {
  const group = useRef<Group>(null);
  const reduced = useReducedMotion();
  const membrane = useMemo(() => {
    const geometry = new SphereGeometry(1.78, 64, 44);
    const positions = geometry.getAttribute("position");
    for (let i = 0; i < positions.count; i++) {
      const x = positions.getX(i), y = positions.getY(i), z = positions.getZ(i);
      const radius = 1 + .056 * Math.sin(3*x + z) * Math.cos(3*y - z) + .037 * Math.sin(4*z - x);
      positions.setXYZ(i, x * radius, y * radius, z * radius);
    }
    geometry.computeVertexNormals();
    return geometry;
  }, []);
  useEffect(() => () => membrane.dispose(), [membrane]);
  const arcs = useMemo(() => Array.from({length:7}, (_, i) => new CatmullRomCurve3(
    Array.from({length:24}, (_, k) => {
      const angle = .18 + k * .084;
      const r = .38 + i * .041;
      return new Vector3(Math.cos(angle) * r, Math.sin(angle) * r * .6, i * .052 - .1);
    })
  )), []);
  const cilia = useMemo(() => Array.from({length:80}, (_, i) => {
    const a=i*2.39996, y=Math.sin(i*1.67)*1.35, r=Math.sqrt(Math.max(.2,2.7-y*y));
    return [Math.cos(a)*r*.9, y*.9, Math.sin(a)*r*.9] as [number, number, number];
  }), []);
  useFrame(({clock,pointer,camera}) => {
    if (!group.current || reduced) return;
    const t=clock.elapsedTime;
    group.current.rotation.set(.10+Math.sin(t*.24)*.08, -.48 + Math.sin(t*.17)*.23, -.17);
    group.current.scale.set(1 + Math.sin(t*.92)*.018, .90 + Math.sin(t*.92+1)*.014, 1);
    camera.position.x=MathUtils.lerp(camera.position.x,pointer.x*.28,.045);
    camera.position.y=MathUtils.lerp(camera.position.y,pointer.y*.18,.045);
    camera.lookAt(0,0,0);
  });
  return <>
    <ambientLight intensity={.8} color="#c9f3bf" />
    <pointLight position={[3,2,4]} color="#b7f4d3" intensity={27} />
    <pointLight position={[-2,-1,2]} color="#ffc393" intensity={27} />
    <pointLight position={[.8,2,-3]} color="#49c699" intensity={37} />
    <group ref={group} rotation={[.12,-.48,-.18]} scale={[1,.89,1]}>
      <mesh geometry={membrane}><meshPhysicalMaterial color="#89d7a4" transparent opacity={.19}
        roughness={.34} metalness={.08} clearcoat={1} depthWrite={false} /></mesh>
      <mesh geometry={membrane} scale={.986}><meshPhysicalMaterial color="#517f63" transparent opacity={.10}
        roughness={.6} depthWrite={false} /></mesh>
      <mesh position={[-.31,.02,.19]} scale={[1,.83,.9]}>
        <icosahedronGeometry args={[.78,5]} /><meshPhysicalMaterial color="#326c59" roughness={.42}
          metalness={.17} emissive={focus === "nucleus" ? "#2a6853" : "#09231a"} transparent opacity={.92} />
      </mesh>
      <mesh position={[-.39,.15,.79]} scale={[1,.82,.85]}>
        <sphereGeometry args={[.25,27,18]} /><meshStandardMaterial color="#aa7a52" roughness={.47} emissive="#3f2016" />
      </mesh>
      <group position={[.52,.47,.56]} rotation={[.32,-.44,.18]}>
        {arcs.map((curve,i) => <mesh key={i}><tubeGeometry args={[curve,24,.026,6,false]} />
          <meshStandardMaterial color="#a3ba6b" roughness={.45} emissive={focus === "golgi" ? "#3b5422" : "#17260d"} /></mesh>)}
      </group>
      {[[.88,-.55,.56],[-.98,-.65,-.13],[.42,.92,-.71],[-.6,.8,.61],[.94,.08,-.66]].map((pos,i) =>
        <group key={i} position={pos as [number,number,number]} rotation={[.3,i*.49,i*.82]}>
          <mesh scale={[.35,.13,.15]}><sphereGeometry args={[1,24,16]} />
            <meshStandardMaterial color="#ae7650" roughness={.46} emissive={focus === "mitochondria" ? "#65391e" : "#221309"} /></mesh>
          {Array.from({length:5},(_,i2)=><mesh key={i2} position={[(i2-2)*.085,.005,.122]} rotation={[.14,i2*.2,0]} scale={[.32,1,1]}>
            <torusGeometry args={[.065,.007,6,14,Math.PI*1.5]} /><meshStandardMaterial color="#efc484" />
          </mesh>)}
        </group>)}
      {cilia.map((pos,i)=><mesh key={i} position={pos}>
        <sphereGeometry args={[.011 + (i%4)*.006,6,5]} /><meshStandardMaterial color={i%4===0?"#b7ac63":"#7cb48b"} />
      </mesh>)}
      {focus in cellTargets && <mesh position={cellTargets[focus]}><sphereGeometry args={[.05,12,10]} />
        <meshBasicMaterial color="#f4d3a0" /></mesh>}
    </group>
  </>;
}

export function CellScene({ focus = "membrane" }: { focus?: string }) {
  return <Scene camera={5.45} fallback={<div className="cell-fallback" aria-hidden="true" />}><CellAnatomy focus={focus} /></Scene>;
}

function Orbit() {
  const ref = useRef<OrbitControls | null>(null);
  useFrame(({ camera, gl, invalidate }) => {
    if (!ref.current) {
      ref.current = new OrbitControls(camera, gl.domElement);
      ref.current.addEventListener("change", () => invalidate());
    }
  });
  useEffect(() => () => ref.current?.dispose(), []);
  return null;
}

const palette: Record<string, string> = { C:"#758d75", O:"#bd654b", N:"#ddd58a", S:"#d2a357", Cl:"#83ae68" };

export function MoleculeScene({ molecule, selected, onSelect, rotation, zoom }: {
  molecule: Molecule; selected: number; onSelect: (atom: number) => void; rotation: number; zoom: number;
}) {
  const center = new Vector3();
  molecule.atoms.forEach(a => center.add(new Vector3(...a.position)));
  center.divideScalar(molecule.atoms.length);
  const atoms = molecule.atoms.map(a => new Vector3(...a.position).sub(center));
  const distance = Math.max(4, Math.max(...atoms.map(a => a.length())) * 3);
  return <Scene camera={distance} fallback={<div className="molecule-fallback">A WebGL canvas is optional. Inspect the atom list below.</div>}>
    <ambientLight intensity={2} /><directionalLight intensity={3} position={[3,4,6]} />
    <Orbit />
    <group rotation={[0, rotation, 0]} scale={zoom}>
      {molecule.bonds.map(([a,b], index) => {
        const delta = atoms[b].clone().sub(atoms[a]); const middle = atoms[a].clone().addScaledVector(delta,.5);
        return <group key={index} position={middle}><Bond direction={delta} /></group>;
      })}
      {atoms.map((position, index) => <mesh key={index} position={position} onClick={() => onSelect(index)}>
        <sphereGeometry args={[index === selected ? .27 : .21,22,16]} />
        <meshStandardMaterial color={palette[molecule.atoms[index].element] ?? "#d5caae"}
          emissive={selected === index ? "#8e5228" : "#000000"} />
      </mesh>)}
    </group>
  </Scene>;
}

function Bond({ direction }: { direction: Vector3 }) {
  const mesh = useRef<Group>(null);
  useEffect(() => { mesh.current?.quaternion.setFromUnitVectors(new Vector3(0,1,0), direction.clone().normalize()); }, [direction]);
  return <group ref={mesh}><mesh><cylinderGeometry args={[.065,.065,direction.length(),10]} />
    <meshStandardMaterial color="#b7aa87" /></mesh></group>;
}
