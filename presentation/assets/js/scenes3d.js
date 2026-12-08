/* CellScope AI — 3D scenes (illustrative). Uses global THREE (bundled locally). */
(function () {
  "use strict";
  const canvas = document.getElementById("gl");
  const labelLayer = document.getElementById("labels3d");
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch (e) {
    document.body.classList.add("no-webgl");
    window.Scenes3D = { set() {} };
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const camera = new THREE.PerspectiveCamera(38, innerWidth / innerHeight, 0.05, 120);
  const camGoal = { pos: new THREE.Vector3(0, 0, 8), look: new THREE.Vector3() };
  const camLook = new THREE.Vector3();
  const clock = { last: performance.now(), elapsedTime: 0, getDelta() { const n = performance.now(); const d = (n - this.last) / 1000; this.last = n; this.elapsedTime += Math.min(d, .05); return d; } };
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = (k, dt) => 1 - Math.exp(-k * dt);

  /* ---------------- shaders ---------------- */
  const NOISE = `
  vec3 mod289(vec3 x){return x-floor(x*(1.0/289.0))*289.0;}
  vec4 mod289(vec4 x){return x-floor(x*(1.0/289.0))*289.0;}
  vec4 permute(vec4 x){return mod289(((x*34.0)+1.0)*x);}
  vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-0.85373472095314*r;}
  float snoise(vec3 v){
    const vec2 C=vec2(1.0/6.0,1.0/3.0); const vec4 D=vec4(0.0,0.5,1.0,2.0);
    vec3 i=floor(v+dot(v,C.yyy)); vec3 x0=v-i+dot(i,C.xxx);
    vec3 g=step(x0.yzx,x0.xyz); vec3 l=1.0-g; vec3 i1=min(g.xyz,l.zxy); vec3 i2=max(g.xyz,l.zxy);
    vec3 x1=x0-i1+C.xxx; vec3 x2=x0-i2+C.yyy; vec3 x3=x0-D.yyy;
    i=mod289(i);
    vec4 p=permute(permute(permute(i.z+vec4(0.0,i1.z,i2.z,1.0))+i.y+vec4(0.0,i1.y,i2.y,1.0))+i.x+vec4(0.0,i1.x,i2.x,1.0));
    float n_=0.142857142857; vec3 ns=n_*D.wyz-D.xzx;
    vec4 j=p-49.0*floor(p*ns.z*ns.z);
    vec4 x_=floor(j*ns.z); vec4 y_=floor(j-7.0*x_);
    vec4 x=x_*ns.x+ns.yyyy; vec4 y=y_*ns.x+ns.yyyy; vec4 h=1.0-abs(x)-abs(y);
    vec4 b0=vec4(x.xy,y.xy); vec4 b1=vec4(x.zw,y.zw);
    vec4 s0=floor(b0)*2.0+1.0; vec4 s1=floor(b1)*2.0+1.0; vec4 sh=-step(h,vec4(0.0));
    vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy; vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
    vec3 p0=vec3(a0.xy,h.x); vec3 p1=vec3(a0.zw,h.y); vec3 p2=vec3(a1.xy,h.z); vec3 p3=vec3(a1.zw,h.w);
    vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
    p0*=norm.x;p1*=norm.y;p2*=norm.z;p3*=norm.w;
    vec4 m=max(0.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.0); m=m*m;
    return 42.0*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
  }`;

  const glassVS = `
  uniform float uTime, uAmp, uFreq, uSeed, uStretch;
  varying vec3 vN; varying vec3 vV; varying float vDepth; varying float vNz;
  ${NOISE}
  void main(){
    vec3 p = position;
    float n = snoise(normalize(p)*uFreq + vec3(uSeed, uSeed*0.7, uTime*0.18));
    float n2 = snoise(normalize(p)*uFreq*2.3 + vec3(uTime*0.11, uSeed, 0.0));
    vec3 d = p * (1.0 + uAmp*n + uAmp*0.35*n2);
    d.x *= uStretch;
    vNz = n;
    vec4 mv = modelViewMatrix * vec4(d,1.0);
    vN = normalize(normalMatrix * normalize(vec3(d.x/uStretch/uStretch, d.y, d.z)));
    vV = -mv.xyz; vDepth = -mv.z;
    gl_Position = projectionMatrix * mv;
  }`;
  const glassFS = `
  uniform vec3 uColor, uRim; uniform float uAlpha, uRimAlpha, uFade, uFar, uPow, uClear; uniform vec2 uRes, uClearR;
  varying vec3 vN; varying vec3 vV; varying float vDepth; varying float vNz;
  void main(){
    vec3 n = normalize(vN); vec3 v = normalize(vV);
    float f = pow(1.0 - abs(dot(n, v)), uPow);
    vec3 L = normalize(vec3(-0.4, 0.75, 0.55));
    float spec = pow(max(dot(reflect(-L, n), v), 0.0), 34.0);
    vec3 col = mix(uColor, uRim, f) + vec3(spec*0.5) + vNz*0.035;
    float a = uAlpha + f*uRimAlpha + spec*0.35;
    float df = smoothstep(0.25, 1.4, vDepth) * (1.0 - smoothstep(uFar*0.55, uFar, vDepth));
    vec2 q = gl_FragCoord.xy / uRes - 0.5; q.x *= uRes.x / uRes.y;
    float cm = mix(1.0, smoothstep(uClearR.x, uClearR.y, length(q * vec2(0.6, 1.0))), uClear);
    gl_FragColor = vec4(col, clamp(a,0.0,1.0) * uFade * df * cm);
  }`;

  const SHARED = { clear: { value: 0 }, res: { value: new THREE.Vector2(1, 1) }, clearR: { value: new THREE.Vector2(.16, .5) } };
  function glass(opts) {
    return new THREE.ShaderMaterial({
      vertexShader: glassVS, fragmentShader: glassFS, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      uniforms: {
        uTime: { value: 0 }, uAmp: { value: opts.amp ?? 0.08 }, uFreq: { value: opts.freq ?? 1.4 }, uSeed: { value: opts.seed ?? Math.random() * 10 },
        uStretch: { value: opts.stretch ?? 1 }, uColor: { value: new THREE.Color(opts.color) }, uRim: { value: new THREE.Color(opts.rim) },
        uAlpha: { value: opts.alpha ?? 0.05 }, uRimAlpha: { value: opts.rimAlpha ?? 0.6 }, uFade: { value: opts.fade ?? 1 }, uClear: SHARED.clear, uRes: SHARED.res, uClearR: SHARED.clearR, uFar: { value: opts.far ?? 40 }, uPow: { value: opts.pow ?? 2.2 }
      }
    });
  }

  const GEO = {
    sphereHi: new THREE.IcosahedronGeometry(1, 6),
    sphere: new THREE.IcosahedronGeometry(1, 5),
    sphereLo: new THREE.IcosahedronGeometry(1, 3),
    capsule: new THREE.CapsuleGeometry(0.075, 0.26, 6, 14),
    atom: new THREE.SphereGeometry(1, 32, 20),
    bond: new THREE.CylinderGeometry(1, 1, 1, 14, 1)
  };

  const PAL = {
    rose: ["#F7E3EC", "#C9457A"], lilac: ["#E6E8FB", "#5A63D6"], teal: ["#DDF2EC", "#1D8F7E"], amber: ["#F8EBD2", "#C48A2A"]
  };

  /* ---------------- cell builder ---------------- */
  function rand(seed) { let s = seed * 9301 + 49297; return () => ((s = (s * 9301 + 49297) % 233280) / 233280); }

  function chromatin(r, count, seed, color, opacity) {
    const g = new THREE.Group(); const R = rand(seed);
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false });
    for (let c = 0; c < count; c++) {
      const pts = []; let p = new THREE.Vector3((R() - .5) * r, (R() - .5) * r, (R() - .5) * r);
      for (let i = 0; i < 26; i++) {
        p = p.clone().add(new THREE.Vector3((R() - .5) * r * .55, (R() - .5) * r * .55, (R() - .5) * r * .55));
        if (p.length() > r * .82) p.multiplyScalar(r * .7 / p.length());
        pts.push(p);
      }
      const curve = new THREE.CatmullRomCurve3(pts);
      g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 140, r * 0.028, 6, false), mat));
    }
    return g;
  }

  function makeCell(o) {
    const group = new THREE.Group(); const R = rand(o.seed || 1);
    const pal = PAL[o.tint || "rose"];
    const mem = new THREE.Mesh(o.hi ? GEO.sphereHi : GEO.sphere, glass({ color: pal[0], rim: pal[1], alpha: o.memAlpha ?? 0.035, rimAlpha: o.memRim ?? 0.55, amp: o.amp ?? 0.1, freq: 1.3, seed: R() * 20, stretch: o.stretch ?? 1, far: o.far ?? 40 }));
    mem.renderOrder = 5;
    const nucleus = new THREE.Group();
    const nucMesh = new THREE.Mesh(GEO.sphere, glass({ color: "#DCDFFB", rim: "#4450C8", alpha: o.nucAlpha ?? 0.12, rimAlpha: 0.7, amp: 0.05, freq: 1.8, seed: R() * 20, far: o.far ?? 40, pow: 1.8 }));
    nucMesh.renderOrder = 3;
    nucleus.add(nucMesh);
    const nr = o.nucR ?? 0.42;
    nucleus.scale.setScalar(nr);
    nucleus.position.set((R() - .5) * .12, (R() - .5) * .12, 0);
    let chrom = null;
    if (o.detail) {
      chrom = chromatin(0.95, 9, (o.seed || 1) * 3, "#3B45B8", 0.55);
      chrom.renderOrder = 2;
      nucleus.add(chrom);
      const nucleolus = new THREE.Mesh(GEO.sphereLo, new THREE.MeshBasicMaterial({ color: "#2E3796", transparent: true, opacity: .55, depthWrite: false }));
      nucleolus.scale.setScalar(.2); nucleolus.position.set(.25, .2, .1); nucleus.add(nucleolus);
    }
    group.add(nucleus); group.add(mem);
    const mitos = new THREE.Group();
    const nm = o.mito ?? 0;
    for (let i = 0; i < nm; i++) {
      const m = new THREE.Mesh(GEO.capsule, glass({ color: "#D9F1EA", rim: "#13806F", alpha: .28, rimAlpha: .75, amp: .02, freq: 2, seed: R() * 20, far: o.far ?? 40, pow: 1.5 }));
      const dir = new THREE.Vector3(R() - .5, R() - .5, R() - .5).normalize();
      const rr = 0.56 + R() * 0.3;
      m.position.copy(dir.multiplyScalar(rr));
      m.rotation.set(R() * 6, R() * 6, R() * 6);
      m.scale.setScalar(o.mitoScale ?? 1);
      m.renderOrder = 4;
      mitos.add(m);
    }
    group.add(mitos);
    const ves = new THREE.Group();
    for (let i = 0; i < (o.vesicles ?? 0); i++) {
      const v = new THREE.Mesh(GEO.sphereLo, glass({ color: "#FBEBD0", rim: "#C48A2A", alpha: .25, rimAlpha: .6, amp: 0, seed: 1, far: o.far ?? 40, pow: 1.4 }));
      const dir = new THREE.Vector3(R() - .5, R() - .5, R() - .5).normalize();
      v.position.copy(dir.multiplyScalar(0.5 + R() * 0.38)); v.scale.setScalar(0.025 + R() * 0.03); v.renderOrder = 4;
      ves.add(v);
    }
    group.add(ves);
    group.userData = { mem, nucleus, nucMesh, chrom, mitos, ves };
    return group;
  }

  function eachMat(obj, fn) { obj.traverse(c => { if (c.material && c.material.uniforms) fn(c.material); }); }

  /* ---------------- molecule (caffeine-like skeleton, illustrative) ---------------- */
  const MOL = (function () {
    const s = 0.866;
    const atoms = [
      ["C", 0, 1, .05], ["C", s, .5, 0], ["C", s, -.5, 0], ["N", 0, -1, -.05], ["C", -s, -.5, 0], ["N", -s, .5, .04],
      ["N", 1.82, .81, .03], ["C", 2.41, 0, 0], ["N", 1.82, -.81, -.03],
      ["O", 0, 2.0, .12], ["O", -1.73, -1, -.1], ["C", -1.73, 1.0, .25], ["C", 0, -2.0, -.22], ["C", 2.25, 1.78, .3]
    ];
    const bonds = [[0, 1, 1], [1, 2, 2], [2, 3, 1], [3, 4, 1], [4, 5, 1], [5, 0, 1], [1, 6, 1], [6, 7, 1], [7, 8, 2], [8, 2, 1], [0, 9, 2], [4, 10, 2], [5, 11, 1], [3, 12, 1], [6, 13, 1]];
    return { atoms, bonds };
  })();
  const ELEM = { C: { c: "#454B58", r: .27 }, N: { c: "#4B57D1", r: .27 }, O: { c: "#C9457A", r: .28 } };

  function makeMolecule(scale) {
    const g = new THREE.Group(); const atomMeshes = [];
    const center = new THREE.Vector3(0.7, 0, 0);
    MOL.atoms.forEach(([el, x, y, z]) => {
      const m = new THREE.Mesh(GEO.atom, new THREE.MeshStandardMaterial({ color: ELEM[el].c, roughness: .35, metalness: .05, emissive: new THREE.Color(ELEM[el].c), emissiveIntensity: 0 }));
      m.position.set(x, y, z).sub(center); m.scale.setScalar(ELEM[el].r); g.add(m); atomMeshes.push(m);
    });
    const bondMat = new THREE.MeshStandardMaterial({ color: "#C9C0AE", roughness: .5 });
    const up = new THREE.Vector3(0, 1, 0);
    MOL.bonds.forEach(([a, b, order]) => {
      const pa = atomMeshes[a].position, pb = atomMeshes[b].position;
      const dir = pb.clone().sub(pa); const len = dir.length();
      const offs = order === 2 ? [-.07, .07] : [0];
      const perp = new THREE.Vector3(-dir.y, dir.x, 0).normalize();
      offs.forEach(o => {
        const m = new THREE.Mesh(GEO.bond, bondMat);
        m.scale.set(.055, len, .055);
        m.position.copy(pa).add(pb).multiplyScalar(.5).add(perp.clone().multiplyScalar(o));
        m.quaternion.setFromUnitVectors(up, dir.clone().normalize());
        g.add(m);
      });
    });
    g.scale.setScalar(scale);
    g.userData = { atomMeshes };
    return g;
  }

  /* protein-like target blob */
  function blobGeometry(seed) {
    const geo = new THREE.IcosahedronGeometry(1, 5); const p = geo.attributes.position; const v = new THREE.Vector3();
    const a = seed * 1.7, b = seed * 2.3, c = seed * 3.1;
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      const n = Math.sin(v.x * 3.1 + a) * Math.sin(v.y * 2.7 + b) * Math.sin(v.z * 3.4 + c) * .22
        + Math.sin(v.x * 7.3 + b) * Math.sin(v.y * 6.1 + c) * Math.sin(v.z * 6.9 + a) * .07;
      v.multiplyScalar(1 + n); p.setXYZ(i, v.x, v.y, v.z);
    }
    geo.computeVertexNormals(); return geo;
  }

  function textSprite(txt, color, size) {
    const c = document.createElement("canvas"); c.width = 256; c.height = 128; const x = c.getContext("2d");
    x.font = "400 96px 'Instrument Serif', Georgia, serif"; x.fillStyle = color; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(txt, 128, 70);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
    s.scale.set(size * 2, size, 1); return s;
  }

  /* ---------------- lights ---------------- */
  function addLights(scene) {
    scene.add(new THREE.HemisphereLight(0xffffff, 0xe9e2d4, 1.6));
    const d = new THREE.DirectionalLight(0xffffff, 2.2); d.position.set(-3, 5, 6); scene.add(d);
    const r = new THREE.DirectionalLight(0xdfe3ff, .9); r.position.set(4, -2, -3); scene.add(r);
  }

  /* ================= SCENE: cells field ================= */
  const S = {};
  S.cells = (function () {
    const scene = new THREE.Scene(); const cells = [];
    const tints = ["rose", "lilac", "teal", "rose", "lilac", "amber"];
    for (let i = 0; i < 34; i++) {
      const c = makeCell({ seed: i + 3, tint: tints[i % tints.length], mito: i % 3 === 0 ? 7 : 3, vesicles: 4, amp: .085, far: 34, nucR: .36 + (i % 5) * .03, stretch: 1 + (i % 4) * .12, mitoScale: 1.2 });
      const R = rand(i * 7 + 1);
      c.position.set((R() - .5) * 20, (R() - .5) * 11, -R() * 32 + 4);
      c.scale.setScalar(.7 + R() * .9);
      c.userData.spin = new THREE.Vector3((R() - .5) * .12, (R() - .5) * .16, (R() - .5) * .1);
      scene.add(c); cells.push(c);
    }
    function clearCenter(c) { if (Math.abs(c.position.x) < 3 && Math.abs(c.position.y) < 2 && c.position.z > -4) c.position.x += c.position.x < 0 ? -3.4 : 3.4; }
    cells.forEach(clearCenter);
    return {
      scene,
      enter() { camGoal.pos.set(0, 0, 9); camGoal.look.set(0, 0, 0); SHARED.clear.value = 1; },
      leave() { SHARED.clear.value = 0; },
      update(t, dt) {
        cells.forEach(c => {
          c.position.z += dt * .75;
          if (c.position.z > 8.5) { c.position.z -= 36; c.position.x = (Math.random() - .5) * 20; c.position.y = (Math.random() - .5) * 11; clearCenter(c); }
          c.rotation.x += c.userData.spin.x * dt; c.rotation.y += c.userData.spin.y * dt; c.rotation.z += c.userData.spin.z * dt;
          eachMat(c, m => m.uniforms.uTime.value = t);
        });
        camGoal.pos.x = Math.sin(t * .07) * .6 + mouse.x * .5; camGoal.pos.y = Math.cos(t * .05) * .3 + mouse.y * .3;
      }
    };
  })();

  /* ================= SCENE: problem (compound vs many targets) ================= */
  S.problem = (function () {
    const scene = new THREE.Scene(); addLights(scene);
    const mol = makeMolecule(.42); scene.add(mol);
    const targets = []; const N = 12;
    const hues = ["#5A63D6", "#1D8F7E", "#C9457A"];
    const linesGeo = new THREE.BufferGeometry(); const lp = new Float32Array(N * 6); linesGeo.setAttribute("position", new THREE.BufferAttribute(lp, 3));
    const lines = new THREE.LineSegments(linesGeo, new THREE.LineBasicMaterial({ color: "#8A8FA0", transparent: true, opacity: 0 }));
    scene.add(lines);
    for (let i = 0; i < N; i++) {
      const mat = new THREE.MeshStandardMaterial({ color: "#D8D3CA", roughness: .6, metalness: 0, transparent: true, opacity: 0 });
      const m = new THREE.Mesh(blobGeometry(i + 1), mat);
      const base = .3 + (i * 37 % 10) / 60;
      m.userData = { base, ang: i / N * Math.PI * 2, tilt: (i % 3 - 1) * .5, rank: [6, 1, 9, 3, 11, 4, 8, 0, 10, 2, 7, 5][i] };
      const q = textSprite("?", "#9A9FAB", .5); q.material.opacity = 0; m.userData.q = q; scene.add(q);
      const r = textSprite(String(m.userData.rank + 1), m.userData.rank < 3 ? "#15171C" : "#9A9FAB", .42); r.material.opacity = 0; m.userData.r = r; scene.add(r);
      scene.add(m); targets.push(m);
    }
    let state = 0;
    const tmp = new THREE.Vector3();
    return {
      scene,
      enter() { camGoal.pos.set(-1.3, .1, 10); camGoal.look.set(-1.3, .1, 0); },
      setStep(s) { state = s; },
      update(t, dt) {
        const k = ease(2.2, dt);
        mol.rotation.y = t * .35; mol.rotation.x = Math.sin(t * .4) * .25;
        // state 1 keeps the ring right of the headline and above the bottom labels
        const mx = state === 2 ? -3.3 : state === 1 ? .8 : 0; mol.position.x = lerp(mol.position.x, mx, k);
        const my = state === 1 ? .05 : 0; mol.position.y = lerp(mol.position.y, my, k);
        const ms = state === 0 ? .62 : .42; mol.scale.setScalar(lerp(mol.scale.x, ms, k));
        targets.forEach((m, i) => {
          const u = m.userData; let goal, sc, op;
          if (state === 0) { goal = tmp.set(Math.cos(u.ang) * 1.2, Math.sin(u.ang) * 1.2, -2); sc = .01; op = 0; }
          else if (state === 1) { const a = u.ang + t * .08; goal = tmp.set(.8 + Math.cos(a) * 2.8, .05 + Math.sin(a) * 1.85 + u.tilt * .2, Math.sin(a * 2) * .4); sc = u.base * 1.25; op = 1; }
          else { goal = tmp.set(1.6, 2.5 - u.rank * .46, 0); sc = (u.rank < 3 ? .23 : .18); op = 1; }
          m.position.lerp(goal, k); const s = lerp(m.scale.x, sc, k); m.scale.setScalar(s);
          m.material.opacity = lerp(m.material.opacity, op, k);
          m.rotation.y += dt * .3; m.rotation.x += dt * .17;
          const col = state === 2 && u.rank < 3 ? hues[u.rank] : "#D8D3CA";
          m.material.color.lerp(new THREE.Color(col), k);
          u.q.position.copy(m.position).add(new THREE.Vector3(0, s * 1.6 + .25, 0)); u.q.material.opacity = lerp(u.q.material.opacity, state === 1 ? .9 : 0, k);
          u.r.position.copy(m.position).add(new THREE.Vector3(-.75, 0, 0)); u.r.material.opacity = lerp(u.r.material.opacity, state === 2 ? 1 : 0, k);
          lp.set([mol.position.x, mol.position.y, mol.position.z, m.position.x, m.position.y, m.position.z], i * 6);
        });
        linesGeo.attributes.position.needsUpdate = true;
        lines.material.opacity = lerp(lines.material.opacity, state === 1 ? .28 : 0, k);
      }
    };
  })();

  /* ================= SCENE: inside the cell ================= */
  S.cell = (function () {
    const scene = new THREE.Scene(); addLights(scene);
    const cell = makeCell({ seed: 11, tint: "rose", hi: true, detail: true, mito: 16, vesicles: 40, amp: .07, nucR: .42, memAlpha: .03, memRim: .62, far: 60, mitoScale: .95 });
    cell.scale.setScalar(2.1);
    scene.add(cell);
    const { mem, nucleus, mitos, chrom, ves } = cell.userData;
    const chromOut = chrom.clone(); chromOut.traverse(c => { if (c.material) { c.material = c.material.clone(); c.material.opacity = 0; } });
    const chromHolder = new THREE.Group(); chromHolder.add(chromOut); chromHolder.scale.setScalar(.42 * 2.1 * 1.25); scene.add(chromHolder);
    const mitoOut = new THREE.Group(); scene.add(mitoOut);
    for (let i = 0; i < 5; i++) {
      const m = new THREE.Mesh(GEO.capsule, glass({ color: "#D9F1EA", rim: "#13806F", alpha: .3, rimAlpha: .8, amp: .02, seed: i, far: 60, pow: 1.5, fade: 0 }));
      m.scale.setScalar(3.2); m.position.set((i % 3 - 1) * .75, (Math.floor(i / 3) - .5) * .9, 0); m.rotation.set(.3 * i, .6, 1.2 + i * .5); mitoOut.add(m);
    }
    const memOut = new THREE.Mesh(GEO.sphereHi, glass({ color: "#F7E3EC", rim: "#C9457A", alpha: .03, rimAlpha: .7, amp: .06, seed: 4, far: 60, fade: 0 }));
    memOut.scale.setScalar(1.15); scene.add(memOut);
    // perturbing compounds
    const drugs = [];
    for (let i = 0; i < 7; i++) { const d = makeMolecule(.09); d.userData.ph = i / 7; scene.add(d); d.visible = false; drugs.push(d); }
    const anchors = {
      membrane: new THREE.Vector3(), nucleus: new THREE.Vector3(), dna: new THREE.Vector3(), mito: new THREE.Vector3()
    };
    let state = 0; const labels = {};
    [["membrane", "Membrane", "the boundary"], ["nucleus", "Nucleus", "the control centre"], ["dna", "Genetic material", "genes · DNA"], ["mito", "Mitochondria", "energy"]].forEach(([k, t, s]) => {
      const d = document.createElement("div"); d.className = "l3"; d.innerHTML = `<b>${t}</b><span>${s}</span><i></i>`; labelLayer.appendChild(d); labels[k] = d;
    });
    const fadeObj = (o, v, k) => eachMat(o, m => m.uniforms.uFade.value = lerp(m.uniforms.uFade.value, v, k));
    return {
      scene,
      enter() { this.setStep(state); },
      leave() { Object.values(labels).forEach(l => l.classList.remove("on")); },
      setStep(s) {
        state = s;
        const cams = [[-2.2, 0, 9.5], [1.1, .5, 2.6], [0, -.35, 12.5], [-2.4, 0, 10]];
        const looks = [[-2.2, 0, 0], [0, 0, 0], [0, .3, 0], [-2.4, 0, 0]];
        camGoal.pos.set(...cams[s]); camGoal.look.set(...looks[s]);
        Object.values(labels).forEach(l => l.classList.toggle("on", s === 2));
      },
      update(t, dt) {
        const k = ease(1.8, dt);
        eachMat(scene, m => m.uniforms.uTime.value = t);
        cell.rotation.y += dt * (state === 1 ? .04 : .08);
        const ex = state === 2;
        // whole cell visible except in exploded
        fadeObj(mem, ex ? 0 : 1, k); fadeObj(mitos, ex ? 0 : 1, k); fadeObj(ves, ex ? 0 : 1, k);
        chrom.traverse(c => { if (c.material && !c.material.uniforms) c.material.opacity = lerp(c.material.opacity, ex ? 0 : .55, k); });
        // exploded parts
        const exk = ex ? 1 : 0;
        fadeObj(memOut, exk, k); memOut.position.lerp(new THREE.Vector3(-4.4, .1, 0), k); memOut.rotation.y = t * .1;
        chromHolder.position.lerp(new THREE.Vector3(1.55, .1, 0), k); chromHolder.rotation.y = t * .15;
        chromOut.traverse(c => { if (c.material) c.material.opacity = lerp(c.material.opacity, ex ? .8 : 0, k); });
        mitoOut.position.lerp(new THREE.Vector3(4.6, .1, 0), k); mitoOut.rotation.y = t * .2; fadeObj(mitoOut, exk, k);
        // nucleus clone for exploded: move cell nucleus out
        const nucGoal = ex ? new THREE.Vector3(-1.35, .1, 0) : new THREE.Vector3(0, 0, 0);
        cell.position.lerp(state === 2 ? nucGoal : new THREE.Vector3(0, 0, 0), k);
        nucleus.children[0].material.uniforms.uFade.value = lerp(nucleus.children[0].material.uniforms.uFade.value, 1, k);
        // perturbation
        const pert = state === 3 ? 1 : 0;
        mem.material.uniforms.uAmp.value = lerp(mem.material.uniforms.uAmp.value, .07 + pert * .16, k * .6);
        mem.material.uniforms.uStretch.value = lerp(mem.material.uniforms.uStretch.value, 1 + pert * .22, k * .5);
        mem.material.uniforms.uRim.value.lerp(new THREE.Color(pert ? "#7A3FC9" : "#C9457A"), k * .5);
        drugs.forEach((d, i) => {
          d.visible = state === 3;
          const ph = (t * .22 + d.userData.ph) % 1;
          d.position.set(-6.2 + ph * 5.4, .9 + Math.sin(i * 2.1 + t * .6) * 1.0, Math.cos(i * 1.3) * 1.2);
          d.rotation.set(t * .8 + i, t * .6, 0);
          d.scale.setScalar(.09 * (ph < .85 ? 1 : (1 - ph) / .15));
        });
        // labels
        if (state === 2) {
          anchors.membrane.copy(memOut.position).add(new THREE.Vector3(0, 1.6, 0));
          anchors.nucleus.copy(cell.position).add(new THREE.Vector3(0, 1.35, 0));
          anchors.dna.copy(chromHolder.position).add(new THREE.Vector3(0, 1.35, 0));
          anchors.mito.copy(mitoOut.position).add(new THREE.Vector3(0, 1.35, 0));
          for (const key in labels) placeLabel(labels[key], anchors[key]);
        }
      }
    };
  })();

  /* ================= SCENE: GNN message passing ================= */
  S.gnn = (function () {
    const scene = new THREE.Scene(); addLights(scene);
    const mol = makeMolecule(1.05); scene.add(mol);
    const atoms = mol.userData.atomMeshes;
    const pulseMat = new THREE.MeshBasicMaterial({ color: "#7C86FF", transparent: true, opacity: .95 });
    const pulses = [];
    MOL.bonds.forEach(([a, b]) => { [[a, b], [b, a]].forEach(([x, y]) => { const p = new THREE.Mesh(GEO.atom, pulseMat); p.scale.setScalar(.09); p.userData = { x, y }; p.visible = false; mol.add(p); pulses.push(p); }); });
    const halo = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: "#5A63D6", transparent: true, opacity: 0, side: THREE.DoubleSide }));
    let state = 0;
    return {
      scene,
      enter() { camGoal.pos.set(-2.2, .3, 9.5); camGoal.look.set(-2.2, 0, 0); },
      setStep(s) { state = s; },
      update(t, dt) {
        const k = ease(2, dt);
        mol.position.x = lerp(mol.position.x, 1.0, k);
        mol.rotation.y = Math.sin(t * .25) * .5; mol.rotation.x = Math.sin(t * .2) * .2;
        const period = 1.6; const ph = (t % period) / period;
        pulses.forEach(p => {
          p.visible = state >= 1;
          const A = atoms[p.userData.x].position, B = atoms[p.userData.y].position;
          p.position.copy(A).lerp(B, ph);
          p.scale.setScalar(.12 * Math.sin(ph * Math.PI));
        });
        atoms.forEach((m) => { const g = state >= 1 ? Math.pow(Math.max(0, Math.cos(ph * Math.PI * 2)), 6) * .9 : 0; m.material.emissiveIntensity = lerp(m.material.emissiveIntensity, g, .3); });
        const sc = state === 2 ? .82 : 1; mol.scale.setScalar(lerp(mol.scale.x, 1.05 * sc, k));
      }
    };
  })();

  /* ---------------- label projection ---------------- */
  const v3 = new THREE.Vector3();
  function placeLabel(el, world) {
    v3.copy(world).project(camera);
    el.style.left = ((v3.x + 1) / 2 * innerWidth) + "px";
    el.style.top = ((1 - v3.y) / 2 * innerHeight) + "px";
  }

  /* ---------------- engine ---------------- */
  const mouse = { x: 0, y: 0 };
  addEventListener("mousemove", e => { mouse.x = (e.clientX / innerWidth - .5) * 2; mouse.y = -(e.clientY / innerHeight - .5) * 2; });
  let current = null, currentName = null, token = 0, running = false;
  function resize() { renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.getDrawingBufferSize(SHARED.res.value); }
  addEventListener("resize", resize); resize();

  function loop() {
    if (!running) return;
    requestAnimationFrame(loop);
    const dt = Math.min(clock.getDelta(), .05); const t = clock.elapsedTime;
    if (!current) return;
    current.update(t, dt);
    const k = ease(1.6, dt);
    camera.position.lerp(camGoal.pos, k); camLook.lerp(camGoal.look, k); camera.lookAt(camLook);
    renderer.render(current.scene, camera);
  }

  function set(name, step) {
    const my = ++token;
    if (!name) {
      canvas.classList.remove("on");
      if (current && current.leave) current.leave();
      setTimeout(() => { if (!canvas.classList.contains("on")) running = false; }, 1200);
      currentName = null;
      return;
    }
    const sc = S[name];
    if (name !== currentName) {
      if (current && current.leave) current.leave();
      const swap = () => {
        if (my !== token) return;
        current = sc; currentName = name;
        if (sc.enter) sc.enter();
        if (sc.setStep) sc.setStep(step || 0);
        camera.position.copy(camGoal.pos).add(new THREE.Vector3(0, 0, 3)); camLook.copy(camGoal.look);
        canvas.classList.add("on");
      };
      if (canvas.classList.contains("on") && current) { canvas.classList.remove("on"); setTimeout(swap, 700); }
      else swap();
      if (!running) { running = true; clock.getDelta(); loop(); }
    } else if (sc.setStep) sc.setStep(step || 0);
  }
  window.Scenes3D = { set, clearZone(a, b) { SHARED.clearR.value.set(a, b); } };
})();
