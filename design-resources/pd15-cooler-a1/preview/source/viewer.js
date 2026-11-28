// Adapted from zudo-pd/products/led-lamp/doc/enclosure-viewer/viewer.js.
// The scene is embedded at build time. No runtime network requests are made.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const el = (id) => document.getElementById(id);
const viewport = el('viewport');
const status = el('status');
const aliases = {
  board_b: 'board-b', p15: 'board-p15', board_p15: 'board-p15',
  cooler_hardware: 'cooler-hardware', support_hardware: 'supports',
};
const groupOf = (group) => aliases[group] || group;
const groupNames = {
  'board-b': 'Board B', 'board-p15': 'P15 input module', plate: 'Aluminium plate',
  pad: 'Thermal pads', 'cooler-hardware': 'Cooler fasteners',
  legs: 'Adhesive legs', supports: 'Existing supports',
};
const state = { ready: false, view: 'assembled', explode: 0, plate: 'opaque', labels: false, groups: {} };
window.pd15Preview = { ready: false, getState: () => ({ ...state }) };

async function readScene() {
  const node = el('scene-data');
  const bytes = Uint8Array.from(atob(node.textContent.trim()), (ch) => ch.charCodeAt(0));
  if (node.dataset.compression === 'gzip') {
    if (!globalThis.DecompressionStream) throw new Error('Please open this file in a current Chrome, Edge, Firefox or Safari browser.');
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    return JSON.parse(await new Response(stream).text());
  }
  return JSON.parse(new TextDecoder().decode(bytes));
}

async function main() {
  const data = await readScene();
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.setClearColor(0xe8e9e3);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.1;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  viewport.append(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, .1, 3000);
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false;
  controls.screenSpacePanning = true;
  controls.minDistance = 8;
  controls.maxDistance = 1200;
  controls.listenToKeyEvents(viewport);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x7a8074, 2.5));
  const key = new THREE.DirectionalLight(0xfff7e7, 3.1);
  key.position.set(-90, -110, 200);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -130; key.shadow.camera.right = 130;
  key.shadow.camera.top = 130; key.shadow.camera.bottom = -130;
  key.shadow.camera.near = 1; key.shadow.camera.far = 450;
  key.shadow.bias = -.0001; key.shadow.normalBias = .16;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0xe7f0ff, 2.1);
  fill.position.set(130, 110, 90); scene.add(fill);
  const underside = new THREE.DirectionalLight(0xfff8ed, 1.7);
  underside.position.set(50, -80, -130); scene.add(underside);

  const geometries = new Map();
  for (const entry of data.geometries) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(entry.positions, 3));
    if (entry.indices?.length) geometry.setIndex(entry.indices);
    if (entry.normals?.length) geometry.setAttribute('normal', new THREE.Float32BufferAttribute(entry.normals, 3));
    else geometry.computeVertexNormals();
    geometry.computeBoundingBox(); geometry.computeBoundingSphere();
    geometries.set(entry.id, geometry);
  }
  const parts = [];
  for (const entry of data.parts) {
    const geometry = geometries.get(entry.geometry);
    if (!geometry) throw new Error(`Missing geometry for ${entry.name}`);
    const group = groupOf(entry.group);
    const material = new THREE.MeshStandardMaterial({
      color: entry.color || (group === 'plate' ? '#444b4a' : '#b8b9b3'),
      // The anodized outer surface is shown with a diffuse coating so its
      // reliefs remain legible without an environment-map photograph.
      roughness: group === 'plate' ? .55 : (entry.roughness ?? .57),
      metalness: group === 'plate' ? .18 : (entry.metalness ?? .06),
      opacity: entry.opacity ?? 1,
      transparent: (entry.opacity ?? 1) < 1,
      depthWrite: (entry.opacity ?? 1) >= 1,
    });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.name = entry.name;
    const matrix = entry.matrix || entry.matrix16;
    if (matrix?.length === 16) mesh.applyMatrix4(new THREE.Matrix4().fromArray(matrix));
    else {
      mesh.position.fromArray(entry.position || [0, 0, 0]);
      mesh.rotation.fromArray([...(entry.rotation || [0, 0, 0]), 'XYZ']);
    }
    mesh.castShadow = true; mesh.receiveShadow = true;
    scene.add(mesh);
    parts.push({ ...entry, group, mesh, basePosition: mesh.position.clone(), explodeVector: new THREE.Vector3().fromArray(entry.explode || [0, 0, 0]) });
    state.groups[group] = true;
  }
  const initialBounds = new THREE.Box3();
  for (const part of parts) initialBounds.expandByObject(part.mesh);
  const center = initialBounds.getCenter(new THREE.Vector3());
  key.target.position.copy(center); scene.add(key.target);
  const floorZ = initialBounds.min.z - .12;
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(500, 500), new THREE.ShadowMaterial({ color: 0x3b473c, opacity: .19 }));
  floor.position.set(center.x, center.y, floorZ); floor.receiveShadow = true; scene.add(floor);
  const grid = new THREE.GridHelper(240, 24, 0xb9bdb3, 0xcbd0c5);
  grid.rotation.x = Math.PI / 2; grid.position.set(center.x, center.y, floorZ - .03);
  grid.material.transparent = true; grid.material.opacity = .36; scene.add(grid);

  const labels = (data.labels || []).map((entry) => {
    const node = document.createElement('span');
    node.className = `model-label ${entry.group === 'pad' ? 'model-label-pad' : ''}`;
    node.textContent = entry.text; el('labels').append(node);
    const fallbackGroup = entry.group === 'pad' ? 'pad' : 'plate';
    const fallback = parts.find((p) => p.group === fallbackGroup)?.explodeVector || new THREE.Vector3();
    return { ...entry, node, basePosition: new THREE.Vector3().fromArray(entry.position), explodeVector: entry.explode ? new THREE.Vector3().fromArray(entry.explode) : fallback.clone() };
  });
  const point = new THREE.Vector3();
  let frame;
  const render = () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      const { width, height } = viewport.getBoundingClientRect();
      renderer.setSize(Math.max(1, width), Math.max(1, height), false);
      camera.aspect = width / Math.max(1, height); camera.updateProjectionMatrix();
      renderer.render(scene, camera);
      for (const label of labels) {
        point.copy(label.basePosition).addScaledVector(label.explodeVector, state.explode).project(camera);
        const padVisible = label.group !== 'pad' || (state.groups.pad && (state.plate !== 'opaque' || state.explode > .08));
        const visible = state.labels && padVisible && point.z > -1 && point.z < 1;
        label.node.hidden = !visible;
        const plateTitle = label.text === 'Aluminium plate · A1';
        if (visible) label.node.style.transform = `translate(${(point.x + 1) * width / 2 + (plateTitle ? 70 : 0)}px,${(1 - point.y) * height / 2 - (plateTitle ? 30 : 0)}px) translate(-50%,-140%)`;
      }
    });
  };
  controls.addEventListener('change', render);
  const resize = new ResizeObserver(() => { if (state.ready) fit(); else render(); }); resize.observe(viewport);
  const directions = {
    assembled: new THREE.Vector3(1.1, -1.4, 1.05).normalize(),
    exploded: new THREE.Vector3(1.25, -1.65, .38).normalize(),
    rear: new THREE.Vector3(0, .0001, 1).normalize(),
    front: new THREE.Vector3(0, -.0001, -1).normalize(),
  };
  function fit(direction = null) {
    const bounds = new THREE.Box3();
    for (const part of parts) if (part.mesh.visible) bounds.expandByObject(part.mesh);
    if (bounds.isEmpty()) return;
    const target = bounds.getCenter(new THREE.Vector3());
    const size = bounds.getSize(new THREE.Vector3());
    const { width, height } = viewport.getBoundingClientRect();
    const vertical = THREE.MathUtils.degToRad(camera.fov);
    const horizontal = 2 * Math.atan(Math.tan(vertical / 2) * width / Math.max(1, height));
    const distance = size.length() / 2 / Math.sin(Math.min(vertical, horizontal) / 2) * 1.04;
    const vector = direction || camera.position.clone().sub(controls.target).normalize();
    if (vector.lengthSq() === 0) vector.copy(directions.assembled);
    camera.position.copy(target).addScaledVector(vector, distance);
    camera.near = .1; camera.far = Math.max(1500, distance * 6);
    controls.target.copy(target); controls.update(); render();
  }
  function update(refit = false) {
    for (const part of parts) {
      part.mesh.position.copy(part.basePosition).addScaledVector(part.explodeVector, state.explode);
      part.mesh.visible = state.groups[part.group] !== false && !(part.group === 'plate' && state.plate === 'hidden');
      if (part.group === 'plate') {
        const transparent = state.plate === 'transparent';
        part.mesh.material.transparent = transparent;
        part.mesh.material.opacity = transparent ? .19 : 1;
        part.mesh.material.depthWrite = !transparent;
        part.mesh.castShadow = !transparent;
      }
    }
    floor.visible = grid.visible = state.view !== 'front';
    el('explode').value = Math.round(state.explode * 100);
    el('explode-value').textContent = `${Math.round(state.explode * 100)}%`;
    el('show-labels').checked = state.labels;
    for (const button of document.querySelectorAll('[data-view]')) button.setAttribute('aria-pressed', String(button.dataset.view === state.view));
    for (const button of document.querySelectorAll('[data-plate]')) button.setAttribute('aria-pressed', String(button.dataset.plate === state.plate));
    const count = parts.filter((p) => p.mesh.visible).length;
    status.textContent = 'Board B + P15 · millimetres · A1 · offline';
    viewport.dataset.visibleParts = count;
    viewport.dataset.separation = state.explode;
    const descriptions = {
      assembled: 'Installed orientation · component face down, cooler above',
      exploded: 'Exploded cooler stack · spacing is for inspection only',
      rear: 'Rear view · X is mirrored relative to the PCB front drawing',
      front: 'Front view · component side · hide P15 to inspect beneath it',
    };
    el('view-caption').textContent = descriptions[state.view];
    if (refit) fit();
    render();
  }
  function setView(view) {
    if (!directions[view]) throw new Error(`Unknown view: ${view}`);
    state.view = view; state.explode = view === 'exploded' ? 1 : 0;
    update(); fit(directions[view]);
  }
  function setPlate(mode) {
    if (!['opaque', 'transparent', 'hidden'].includes(mode)) throw new Error(`Unknown plate mode: ${mode}`);
    state.plate = mode; update();
  }
  function setLabels(show) { state.labels = Boolean(show); update(); }
  function setExplode(value) {
    state.explode = Math.max(0, Math.min(1, Number(value)));
    state.view = state.explode > 0 ? 'exploded' : 'assembled'; update(true);
  }
  function setGroup(name, visible) {
    const group = groupOf(name); state.groups[group] = Boolean(visible);
    const input = document.querySelector(`[data-group="${group}"]`);
    if (input) input.checked = Boolean(visible);
    update();
  }
  for (const [group, name] of Object.entries(groupNames)) {
    if (!(group in state.groups) || group === 'plate') continue;
    const label = document.createElement('label'); label.className = 'check';
    const input = document.createElement('input'); input.type = 'checkbox'; input.checked = true; input.dataset.group = group;
    input.addEventListener('change', () => setGroup(group, input.checked));
    const text = document.createElement('span'); text.textContent = name;
    label.append(input, text); el('group-controls').append(label);
  }
  for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click', () => setView(button.dataset.view));
  for (const button of document.querySelectorAll('[data-plate]')) button.addEventListener('click', () => setPlate(button.dataset.plate));
  el('fit').addEventListener('click', () => fit());
  el('explode').addEventListener('input', () => {
    state.explode = Number(el('explode').value) / 100; state.view = state.explode > 0 ? 'exploded' : 'assembled'; update();
  });
  el('explode').addEventListener('change', () => fit());
  el('show-labels').addEventListener('change', () => setLabels(el('show-labels').checked));
  viewport.addEventListener('keydown', (event) => {
    const preset = { r: 'rear', f: 'front', e: 'exploded', '0': 'assembled' }[event.key.toLowerCase()];
    if (preset) { event.preventDefault(); setView(preset); }
  });
  const getState = () => ({ ...state, groups: { ...state.groups }, revision: data.revision, totalParts: parts.length,
    visibleParts: parts.filter((p) => p.mesh.visible).length, canvas: [renderer.domElement.width, renderer.domElement.height] });
  window.pd15Preview = { ready: true, getState, setView, setPlate, setLabels, setExplode, setGroup, fit,
    render: () => { renderer.render(scene, camera); },
    canvas: renderer.domElement,
  };
  state.ready = true;
  const query = new URLSearchParams(location.search);
  setView(directions[query.get('view')] ? query.get('view') : 'assembled');
  if (['opaque', 'transparent', 'hidden'].includes(query.get('plate'))) setPlate(query.get('plate'));
  if (query.has('labels')) setLabels(['1', 'true'].includes(query.get('labels')));
  if (query.has('explode')) setExplode(query.get('explode'));
  viewport.dataset.ready = 'true';
  el('loading').hidden = true;
  window.addEventListener('pagehide', () => {
    resize.disconnect(); controls.dispose(); renderer.dispose(); cancelAnimationFrame(frame);
    for (const geometry of geometries.values()) geometry.dispose();
    for (const part of parts) part.mesh.material.dispose();
    floor.geometry.dispose(); floor.material.dispose(); grid.geometry.dispose(); grid.material.dispose();
  }, { once: true });
}

main().catch((error) => {
  status.textContent = `Preview unavailable: ${error.message}`;
  el('loading').textContent = error.message;
  viewport.dataset.ready = 'error';
  window.pd15Preview.error = String(error);
  console.error(error);
});
