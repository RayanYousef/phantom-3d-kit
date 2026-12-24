// The machine. One file with real parts, real pivots and baked clips; pose() is a pure function of its input:
//   clips   [[name, seconds, weight], ...]   what the rig is doing
//   limb    0..1                             limbs pulled apart along the skeleton
//   armor   0..1                             armor lifted off the inner frame
//   glow, thrust  0..1                       lights, thruster flames
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import DATA from './phantom.json';

const V3 = THREE.Vector3;
export {DATA};
export const FPS = 24;
export const nf = (n) => n.toLocaleString('en-US');

// where each bone's parts go when the limbs separate, left side, metres (x out, y up, z front)
const LIMB = {
  Head: [0, 0.27, 0.02], Neck: [0, 0.13, 0], Chest: [0, 0, 0], Clavicle: [0.07, 0.02, 0], Pauldron: [0.2, 0.1, 0.03], UpperArm: [0.17, -0.03, 0],
  Forearm: [0.25, -0.13, 0.02], Hand: [0.31, -0.25, 0.02], Backpack_Root: [0, 0.04, -0.36], Wing_Mount: [0.1, 0.05, -0.42], Wing_Upper: [0.22, 0.23, -0.42],
  Wing_Side: [0.42, 0.1, -0.42], Wing_Outer: [0.46, -0.08, -0.42], Wing_Inner: [0.22, -0.16, -0.48], Spine_02: [0, -0.07, 0], Spine_01: [0, -0.13, 0], Pelvis: [0, -0.21, 0],
  Skirt_Front: [0.05, -0.25, 0.25], Skirt_Side: [0.23, -0.23, 0], Skirt_Rear: [0.05, -0.25, -0.25], Thigh: [0.08, -0.37, 0], Shin: [0.11, -0.54, 0], Foot: [0.13, -0.68, 0], Toe: [0.14, -0.69, 0.15],
};
export const LIFT = 0.7; // the whole machine rises by this much, so the feet stay above the floor
const FINGER = {Thumb: [-0.02, 0, 0.05], Index: [0.02, -0.02, 0.035], Middle: [0.02, -0.03, 0.012], Ring: [0.02, -0.03, -0.012], Little: [0.02, -0.02, -0.035]};
const LAYER = {front: [0, 0, 0.17], back: [0, 0, -0.17], out: [0.15, 0, 0], in: [-0.1, 0, 0], top: [0, 0.11, 0], low: [0, -0.1, 0], frame: [0, 0, 0]};
const split = (bone) => { const m = /^(.*)_([LR])$/.exec(bone); return m ? [m[1], m[2] === 'R' ? -1 : 1] : [bone, 1]; };
function offsets(p) {
  const [base, s] = split(p.bone);
  let limb = LIMB[base];
  let k = 1;
  const f = /^(Thumb|Index|Middle|Ring|Little)_(\d)$/.exec(base);
  if (f) { const a = FINGER[f[1]]; const n = Number(f[2]); limb = LIMB.Hand.map((v, i) => v + a[i] + (i === 1 ? -0.028 * n : 0)); k = 0; }
  if (base.startsWith('Hand')) k = 0.35;
  if (base === 'Head') k = 0.8;
  if (base.startsWith('Wing')) k = 0.55;
  if (base.startsWith('Skirt') || base === 'Toe' || base === 'Neck') k = 0.3;
  const l = LAYER[p.layer].map((v) => v * k);
  return [new V3(limb[0] * s, limb[1], limb[2]), new V3(l[0] * s, l[1], l[2])];
}

// the eight groups of the build, named for people
export const GROUPS = [
  {id: '01_Head_VFin', name: 'Head & V-fin', bones: /^Head/, note: 'Four-prong V-fin, twin sensors'},
  {id: '02_Torso_CoreReactor', name: 'Core reactor', bones: /^(Chest|Spine)/, note: 'Six-sided core behind stepped glass'},
  {id: '03_Arms_Shoulders', name: 'Arms & hands', bones: /^(Clavicle|Pauldron|UpperArm|Forearm|Hand|Thumb|Index|Middle|Ring|Little)/, note: 'Double-hinge elbow, 15 joints per hand'},
  {id: '04_Thruster_Wing_Backpack', name: 'Wings & backpack', bones: /^(Backpack|Wing)/, note: 'Eight moving blades, two main thrusters'},
  {id: '06_Waist_Skirt_Armor', name: 'Skirt armor', bones: /^(Pelvis|Skirt)/, note: 'Six plates, each on its own hinge'},
  {id: '07_Thighs_Knee_Joints', name: 'Thighs & knees', bones: /^Thigh/, note: 'Disc knee with rear piston'},
  {id: '08_LowerLegs_Ankle_Feet', name: 'Lower legs & feet', bones: /^(Shin|Foot|Toe)/, note: 'Calf thrusters, split toe'},
  {id: '05_Inner_Skeletal_Frame', name: 'Inner frame', bones: /^Neck/, note: 'Spine, neck and joint balls'},
].map((g) => ({...g, ...DATA.groups[g.id]}));

const FLAME_VS = 'varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ vUv = uv; vec4 p = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-p.xyz); gl_Position = projectionMatrix * p; }';
const FLAME_FS = `uniform float k; uniform float time; uniform vec3 tint; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
void main(){ float x = 1.0 - vUv.y; float face = pow(max(0.0, abs(dot(normalize(vN), normalize(vV)))), 1.4);
  float w = n(vec2(vUv.x * 8.0, x * 5.0 - time * 14.0)) * 0.6 + n(vec2(vUv.x * 18.0, x * 11.0 - time * 23.0)) * 0.4;
  float a = pow(max(0.0, 1.0 - x), 1.5) * face * (0.55 + 0.65 * w) * clamp(k * 1.5, 0.0, 1.0); float hot = pow(max(0.0, 1.0 - x), 4.0) * face;
  gl_FragColor = vec4(mix(tint, vec3(0.93, 1.0, 1.0), clamp(hot * 1.3 + 0.10, 0.0, 1.0)) * (1.0 + 0.5 * hot), clamp(a * 1.9, 0.0, 0.97));
}`;

export async function loadPhantom(data) {
  const buf = typeof data === 'string' ? Uint8Array.from(atob(data), (c) => c.charCodeAt(0)).buffer : data;
  const gltf = await new GLTFLoader().parseAsync(buf, '');
  const root = new THREE.Group();
  root.add(gltf.scene);
  gltf.scene.updateMatrixWorld(true);
  const node = {};
  gltf.scene.traverse((o) => { if (o.name) node[o.name] = o; });
  const mats = new Set();
  const pieces = DATA.pieces.map((p) => {
    const o = node[p.name];
    const [limb, layer] = offsets(p);
    const inv = o.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
    const meshes = [];
    o.traverse((m) => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; meshes.push(m); mats.add(m.material); } });
    return {...p, o, meshes, base: o.position.clone(), limbW: limb, layerW: layer, limb: limb.clone().applyQuaternion(inv), layerL: layer.clone().applyQuaternion(inv), group: GROUPS.find((g) => g.bones?.test(p.bone))?.id};
  });
  for (const m of mats) for (const t of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap]) if (t) t.anisotropy = 8;
  // each assembly gets its own copies of the materials, so one can stay solid while the others fade to a pale ghost
  const ghost = {};
  const glowMats = [];
  const copies = new Map();
  for (const p of pieces) for (const m of p.meshes) {
    const key = `${p.group}|${m.material.name}`;
    if (!copies.has(key)) {
      const c = m.material.clone();
      const u = (ghost[p.group] ??= {value: 0});
      c.onBeforeCompile = (sh) => { sh.uniforms.uGhost = u; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uGhost;').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, vec3(0.70, 0.725, 0.755) + outgoingLight * 0.22, uGhost);\n#include <opaque_fragment>'); };
      c.customProgramCacheKey = () => 'ghost';
      if (c.name.startsWith('cyan_glow')) glowMats.push(c);
      copies.set(key, c);
    }
    m.material = copies.get(key);
  }
  mats.clear();
  for (const c of copies.values()) mats.add(c);
  const rest = {};
  for (const b of Object.keys(DATA.joints)) rest[b] = node[b].quaternion.clone().invert();

  // clips: every action stays active, weights pick what is seen
  const mixer = new THREE.AnimationMixer(gltf.scene);
  const acts = {};
  for (const c of gltf.animations) { const a = mixer.clipAction(c); a.play(); a.paused = true; a.setEffectiveWeight(0); acts[c.name.replace(/_Phantom$/, '')] = a; }

  // thruster flames, on the parts that carry the real nozzles
  const flames = [];
  const flame = (bone, at, dir, r, len, main) => {
    const g = new THREE.CylinderGeometry(r * 0.95, r * 0.42, 1, 28, 18, true);
    g.translate(0, -0.5, 0);
    const m = new THREE.ShaderMaterial({vertexShader: FLAME_VS, fragmentShader: FLAME_FS, uniforms: {k: {value: 0}, time: {value: 0}, tint: {value: new THREE.Color('#0596d8')}}, transparent: true, depthWrite: false, side: THREE.DoubleSide});
    const f = new THREE.Mesh(g, m);
    f.renderOrder = 5;
    f.userData.flame = true;
    const holder = new THREE.Group();
    holder.position.set(...at);
    holder.quaternion.setFromUnitVectors(new V3(0, -1, 0), new V3(...dir).normalize());
    holder.add(f);
    gltf.scene.updateMatrixWorld(true);
    root.add(holder);
    holder.updateMatrixWorld(true);
    node[bone].attach(holder);
    flames.push({f, m, len, main, holder, home: holder.position.clone(), piece: pieces.find((p) => p.bone === bone)});
  };
  for (const s of [1, -1]) {
    flame(s > 0 ? 'Backpack_Root' : 'Backpack_Root', [0.104 * s, 1.232, -0.156], [0.19 * s, -0.77, -0.6], 0.037, 0.86, true);
    flame(s > 0 ? 'Shin_L' : 'Shin_R', [0.205 * s, 0.392, -0.138], [0.05 * s, -0.95, -0.3], 0.018, 0.34, false);
  }

  const q = new THREE.Quaternion();
  /** signed bend of a joint about its hinge, in degrees, read back from the pose */
  const angle = (bone) => { q.copy(rest[bone]).multiply(node[bone].quaternion); const d = THREE.MathUtils.radToDeg(2 * Math.atan2(q.x, q.w)); return ((((d + 180) % 360) + 360) % 360) - 180; };
  const tmp = new V3();
  const pose = ({clips, limb = 0, armor = 0, glow = 1, thrust = 0, time = 0, focus = null, ghostK = 0}) => {
    let sum = 0;
    for (const a of Object.values(acts)) a.setEffectiveWeight(0);
    for (const [n, , w] of clips) sum += w;
    for (const [n, t, w] of clips) { const a = acts[n]; a.time = Math.min(Math.max(0, t), a.getClip().duration - 1e-4); a.setEffectiveWeight(a.getEffectiveWeight() + w / sum); }
    mixer.update(0);
    for (const p of pieces) p.o.position.copy(p.base).addScaledVector(p.limb, limb).addScaledVector(p.layerL, armor);
    root.position.y = LIFT * limb;
    for (const m of glowMats) m.emissiveIntensity = 0.03 + 1.12 * glow;
    // baked contact shadows belong to the assembled machine: ease them off while parts are apart
    for (const m of mats) m.aoMapIntensity = 1 - 0.85 * Math.max(limb, armor);
    for (const [g, u] of Object.entries(ghost)) u.value = focus && !focus.includes(g) ? ghostK : 0;
    for (const x of flames) {
      const k = thrust * (x.main ? 1 : 0.8);
      x.f.visible = k > 0.02 && limb < 0.02;
      x.m.uniforms.k.value = k;
      x.m.uniforms.time.value = time;
      x.f.scale.set(1, x.len * (0.25 + 0.9 * k) * (1 + 0.05 * Math.sin(time * 41)), 1);
    }
    root.updateMatrixWorld(true);
  };
  /** centre of the pieces a test picks, in the world, for the current pose */
  const centre = (test, out = new V3()) => {
    out.set(0, 0, 0);
    let n = 0;
    for (const p of pieces) if (test(p)) { p.meshes[0].geometry.boundingBox ?? p.meshes[0].geometry.computeBoundingBox(); p.meshes[0].geometry.boundingBox.getCenter(tmp).applyMatrix4(p.meshes[0].matrixWorld); out.addScaledVector(tmp, p.tris); n += p.tris; }
    return out.multiplyScalar(1 / n);
  };
  return {root, node, pieces, mats, acts, angle, pose, centre, flames, length: (n) => acts[n].getClip().duration};
}
