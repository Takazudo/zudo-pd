import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { VRMLLoader } from 'three/addons/loaders/VRMLLoader.js';

// Data and all dependencies are embedded by build.mjs. The viewer never fetches.
const DATA = JSON.parse(document.querySelector('#preview-data').textContent);
const variant = DATA.variant;
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const rad = THREE.MathUtils.degToRad;
const nextPaint = () => new Promise((resolve) => setTimeout(resolve, 0));
const state = { mode: 'assembled', separation: 0, view: 'overview', bodies: true, copper: true, dnp: false, selected: null };
const boards = new Map();
const parts = [];
const pickables = [];
const templates = new Map();
const textureTasks = [];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
let renderer, scene, camera, controls, grid, highlight, animationFrame = 0, settleFrames = 0;
let viewTween = null, ready = false, renderedFrames = 0;
const root = new THREE.Group();
root.position.set(-55, 42.5, 0);
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const assemblyBounds = new THREE.Box3();
const depthCorner = new THREE.Vector3();

function htmlText(node, value) { node.textContent = String(value ?? '—'); }

function requestRender() {
  if (!animationFrame) animationFrame = requestAnimationFrame(render);
}

function updateCameraClipping(_renderer, _scene, viewCamera) {
  if (assemblyBounds.isEmpty()) return;
  let nearest = Infinity, farthest = -Infinity;
  for (const x of [assemblyBounds.min.x, assemblyBounds.max.x]) {
    for (const y of [assemblyBounds.min.y, assemblyBounds.max.y]) {
      for (const z of [assemblyBounds.min.z, assemblyBounds.max.z]) {
        const depth = -depthCorner.set(x, y, z).applyMatrix4(viewCamera.matrixWorldInverse).z;
        nearest = Math.min(nearest, depth); farthest = Math.max(farthest, depth);
      }
    }
  }
  // Keep the entire assembly ahead of the near plane, including during orbit,
  // pan, focus and separation. Close/inside views retain the 0.1 mm fallback.
  // Fit depth precision to the assembly instead of spending it on empty space.
  const near = Math.max(.1, nearest * .25);
  const far = Math.max(1800, farthest * 1.25, near + 1);
  if (viewCamera.near !== near || viewCamera.far !== far) {
    viewCamera.near = near; viewCamera.far = far; viewCamera.updateProjectionMatrix();
  }
}

function render(now) {
  animationFrame = 0;
  let moving = false;
  if (viewTween) {
    const progress = Math.min(1, (now - viewTween.start) / viewTween.duration);
    const t = 1 - Math.pow(1 - progress, 3);
    camera.position.lerpVectors(viewTween.fromPosition, viewTween.position, t);
    controls.target.lerpVectors(viewTween.fromTarget, viewTween.target, t);
    if (progress === 1) viewTween = null;
    else moving = true;
  }
  moving = controls.update() || moving;
  if (highlight && state.selected) highlight.update();
  renderer.render(scene, camera);
  renderedFrames += 1;
  if (moving) settleFrames = 3;
  if (moving || settleFrames-- > 0) requestRender();
}

function resize() {
  const { width, height } = $('#viewport').getBoundingClientRect();
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  requestRender();
}

function viewCenter() {
  // Shift the subject into the clear area next to the desktop control panel.
  const shift = innerWidth > 760 ? -13 : 0;
  return new THREE.Vector3(shift, -2, 3 + state.separation * .35);
}

function moveCamera(position, target, animate = true) {
  if (!animate || reducedMotion) {
    camera.position.copy(position);
    controls.target.copy(target);
    viewTween = null;
  } else {
    viewTween = { fromPosition: camera.position.clone(), fromTarget: controls.target.clone(), position, target, start: performance.now(), duration: 480 };
  }
  requestRender();
}

function projectedBounds(box, position, target) {
  const probe = new THREE.PerspectiveCamera(camera.fov, camera.aspect, camera.near, camera.far);
  probe.up.copy(camera.up); probe.position.copy(position); probe.lookAt(target); probe.updateMatrixWorld();
  const projected = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
    projected.push(new THREE.Vector3(x, y, z).project(probe));
  }
  return { left: Math.min(...projected.map((p) => p.x)), right: Math.max(...projected.map((p) => p.x)), bottom: Math.min(...projected.map((p) => p.y)), top: Math.max(...projected.map((p) => p.y)) };
}

function setView(name, animate = true) {
  state.view = name;
  $$('[data-view]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.view === name)));
  const center = viewCenter();
  const narrow = innerWidth <= 760;
  const scale = 1;
  const spread = 1 + state.separation / 240;
  const presets = {
    overview: new THREE.Vector3(85, -115, 158),
    front: new THREE.Vector3(0, -.001, 205),
    back: new THREE.Vector3(0, -.001, -205),
    side: new THREE.Vector3(0, -203, 10),
  };
  let position = presets[name].clone().multiplyScalar(scale * spread).add(center);
  if (narrow && ready) {
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(root);
    center.copy(box.getCenter(new THREE.Vector3()));
    const direction = presets[name].clone().normalize();
    let distance = presets[name].length() * spread;
    for (let attempt = 0; attempt < 30; attempt += 1) {
      position = center.clone().addScaledVector(direction, distance);
      const bounds = projectedBounds(box, position, center);
      if (bounds.left >= -.84 && bounds.right <= .84 && bounds.bottom >= -.56 && bounds.top <= .56) break;
      distance *= 1.1;
    }
  }
  moveCamera(position, center, animate);
}

function holePath(hole) {
  const path = new THREE.Path();
  const w = hole.width || hole.diameter;
  const h = hole.height || hole.diameter;
  const a = rad(hole.rotation || 0);
  const radius = Math.min(w, h) / 2;
  const half = (Math.max(w, h) - Math.min(w, h)) / 2;
  const vertical = h > w;
  // Capsule holes preserve slotted USB-C mounting drills as well as circles.
  for (let i = 0; i <= 24; i += 1) {
    const angle = i / 24 * Math.PI * 2;
    let x = Math.cos(angle) * radius;
    let y = Math.sin(angle) * radius;
    if (vertical) y += y >= 0 ? half : -half;
    else x += x >= 0 ? half : -half;
    const px = hole.x + x * Math.cos(a) + y * Math.sin(a);
    const py = -hole.y + x * Math.sin(a) - y * Math.cos(a);
    if (i === 0) path.moveTo(px, py); else path.lineTo(px, py);
  }
  path.closePath();
  return path;
}

function boardShape(board) {
  const outer = board.outline[0];
  const shape = new THREE.Shape(outer.map(([x, y]) => new THREE.Vector2(x, -y)));
  for (const loop of board.outline.slice(1)) shape.holes.push(new THREE.Path(loop.map(([x, y]) => new THREE.Vector2(x, -y))));
  const seen = new Set();
  for (const hole of board.holes) {
    const key = [hole.x, hole.y, hole.width, hole.height, hole.rotation].map((n) => Number(n).toFixed(4)).join(':');
    if (!seen.has(key)) { shape.holes.push(holePath(hole)); seen.add(key); }
  }
  return shape;
}

function mapSurfaceUVs(geometry, board) {
  const positions = geometry.attributes.position;
  const uv = geometry.attributes.uv;
  const [xmin, ymin, xmax, ymax] = board.bounds;
  for (let i = 0; i < positions.count; i += 1) {
    uv.setXY(i, (positions.getX(i) - xmin) / (xmax - xmin), (positions.getY(i) + ymax) / (ymax - ymin));
  }
  return geometry;
}

function surfaceGeometry(shape, board) {
  return mapSurfaceUVs(new THREE.ShapeGeometry(shape, 4), board);
}

function capGeometry(substrate, board, front) {
  // Reuse the substrate's exact Float32 vertices and cap triangle order. A
  // separately triangulated/lifted sheet cannot reliably share its depth.
  const positions = substrate.attributes.position;
  const normals = substrate.attributes.normal;
  const sourceIndex = substrate.index;
  const count = sourceIndex ? sourceIndex.count : positions.count;
  const indices = [];
  const direction = front ? 1 : -1;
  for (let i = 0; i < count; i += 3) {
    const triangle = [0, 1, 2].map((offset) => sourceIndex ? sourceIndex.getX(i + offset) : i + offset);
    if (triangle.every((index) => normals.getZ(index) * direction > .999)) indices.push(...triangle);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', positions);
  geometry.setAttribute('normal', normals);
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(positions.count * 2, 2));
  geometry.setIndex(indices);
  return mapSurfaceUVs(geometry, board);
}

function invariantPosition(shader) {
  // EqualDepth spans two shader programs. GLSL invariance keeps their identical
  // project_vertex calculations identical even after independent compilation.
  shader.vertexShader = `invariant gl_Position;\n${shader.vertexShader}`;
}

async function copperTexture(svg) {
  const image = new Image();
  image.decoding = 'async';
  await new Promise((resolve, reject) => {
    image.onload = resolve;
    image.onerror = () => reject(new Error('Could not decode an embedded copper layer.'));
    image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  });
  const texture = new THREE.Texture(image);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  texture.needsUpdate = true;
  return texture;
}

function styleModel(object) {
  object.traverse((mesh) => {
    if (!mesh.isMesh) return;
    const convert = (source) => {
      const color = source.color || new THREE.Color('#777f82');
      const brightness = (color.r + color.g + color.b) / 3;
      const neutral = Math.max(color.r, color.g, color.b) - Math.min(color.r, color.g, color.b) < .12;
      return new THREE.MeshStandardMaterial({
        color,
        roughness: neutral && brightness > .4 ? .32 : .63,
        metalness: neutral && brightness > .4 ? .62 : .08,
        side: THREE.DoubleSide,
        opacity: source.opacity ?? 1,
        transparent: source.transparent || false,
      });
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(convert) : convert(mesh.material);
    mesh.castShadow = false;
    mesh.receiveShadow = false;
  });
}

function modelTransform(model) {
  // KiCad model transform: T(offset) Rz(-z) Ry(-y) Rx(-x) S * 2.54 mm.
  // The negative model rotations are distinct from positive footprint rotation.
  return new THREE.Matrix4().makeTranslation(...model.offset)
    .multiply(new THREE.Matrix4().makeRotationZ(rad(-model.rotation[2])))
    .multiply(new THREE.Matrix4().makeRotationY(rad(-model.rotation[1])))
    .multiply(new THREE.Matrix4().makeRotationX(rad(-model.rotation[0])))
    .multiply(new THREE.Matrix4().makeScale(...model.scale.map((n) => n * 2.54)));
}

function makePart(boardState, footprint) {
  const { data: board } = boardState;
  const group = new THREE.Group();
  const bottom = footprint.side === 'B.Cu';
  const surface = bottom ? -board.thickness - board.modelSurfaceOffset : board.modelSurfaceOffset;
  group.matrix.makeTranslation(footprint.x, -footprint.y, surface)
    .multiply(new THREE.Matrix4().makeRotationZ(rad(footprint.rotation)));
  if (bottom) group.matrix.multiply(new THREE.Matrix4().makeRotationX(Math.PI));
  group.matrixAutoUpdate = false;
  const part = { board: boardState, data: footprint, object: group, meshes: [], dnp: footprint.dnp, modeled: footprint.models.length > 0 };
  if (!footprint.dnp) {
    for (const model of footprint.models) {
      const placement = new THREE.Group();
      placement.matrix.copy(modelTransform(model));
      placement.matrixAutoUpdate = false;
      const object = templates.get(model.key).clone(true);
      styleModel(object);
      placement.add(object);
      group.add(placement);
    }
  } else {
    const [x0, y0, x1, y1] = footprint.bodyBounds || [-1, -1, 1, 1];
    const width = Math.max(.6, x1 - x0), height = Math.max(.6, y1 - y0);
    const geometry = new THREE.EdgesGeometry(new THREE.BoxGeometry(width, height, .3));
    const outline = new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color: '#e2ad69', transparent: true, opacity: .8 }));
    outline.position.set((x0 + x1) / 2, -(y0 + y1) / 2, .15);
    group.add(outline);
    group.visible = false;
  }
  group.traverse((mesh) => {
    if (!mesh.isMesh) return;
    mesh.userData.part = part;
    part.meshes.push(mesh);
    pickables.push(mesh);
  });
  if (group.children.length > 0) boardState.components.add(group);
  parts.push(part);
  return part;
}

async function makeBoard(board, index) {
  const group = new THREE.Group();
  const transformation = board.transform;
  group.quaternion.setFromAxisAngle(new THREE.Vector3(...transformation.rotationAxis).normalize(), rad(transformation.rotationDegrees));
  group.position.set(...transformation.translation);
  root.add(group);
  const color = index === 0 ? '#174a3e' : '#215a68';
  const shape = boardShape(board);
  const substrate = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: board.thickness, bevelEnabled: false, curveSegments: 4 }), new THREE.MeshStandardMaterial({ color, roughness: .58, metalness: .13, side: THREE.DoubleSide }));
  substrate.material.onBeforeCompile = invariantPosition;
  substrate.position.z = -board.thickness;
  substrate.userData.boardId = board.id;
  group.add(substrate);
  pickables.push(substrate);
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(substrate.geometry, 30), new THREE.LineBasicMaterial({ color: '#579383', transparent: true, opacity: .20 }));
  edges.position.z = -board.thickness;
  group.add(edges);
  const components = new THREE.Group();
  group.add(components);
  const boardState = { data: board, object: group, substrate, edges, components, color, layers: [], visible: true, baseZ: group.position.z };
  boards.set(board.id, boardState);
  for (const footprint of board.footprints) makePart(boardState, footprint);
  const surface = surfaceGeometry(shape, board);
  for (let i = 0; i < board.copper.length; i += 1) {
    const layer = board.copper[i];
    const outer = layer.layer === 'F.Cu' || layer.layer === 'B.Cu';
    // Outer copper shares the substrate cap's depth exactly; nearer components
    // still occlude it. Both cap windings point outward, including the back cap.
    const opaqueSide = outer ? THREE.FrontSide : THREE.DoubleSide;
    const material = new THREE.MeshBasicMaterial({ transparent: true, side: opaqueSide, opacity: .4, depthWrite: false,
      depthFunc: outer ? THREE.EqualDepth : THREE.LessEqualDepth });
    material.onBeforeCompile = invariantPosition;
    const mesh = new THREE.Mesh(outer ? capGeometry(substrate.geometry, board, layer.layer === 'F.Cu') : surface, material);
    if (outer) {
      mesh.position.copy(substrate.position);
      mesh.quaternion.copy(substrate.quaternion);
      mesh.scale.copy(substrate.scale);
    } else mesh.position.z = -board.thickness * i / (board.copper.length - 1);
    mesh.visible = outer;
    mesh.renderOrder = 1;
    group.add(mesh);
    const entry = { name: layer.layer, mesh, enabled: outer, opaqueSide, outer };
    boardState.layers.push(entry);
    textureTasks.push(copperTexture(layer.svg).then((texture) => { material.map = texture; material.needsUpdate = true; requestRender(); }));
  }
  return boardState;
}

function visibleInTree(object) {
  for (let current = object; current; current = current.parent) if (!current.visible) return false;
  return true;
}

function updateDisplay() {
  const xray = state.mode === 'xray';
  for (const board of boards.values()) {
    board.object.visible = board.visible;
    board.object.position.z = board.baseZ + (board.data.transform.rotationDegrees ? state.separation : 0);
    board.substrate.material.transparent = xray;
    board.substrate.material.opacity = xray ? .14 : 1;
    board.substrate.material.depthWrite = !xray;
    board.substrate.material.needsUpdate = true;
    board.edges.material.opacity = xray ? .13 : .20;
    for (const layer of board.layers) {
      layer.mesh.visible = state.copper && layer.enabled;
      layer.mesh.material.opacity = xray ? .62 : .4;
      layer.mesh.material.depthFunc = !xray && layer.outer ? THREE.EqualDepth : THREE.LessEqualDepth;
      const side = xray ? THREE.DoubleSide : layer.opaqueSide;
      if (layer.mesh.material.side !== side) {
        layer.mesh.material.side = side;
        layer.mesh.material.needsUpdate = true;
      }
    }
  }
  for (const part of parts) {
    part.object.visible = part.dnp ? state.dnp : state.bodies;
    for (const mesh of part.meshes) {
      const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const material of materials) {
        material.opacity = xray ? .23 : 1;
        material.transparent = xray;
        material.depthWrite = !xray;
      }
    }
  }
  if (highlight) highlight.visible = Boolean(state.selected && visibleInTree(state.selected.object));
  root.updateMatrixWorld(true);
  assemblyBounds.setFromObject(root);
  $('#explode').max = String(Math.max(65, Math.ceil(state.separation / 5) * 5));
  $('#explode').value = String(state.separation);
  htmlText($('#explode-value'), `${state.separation} mm`);
  $$('[data-mode]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.mode === state.mode)));
  htmlText($('#assembly-caption'), state.mode === 'exploded' ? `${state.separation} mm added separation · original board alignment` : state.mode === 'xray' ? 'Transparent substrates & bodies · inspect copper layers' : 'Current PCB source · retained component models');
  requestRender();
}

function setMode(mode) {
  state.mode = mode;
  state.separation = mode === 'exploded' ? 42 : 0;
  updateDisplay();
  setView(state.view);
}

function addCheck(parent, text, checked, onChange, className = 'checkbox-row') {
  const label = document.createElement('label');
  label.className = className;
  const input = document.createElement('input');
  input.type = 'checkbox'; input.checked = checked;
  input.addEventListener('change', () => onChange(input.checked));
  label.append(input);
  if (typeof text === 'string') label.append(document.createTextNode(text)); else label.append(text);
  parent.append(label);
  return input;
}

function populateControls() {
  for (const board of boards.values()) {
    const label = document.createElement('span'); label.className = 'board-label';
    const title = document.createElement('span'); htmlText(title, board.data.label);
    const sub = document.createElement('small');
    const [x0, y0, x1, y1] = board.data.bounds;
    htmlText(sub, `${x1 - x0} × ${y1 - y0} mm · ${board.data.copper.length} copper layers`);
    label.append(title, sub);
    board.checkbox = addCheck($('#board-controls'), label, true, (visible) => { board.visible = visible; updateDisplay(); }, 'checkbox-row board-toggle');
    board.checkbox.dataset.board = board.data.id;
    const group = document.createElement('div'); group.className = 'layer-group';
    const name = document.createElement('strong'); htmlText(name, board.data.id.replace('board-', '').replace('-draft', ''));
    group.append(name);
    for (const layer of board.layers) {
      const input = addCheck(group, layer.name, layer.enabled, (enabled) => {
        layer.enabled = enabled;
        if (enabled && layer.name.startsWith('In')) { state.mode = 'xray'; }
        updateDisplay();
      });
      input.dataset.layer = `${board.data.id}:${layer.name}`;
    }
    $('#layer-controls').append(group);
  }
}

function factRow(name, value) {
  const term = document.createElement('dt'); htmlText(term, name);
  const definition = document.createElement('dd'); htmlText(definition, value);
  $('#part-facts').append(term, definition);
}

function clearSelection() {
  state.selected = null;
  $('#details').hidden = true;
  if (highlight) { scene.remove(highlight); highlight.geometry.dispose(); highlight.material.dispose(); highlight = null; }
  requestRender();
}

function selectPart(part, focus = false) {
  clearSelection();
  state.selected = part;
  part.board.visible = true; part.board.checkbox.checked = true;
  if (part.dnp) { state.dnp = true; $('#dnp-toggle').checked = true; }
  else { state.bodies = true; $('#components-toggle').checked = true; }
  updateDisplay();
  $('#details').hidden = false;
  htmlText($('#part-board'), part.board.data.label);
  htmlText($('#part-ref'), part.data.ref);
  htmlText($('#part-value'), part.data.value);
  $('#part-facts').replaceChildren();
  factRow('MPN', part.data.mpn || 'Not recorded');
  factRow('Maker', part.data.manufacturer || 'Not recorded');
  factRow('LCSC', part.data.lcsc || 'Not recorded');
  factRow('PCB face', part.data.side === 'B.Cu' ? 'Back / B.Cu' : 'Front / F.Cu');
  factRow('Position', `${part.data.x.toFixed(2)}, ${part.data.y.toFixed(2)} mm`);
  factRow('Population', part.dnp ? 'DNP · not fitted' : 'Fitted in current source');
  $('#part-source').title = 'Browse current main; the preview snapshot is identified by its source SHA-256 in Sources & preview notes.';
  $('#part-source').href = `https://github.com/Takazudo/zudo-pd/blob/main/${part.board.data.path}`;
  htmlText($('#part-note'), part.dnp ? 'The outline marks an unpopulated footprint. It is not an installed part.' : part.modeled ? 'Retained project model with native placement. Some package geometry is illustrative; see the component evidence for its fidelity.' : 'No component body model is available for this footprint. Position and identity come from the PCB source.');
  if (part.object.children.length) {
    highlight = new THREE.BoxHelper(part.object, '#f6cb73');
    highlight.material.depthTest = false;
    highlight.material.transparent = true;
    highlight.material.opacity = .9;
    highlight.renderOrder = 5;
    scene.add(highlight);
  }
  if (innerWidth <= 760) closeMobileControls();
  if (focus) focusPart(part);
  requestRender();
}

function focusPart(part) {
  const box = new THREE.Box3().setFromObject(part.object);
  const center = box.isEmpty() ? new THREE.Vector3(part.data.x, -part.data.y, 0).applyMatrix4(part.board.object.matrixWorld) : box.getCenter(new THREE.Vector3());
  const size = box.isEmpty() ? 4 : box.getSize(new THREE.Vector3()).length();
  if (box.isEmpty()) box.setFromCenterAndSize(center, new THREE.Vector3(4, 4, .1));
  // Approach the selected component from its mounted face, including the flipped input board.
  const normal = new THREE.Vector3(0, 0, part.data.side === 'B.Cu' ? -1 : 1).transformDirection(part.board.object.matrixWorld);
  const direction = normal.clone().multiplyScalar(.9).add(new THREE.Vector3(.25, -.35, 0)).normalize();
  let distance = Math.max(24, size * 2.5);
  const target = center.clone();
  if (innerWidth <= 760) {
    const right = new THREE.Vector3().crossVectors(camera.up, direction).normalize();
    const up = new THREE.Vector3().crossVectors(direction, right).normalize();
    // Fit the actual part to the clear area between the header and detail card.
    for (let attempt = 0; attempt < 30; attempt += 1) {
      target.copy(center).addScaledVector(up, -distance * Math.tan(rad(camera.fov / 2)) * .4);
      const bounds = projectedBounds(box, target.clone().addScaledVector(direction, distance), target);
      if (bounds.left >= -.8 && bounds.right <= .8 && bounds.bottom >= .16 && bounds.top <= .64) break;
      distance *= 1.1;
    }
  }
  const position = target.clone().addScaledVector(direction, distance);
  // An inward-facing part can be hidden by the mating PCB. Add only the
  // separation needed to put that PCB outside the camera-to-part segment.
  const input = [...boards.values()].find((board) => board.data.transform.rotationDegrees);
  const base = [...boards.values()].find((board) => !board.data.transform.rotationDegrees);
  let extra = 0;
  if (input.visible && base.visible) {
    if (part.board === input && normal.z < 0) {
      const obstruction = new THREE.Box3().setFromObject(base.object);
      extra = Math.max(0, obstruction.max.z + 6 - Math.min(position.z, box.min.z));
    } else if (part.board === base && normal.z > 0) {
      const obstruction = new THREE.Box3().setFromObject(input.object);
      extra = Math.max(0, Math.max(position.z, box.max.z) + 6 - obstruction.min.z);
    }
  }
  if (extra > .01) {
    const previous = state.separation;
    state.separation = Math.ceil(previous + extra);
    state.mode = 'exploded';
    updateDisplay();
    if (part.board === input) {
      position.z += state.separation - previous;
      target.z += state.separation - previous;
    }
  }
  moveCamera(position, target);
  $$('[data-view]').forEach((button) => button.setAttribute('aria-pressed', 'false'));
}

function searchParts() {
  const query = $('#part-search').value.trim().toLowerCase();
  $('#search-results').replaceChildren();
  if (!query) return;
  const rank = (part) => {
    const ref = part.data.ref.toLowerCase();
    const identities = [part.data.mpn, part.data.lcsc].map((value) => (value || '').toLowerCase());
    if (ref === query) return 0;
    if (identities.includes(query)) return 1;
    if (ref.startsWith(query)) return 2;
    if (identities.some((value) => value.startsWith(query))) return 3;
    return 4;
  };
  const results = parts.filter((part) => `${part.board.data.label} ${part.data.ref} ${part.data.value} ${part.data.mpn} ${part.data.lcsc}`.toLowerCase().includes(query))
    .sort((a, b) => rank(a) - rank(b));
  for (const part of results.slice(0, 30)) {
    const button = document.createElement('button'); button.type = 'button';
    button.dataset.part = `${part.board.data.id}:${part.data.ref}`;
    const reference = document.createElement('strong'); htmlText(reference, part.data.ref);
    const value = document.createElement('span'); htmlText(value, part.data.value);
    const board = document.createElement('small'); htmlText(board, part.board.data.id.replace('board-', '').replace('-draft', '').toUpperCase());
    button.append(reference, value, board);
    button.addEventListener('click', () => selectPart(part, true));
    $('#search-results').append(button);
  }
  if (!results.length || results.length > 30) {
    const message = document.createElement('div'); message.className = 'empty-result';
    htmlText(message, results.length ? `${results.length} matches · refine your search` : 'No matching component');
    $('#search-results').append(message);
  }
}

function pick(event) {
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const objects = pickables.filter(visibleInTree);
  const hits = raycaster.intersectObjects(objects, false);
  // An opaque board blocks picking components on the far side.
  const hit = state.mode === 'xray' ? hits.find((item) => item.object.userData.part) : hits[0];
  return hit?.object.userData.part || null;
}

function closeMobileControls() {
  $('#controls').classList.remove('mobile-open');
  $('#controls-toggle').setAttribute('aria-expanded', 'false');
}

function wireEvents() {
  $$('[data-mode]').forEach((button) => button.addEventListener('click', () => setMode(button.dataset.mode)));
  $$('[data-view]').forEach((button) => button.addEventListener('click', () => setView(button.dataset.view)));
  $('#explode').addEventListener('input', (event) => {
    state.separation = Number(event.target.value);
    state.mode = state.separation ? 'exploded' : 'assembled';
    updateDisplay();
  });
  for (const [id, key] of [['components-toggle', 'bodies'], ['copper-toggle', 'copper'], ['dnp-toggle', 'dnp']]) {
    $(`#${id}`).addEventListener('change', (event) => { state[key] = event.target.checked; updateDisplay(); });
  }
  $('#grid-toggle').addEventListener('change', (event) => { grid.visible = event.target.checked; requestRender(); });
  $('#part-search').addEventListener('input', searchParts);
  $('#part-search').addEventListener('keydown', (event) => { if (event.key === 'Escape') { $('#part-search').value = ''; searchParts(); } });
  $('#close-details').addEventListener('click', clearSelection);
  $('#focus-part').addEventListener('click', () => state.selected && focusPart(state.selected));
  $('#controls-toggle').addEventListener('click', () => {
    const open = $('#controls').classList.toggle('mobile-open');
    $('#controls-toggle').setAttribute('aria-expanded', String(open));
  });
  $('#about-open').addEventListener('click', () => $('#about').showModal());
  $('#about-close').addEventListener('click', () => $('#about').close());
  $('#about').addEventListener('click', (event) => { if (event.target === $('#about')) { const r = $('#about').getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) $('#about').close(); } });
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && !$('#about').open) { clearSelection(); closeMobileControls(); } });
  let down = null;
  renderer.domElement.addEventListener('pointerdown', (event) => { down = { x: event.clientX, y: event.clientY, button: event.button }; viewTween = null; });
  renderer.domElement.addEventListener('pointerup', (event) => {
    if (down && down.button === 0 && Math.hypot(event.clientX - down.x, event.clientY - down.y) < 4) {
      const part = pick(event);
      if (part) selectPart(part); else clearSelection();
    }
    down = null;
  });
  renderer.domElement.addEventListener('pointermove', (event) => {
    if (event.buttons || event.pointerType === 'touch' || !ready) { $('#hover-label').hidden = true; return; }
    const part = pick(event);
    $('#hover-label').hidden = !part;
    renderer.domElement.style.cursor = part ? 'pointer' : 'grab';
    if (part) { htmlText($('#hover-label'), `${part.data.ref} · ${part.data.value}`); $('#hover-label').style.left = `${Math.min(innerWidth - 220, event.clientX + 14)}px`; $('#hover-label').style.top = `${event.clientY + 15}px`; }
  });
  renderer.domElement.addEventListener('pointerleave', () => { $('#hover-label').hidden = true; });
  renderer.domElement.addEventListener('webglcontextlost', (event) => {
    event.preventDefault(); htmlText($('#status-text'), '3D context lost · reload this page');
  });
  addEventListener('resize', () => { resize(); setView(state.view, false); });
  addEventListener('pagehide', (event) => {
    // A back/forward-cache entry resumes this same document and its controls.
    if (event.persisted) return;
    if (animationFrame) cancelAnimationFrame(animationFrame);
    controls.dispose(); renderer.dispose();
  });
  addEventListener('pageshow', (event) => { if (event.persisted) { resize(); requestRender(); } });
}

function populateInformation() {
  htmlText($('#product-title'), variant.title);
  htmlText($('#product-subtitle'), variant.id === 'pd15' ? '15 V USB-C input / P15 r1 + Board B' : '20 V USB-C input / Board P r3 + B20');
  htmlText($('#assembly-title'), variant.id === 'pd15' ? 'P15 r1 + Board B' : 'Board P r3 + B20');
  $$('a[data-variant]').forEach((link) => { if (link.dataset.variant === variant.id) link.setAttribute('aria-current', 'page'); });
  const fitted = parts.filter((part) => !part.dnp && part.modeled);
  htmlText($('#stat-parts'), fitted.length);
  htmlText($('#stat-layers'), DATA.boards[0].copper.length);
  htmlText($('#dnp-count'), parts.filter((part) => part.dnp).length);
  for (const board of DATA.boards) {
    const row = document.createElement('div'); row.className = 'source-row';
    const link = document.createElement('a'); link.href = `https://github.com/Takazudo/zudo-pd/blob/main/${board.path}`; link.target = '_blank'; link.rel = 'noopener noreferrer'; htmlText(link, `${board.path} (current main)`);
    const hash = document.createElement('code'); htmlText(hash, `SHA-256 ${board.sha256}`);
    row.append(link, hash); $('#source-list').append(row);
  }
}

async function init() {
  scene = new THREE.Scene();
  scene.background = new THREE.Color('#0b1219');
  // Three calls this after updating camera matrices and before culling/rendering.
  scene.onBeforeRender = updateCameraClipping;
  camera = new THREE.PerspectiveCamera(37, innerWidth / innerHeight, .1, 1800);
  camera.up.set(0, 1, 0);
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  $('#viewport').append(renderer.domElement);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true; controls.dampingFactor = .12;
  controls.minDistance = 8; controls.maxDistance = 580;
  controls.zoomToCursor = true; controls.screenSpacePanning = true;
  controls.addEventListener('change', requestRender);
  controls.addEventListener('start', () => { viewTween = null; });
  scene.add(new THREE.HemisphereLight('#c4e4ee', '#4c4a35', 2.5));
  for (const [color, intensity, position] of [['#fff0d8', 3.2, [25, 50, 150]], ['#bddeee', 2.8, [-100, -60, 70]], ['#fff0d5', 2.6, [70, -30, -100]]]) {
    const light = new THREE.DirectionalLight(color, intensity); light.position.set(...position); scene.add(light);
  }
  grid = new THREE.GridHelper(360, 36, '#354e54', '#1c3037');
  grid.rotation.x = Math.PI / 2; grid.position.z = -25;
  grid.material.transparent = true; grid.material.opacity = .35;
  scene.add(grid, root);
  resize(); setView('overview', false);
  const loader = new VRMLLoader();
  const entries = Object.entries(DATA.models);
  for (let i = 0; i < entries.length; i += 1) {
    const [key, model] = entries[i];
    templates.set(key, loader.parse(model.source, ''));
    if (i % 6 === 0) { htmlText($('#loading-message'), `Preparing component models · ${i + 1} / ${entries.length}`); await nextPaint(); }
  }
  for (let i = 0; i < DATA.boards.length; i += 1) {
    htmlText($('#loading-message'), `Building ${DATA.boards[i].label}…`);
    await nextPaint(); await makeBoard(DATA.boards[i], i);
  }
  await Promise.all(textureTasks);
  populateControls(); populateInformation(); wireEvents(); updateDisplay();
  ready = true;
  setView('overview', false);
  htmlText($('#status-text'), 'Source-derived assembly · offline ready');
  $('#loading').hidden = true;
  window.__preview = {
    ready: true,
    snapshot: () => ({ bodies: state.bodies, copper: state.copper, dnp: state.dnp, visibleBodies: parts.filter((p) => !p.dnp && p.modeled && visibleInTree(p.object)).length, visibleDnp: parts.filter((p) => p.dnp && visibleInTree(p.object)).length, camera: { position: camera.position.toArray(), target: controls.target.toArray() }, variant: variant.id, mode: state.mode, separation: state.separation, view: state.view, renderedFrames, selected: state.selected ? `${state.selected.board.data.id}:${state.selected.data.ref}` : null, parts: parts.filter((part) => !part.dnp && part.modeled).length, bottomParts: parts.filter((part) => !part.dnp && part.modeled && part.data.side === 'B.Cu').length, boards: [...boards.values()].map((b) => ({ id: b.data.id, visible: b.object.visible, z: b.object.position.z, layers: b.layers.map((l) => ({ name: l.name, visible: l.mesh.visible })) })) }),
    screenBounds: () => {
      let box = state.selected ? new THREE.Box3().setFromObject(state.selected.object) : new THREE.Box3().setFromObject(root);
      if (box.isEmpty() && state.selected) {
        const p = state.selected;
        box.setFromCenterAndSize(new THREE.Vector3(p.data.x, -p.data.y, 0).applyMatrix4(p.board.object.matrixWorld), new THREE.Vector3(4, 4, .1));
      }
      return projectedBounds(box, camera.position, controls.target);
    },
    partBounds: () => parts.filter((part) => !part.dnp && part.modeled).map((part) => {
      root.updateMatrixWorld(true);
      const local = new THREE.Box3().setFromObject(part.object).applyMatrix4(part.board.object.matrixWorld.clone().invert());
      return { board: part.board.data.id, ref: part.data.ref, actual: [...local.min.toArray(), ...local.max.toArray()], expected: part.data.nativeBounds };
    }),
    projectPart: (boardId, reference) => {
      const part = parts.find((p) => p.board.data.id === boardId && p.data.ref === reference);
      if (!part) return null;
      root.updateMatrixWorld(true); camera.updateMatrixWorld();
      const center = new THREE.Box3().setFromObject(part.object).getCenter(new THREE.Vector3()).project(camera);
      return { x: (center.x + 1) * innerWidth / 2, y: (1 - center.y) * innerHeight / 2 };
    },
  };
  requestRender();
}

init().catch((error) => {
  console.error(error);
  $('#loading .loader').hidden = true;
  htmlText($('#loading strong'), 'The 3D preview could not start');
  htmlText($('#loading-message'), `${error.message} Enable WebGL and reload this page.`);
  htmlText($('#status-text'), 'Preview unavailable');
  window.__preview = { ready: false, error: String(error) };
});
