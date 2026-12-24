import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const W = 1728, H = 2304;
let renderer, scene, root, env, rig;

// A soft photo studio: big overhead light, bright walls, darker floor bounce.
function studio() {
  const s = new THREE.Scene();
  const box = new THREE.Mesh(new THREE.BoxGeometry(12, 8, 12),
    new THREE.MeshBasicMaterial({ side: THREE.BackSide, color: 0x2c2c2c }));
  s.add(box);
  const panel = (w, h, x, y, z, v) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(v, v, v), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(5, 5, 0, 3.9, 1.6, 4.6);
  panel(2.2, 6, -5.8, 1.5, 2.2, 4.2);
  panel(2.2, 6, 5.8, 1.5, 2.2, 4.2);
  panel(3, 5, -5.8, 1.5, -3.0, 2.6);
  panel(3, 5, 5.8, 1.5, -3.0, 2.6);
  panel(7, 4, 0, 0.6, 5.9, 0.95);
  panel(12, 12, 0, -3.9, 0, 0.35);
  return s;
}

window.start = async (b64) => {
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.NoToneMapping;
  document.body.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  env = new THREE.PMREMGenerator(renderer).fromScene(studio(), 0.03).texture;
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const gltf = await new GLTFLoader().parseAsync(bytes.buffer, '');
  root = gltf.scene;
  root.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; } });
  scene.add(root);
  rig = new THREE.Group(); scene.add(rig);
  for (const [x, y, z, i, cast] of [[0.8, 5, 3.0, 0.95, true], [-2.5, 3, 4, 0.6, false], [0, 5, -3.5, 1.5, false]]) {
    const l = new THREE.DirectionalLight(0xffffff, i);
    l.position.set(x, y, z); l.castShadow = cast;
    if (cast) {
      l.shadow.mapSize.set(4096, 4096); l.shadow.radius = 8; l.shadow.bias = -0.0004; l.shadow.normalBias = 0.002;
      Object.assign(l.shadow.camera, { left: -1.4, right: 1.4, top: 1.6, bottom: -1.6, near: 1, far: 10 });
    }
    rig.add(l); rig.add(l.target);
  }
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.ShadowMaterial({ opacity: 0.18 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; floor.name = '__floor'; scene.add(floor);
};

window.shot = ({ view = 'front', fov, distance, height, crop, mask, azimuth, hide, only }) => {
  const cam = new THREE.PerspectiveCamera(fov, W / H, 0.1, 50);
  const az = THREE.MathUtils.degToRad(azimuth ?? { front: 0, back: 180, side: 90, threeq: 35, threeqback: 145 }[view]);
  cam.position.set(Math.sin(az) * distance, height, Math.cos(az) * distance);
  cam.lookAt(0, height, 0);
  if (crop) cam.setViewOffset(W, H, ...crop);
  if (crop) renderer.setSize(...cropSize(crop)); else renderer.setSize(W, H);
  // The light follows the camera, as in the reference pictures.
  rig.rotation.y = az; rig.updateMatrixWorld(true); scene.environmentRotation.set(0, az, 0);
  const floor = scene.getObjectByName('__floor');
  floor.visible = !mask;
  root.traverse(o => { if (o.isMesh) {
    const n = (o.name + '|' + (o.parent?.name ?? ''));
    o.visible = !(hide && new RegExp(hide).test(n)) && !(only && !new RegExp(only).test(n)); } });
  scene.background = new THREE.Color(mask ? 0x000000 : 0xc8c8c8);
  scene.environment = env; scene.environmentIntensity = 0.82;
  scene.overrideMaterial = mask ? new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }) : null;
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL('image/png').split(',')[1];
};
// Crops are drawn enlarged, so small details can be checked by eye.
function cropSize([, , w, h]) { const s = Math.min(4, 1600 / Math.max(w, h)); return [Math.round(w * s), Math.round(h * s)]; }
