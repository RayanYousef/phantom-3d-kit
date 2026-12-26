// Some lines come from the example scenes of Teardown, https://github.com/elvarofficial/teardown
// MIT License, copyright (c) 2026 elvarofficial, copyright (c) 2026 whaleyxbt. Full text: licenses/teardown.txt
// The studio: pale backdrop, soft floor shadow, bright soft boxes with dark gaps so brushed metal has something to reflect.
// For flight the floor fades out and air streaks run past. frame(state, cam) draws one frame.
import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {GTAOPass} from 'three/addons/postprocessing/GTAOPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {Pass} from 'three/addons/postprocessing/Pass.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {rng} from 'teardown-kit/util.js';
import {loadPhantom} from './phantom.js';

const V3 = THREE.Vector3;
export async function createStage({canvas, glb}) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance'});
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.22;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.VSMShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 16 / 9, 0.05, 60);

  // backdrop: a big sphere with a soft gradient, a touch bluer in flight
  const sky = new THREE.Mesh(new THREE.SphereGeometry(30, 32, 24), new THREE.ShaderMaterial({side: THREE.BackSide, depthWrite: false, uniforms: {air: {value: 0}},
    vertexShader: 'varying vec4 p; void main(){ p = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position = p; }',
    fragmentShader: `uniform float air; varying vec4 p; void main(){ vec2 s = p.xy / p.w; float y = s.y * 0.5 + 0.5; float v = clamp(length(s * vec2(0.75, 0.85) - vec2(0.0, 0.08)), 0.0, 1.4);
      vec3 a = mix(vec3(0.80, 0.815, 0.835), vec3(0.955, 0.96, 0.968), smoothstep(0.0, 0.75, y)); vec3 b = mix(vec3(0.90, 0.94, 0.965), vec3(0.62, 0.76, 0.87), smoothstep(0.05, 1.0, y));
      vec3 c = mix(a, b, air) * 0.93 * (1.0 - 0.13 * v * v); gl_FragColor = vec4(pow(c, vec3(2.2)), 1.0);
     
    }`, toneMapped: false}));
  sky.frustumCulled = false;
  sky.renderOrder = -10;
  scene.add(sky);

  { // what the metal sees
    const env = new THREE.Scene();
    env.background = new THREE.Color('#7b7f86');
    const box = (w, h, x, y, z, k, c = '#ffffff') => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
    box(10, 8, 0, 11, 4, 3.6); box(4, 14, -12, 4, 6, 3.6); box(4, 14, 12, 4, 5, 3.2, '#eaf4ff'); box(3, 14, -10, 3, -9, 3.6, '#dcefff'); box(3, 14, 10, 3, -9, 3.6, '#dcefff'); box(15, 5, 0, 2.5, 13, 1.9);
    const g = new THREE.Mesh(new THREE.CircleGeometry(40, 32), new THREE.MeshBasicMaterial({color: '#8e9196'})); g.rotation.x = -Math.PI / 2; g.position.y = -3; env.add(g);
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(env, 0.015).texture;
    scene.environmentIntensity = 1.18;
    pm.dispose();
  }
  const sun = new THREE.DirectionalLight('#fff6ea', 1.7);
  sun.position.set(-2.2, 4.4, 3.4);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {left: -1.9, right: 1.9, top: 2.4, bottom: -1.9, near: 0.5, far: 11});
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 4; sun.shadow.blurSamples = 16; sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.004;
  const kick = new THREE.DirectionalLight('#cfe8ff', 1.3);
  kick.position.set(2.6, 2.4, -3.2);
  scene.add(sun, sun.target, kick, new THREE.HemisphereLight('#ffffff', '#c3c7ce', 1.35));

  const shade = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), new THREE.ShadowMaterial({color: '#3f464f', opacity: 0.3, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8}));
  shade.rotation.x = -Math.PI / 2;
  shade.receiveShadow = true;
  scene.add(shade);

  // air streaks: positions fixed at load, moved by the travelled distance only
  const N = 170;
  const r = rng(20261224);
  const seeds = Array.from({length: N}, () => { const a = r() * Math.PI * 2; const d = 1.25 + 3.6 * Math.sqrt(r()); return {x: Math.cos(a) * d, y: Math.sin(a) * d, z: r() * 16, l: 0.5 + 1.6 * r(), w: 0.5 + r()}; });
  const streaks = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({color: '#ffffff', transparent: true, opacity: 0.7, depthWrite: false}), N);
  streaks.frustumCulled = false;
  streaks.userData.flame = true;
  scene.add(streaks);
  const mat = new THREE.Matrix4();

  const S = await loadPhantom(glb);
  scene.add(S.root);
  for (const m of S.mats) if (!m.name.startsWith('cyan')) m.envMapIntensity = 1.0;

  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(4, 4, {type: THREE.HalfFloatType, samples: 4}));
  composer.addPass(new RenderPass(scene, camera));
  class Do extends Pass { constructor(fn) { super(); this.needsSwap = false; this.fn = fn; } render() { this.fn(); } }
  const vis = {};
  const hide = (on) => { for (const [k, o] of [['shade', shade], ['streaks', streaks], ['sky', sky], ...S.flames.map((x, i) => [`f${i}`, x.f])]) { if (!on) { vis[k] = o.visible; o.visible = false; } else o.visible = vis[k]; } };
  const gtao = new GTAOPass(scene, camera, 4, 4);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = 0.85;
  gtao.updateGtaoMaterial({radius: 0.06, distanceExponent: 1.3, thickness: 0.6, scale: 1.0, samples: 16, distanceFallOff: 1.0, screenSpaceRadius: false});
  gtao.updatePdMaterial({lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16});
  composer.addPass(new Do(() => hide(false)));
  composer.addPass(gtao);
  composer.addPass(new Do(() => hide(true)));
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.16, 0.45, 1.25);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  const size = {w: 1600, h: 900};
  const resize = (w, h, pr) => { size.w = w; size.h = h; renderer.setPixelRatio(pr); renderer.setSize(w, h, false); composer.setPixelRatio(pr); composer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); };
  // cam: target, azimuth from the front towards the machine's left, elevation (degrees), distance, field of view, screen shift
  const setCam = (c) => {
    const az = THREE.MathUtils.degToRad(c.az); const el = THREE.MathUtils.degToRad(c.el);
    camera.fov = c.fov ?? 26;
    camera.position.set(c.tx + c.d * Math.cos(el) * Math.sin(az), Math.max(0.05, c.ty + c.d * Math.sin(el)), c.tz + c.d * Math.cos(el) * Math.cos(az));
    camera.up.set(Math.sin(THREE.MathUtils.degToRad(c.roll ?? 0)), Math.cos(THREE.MathUtils.degToRad(c.roll ?? 0)), 0);
    camera.lookAt(c.tx, c.ty, c.tz);
    camera.setViewOffset(size.w, size.h, -(c.sx ?? 0), -(c.sy ?? 0), size.w, size.h);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  };
  /** pose first (so a camera can follow the result), then draw */
  const pose = (state) => {
    S.pose(state);
    const air = state.air ?? 0;
    sky.material.uniforms.air.value = air;
    shade.material.opacity = 0.3 * (1 - air);
    shade.visible = air < 0.98;
    streaks.visible = air > 0.02 && (state.speed ?? 0) > 0.02;
    if (streaks.visible) {
      const sp = state.speed;
      streaks.material.opacity = 0.75 * Math.min(1, sp * 1.2) * air;
      seeds.forEach((s, i) => { const z = 8 - ((((s.z + (state.dist ?? 0)) % 16) + 16) % 16); mat.makeScale(0.004 * s.w, 0.004 * s.w, s.l * (0.15 + sp)); mat.setPosition(s.x, s.y + 1.5, z); streaks.setMatrixAt(i, mat); });
      streaks.instanceMatrix.needsUpdate = true;
    }
  };
  const draw = (cam) => { setCam(cam); sun.target.position.set(0, S.root.position.y + 0.9, 0); sun.position.set(-2.2, S.root.position.y + 4.4, 3.4); composer.render(); };
  const pv = new V3();
  const project = (v) => { pv.copy(v).project(camera); return [(pv.x * 0.5 + 0.5) * size.w, (-pv.y * 0.5 + 0.5) * size.h, pv.z]; };
  const setQuality = ({samples, ao, shadow}) => {
    for (const t of [composer.renderTarget1, composer.renderTarget2]) { t.samples = samples; t.dispose(); }
    gtao.enabled = ao;
    sun.shadow.mapSize.set(shadow, shadow); sun.shadow.map?.dispose(); sun.shadow.map = null;
  };
  return {renderer, scene, camera, composer, S, resize, pose, draw, project, size, setQuality};
}
