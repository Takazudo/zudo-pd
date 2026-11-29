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
const COOLER = DATA.accessories || null;
const INSTALLED = Boolean(COOLER);
const PD20_COOLER = COOLER?.product === 'PD20';
const state = { mode: 'assembled', separation: 0, view: 'overview', bodies: true, copper: true, dnp: false, selected: null,
  plate: 'opaque', hardware: true, legs: true, labels: true };
const boards = new Map();
const parts = [];
const pickables = [];
const accessories = [];
const coolerLabels = [];
const templates = new Map();
const textureTasks = [];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
let renderer, scene, camera, controls, grid, highlight, animationFrame = 0, settleFrames = 0;
let viewTween = null, ready = false, renderedFrames = 0;
// root: presentation only (centring; PD15 adds a pure Rz(180) so +Y stays the PCB
// drawing's top edge). assembly: the one installed transform for PD15, Rx(180)
// then +seat Z. Every board and accessory keeps native Board B coordinates inside.
const root = new THREE.Group();
const assembly = new THREE.Group();
root.add(assembly);
let coolerGroup = null;
if (INSTALLED) {
  // Centre on the conversion board's own bounds (PD15 Board B 110 x 85, PD20 B20 110 x 95).
  const [bx0, by0, bx1, by1] = DATA.boards.find((board) => board.id === variant.conversionBoardId).bounds;
  root.rotation.z = Math.PI;
  root.position.set((bx0 + bx1) / 2, (by0 + by1) / 2, -11);
  assembly.rotation.x = rad(COOLER.installed.rotationXDegrees);
  assembly.position.z = COOLER.installed.translationZ;
} else {
  root.position.set(-55, 42.5, 0);
}
const separationSign = INSTALLED ? -1 : 1;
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
  updateLabels();
  renderedFrames += 1;
  if (moving) settleFrames = 3;
  if (moving || settleFrames-- > 0) requestRender();
}

function resize() {
  // Only the drawing buffer and aspect follow the window; the user's camera stays put.
  const { width, height } = $('#viewport').getBoundingClientRect();
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  requestRender();
}

function viewCenter() {
  // Shift the subject into the clear area next to the desktop control panel.
  const shift = innerWidth > 760 ? -13 : 0;
  return new THREE.Vector3(shift, -2, 3 + separationSign * state.separation * .35);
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
  // Installed PD15: the component (front) face points down and the rear plate up.
  const facing = INSTALLED ? -1 : 1;
  const presets = {
    overview: new THREE.Vector3(85, -115, 158),
    front: new THREE.Vector3(0, -.001, 205 * facing),
    back: new THREE.Vector3(0, -.001, -205 * facing),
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
  updateViewNote();
}

function viewNote() {
  if (state.view === 'front') {
    return INSTALLED ? 'Front view from below · PCB front drawing orientation, not mirrored (X right, Y down)'
      : 'Component view · PCB front drawing orientation, not mirrored (X right, Y down)';
  }
  if (state.view === 'back') {
    return `${INSTALLED ? 'Rear view from above' : 'Back view'} · mirrored in X relative to the PCB front drawing (shown x = 110 − X)`;
  }
  return INSTALLED ? 'Installed orientation · component face down, rear cooling plate up, 18 mm legs'
    : 'Component face up · PCB front drawing orientation';
}

function updateViewNote() { htmlText($('#view-note'), viewNote()); }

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
      const material = new THREE.MeshStandardMaterial({
        color,
        roughness: neutral && brightness > .4 ? .32 : .63,
        metalness: neutral && brightness > .4 ? .62 : .08,
        side: THREE.DoubleSide,
        opacity: source.opacity ?? 1,
        transparent: source.transparent || false,
      });
      // X-ray must return each retained WRL material to its own appearance.
      material.userData.base = { opacity: material.opacity, transparent: material.transparent, depthWrite: material.depthWrite };
      return material;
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
  assembly.add(group);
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

// PD15-Cooler-A1 mechanical accessories. They live in native Board B
// coordinates beside, not inside, the electrical component population.
const EXPLODE = { pad: -.12, stop: -.2, plate: -.35, rearWasher: -.45, nut: -.55, screwHead: .3, screwShaft: .3, frontWasher: .18, leg: 0,
  washer: -.45, cornerScrewHead: -.6, cornerScrewShaft: -.6 };
const accessoryMaterials = {};
let plateItem = null;

function decodeMesh(mesh) {
  const bytes = (text) => Uint8Array.from(atob(text), (character) => character.charCodeAt(0));
  const positions = new Float32Array(bytes(mesh.positions).buffer);
  const indexBytes = bytes(mesh.indices).buffer;
  const indices = mesh.indexType === 'uint16' ? new Uint16Array(indexBytes) : new Uint32Array(indexBytes);
  if (positions.length !== mesh.vertexCount * 3 || indices.length !== mesh.triangleCount * 3) {
    throw new Error('Embedded cooling plate mesh is inconsistent.');
  }
  const indexed = new THREE.BufferGeometry();
  indexed.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  indexed.setIndex(new THREE.BufferAttribute(indices, 1));
  // Flat facet normals keep machined edges crisp.
  const geometry = indexed.toNonIndexed();
  geometry.computeVertexNormals();
  indexed.dispose();
  return geometry;
}

function lathe(profile, segments = 40) {
  // Profile is [radius, nativeZ]; Lathe revolves about Y, rotated onto native Z.
  return new THREE.LatheGeometry(profile.map(([r, z]) => new THREE.Vector2(r, z)), segments).rotateX(Math.PI / 2);
}

function ring(inner, outer, [z0, z1]) {
  return lathe([[inner, z0], [outer, z0], [outer, z1], [inner, z1], [inner, z0]]);
}

function roundedRect(width, height, radius) {
  const shape = new THREE.Shape();
  const x = -width / 2, y = -height / 2;
  shape.moveTo(x + radius, y);
  shape.lineTo(x + width - radius, y); shape.quadraticCurveTo(x + width, y, x + width, y + radius);
  shape.lineTo(x + width, y + height - radius); shape.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  shape.lineTo(x + radius, y + height); shape.quadraticCurveTo(x, y + height, x, y + height - radius);
  shape.lineTo(x, y + radius); shape.quadraticCurveTo(x, y, x + radius, y);
  return shape;
}

function addAccessory(kind, id, label, geometry, material, position = [0, 0, 0]) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(...position);
  const item = { kind, id, label, object: mesh, material, base: mesh.position.clone(), explode: EXPLODE[kind] };
  mesh.userData.accessory = item;
  coolerGroup.add(mesh);
  accessories.push(item);
  return item;
}

// PD20-Cooler-A1: the plate is clamped at the four shared B20 corner supports H4-H7. Each corner
// stacks PEEK stop, plate, metal washer and a metal M3 screw whose shank threads into the printed support.
function makePd20Cooler() {
  coolerGroup = new THREE.Group();
  coolerGroup.name = 'pd20-cooler-a1';
  assembly.add(coolerGroup);
  const z = COOLER.nativeZ;
  const hw = COOLER.hardware;
  const standard = (color, roughness, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness, side: THREE.DoubleSide });
  Object.assign(accessoryMaterials, {
    plate: standard('#2b2f35', .42, .55), pad: standard('#c4928c', .92), peek: standard('#cdb68c', .55), leg: standard('#5a666e', .8),
    steel: standard('#a9b1b8', .35, .8),
  });
  plateItem = addAccessory('plate', 'plate', `Aluminium cooling plate · ${COOLER.revision}`, decodeMesh(COOLER.plate.mesh),
    accessoryMaterials.plate, COOLER.plate.nativeTranslation);
  for (const pad of COOLER.pads) {
    const [width, height] = pad.size;
    addAccessory('pad', pad.id, `${pad.id} thermal pad · ${pad.device} · ${width} × ${height} mm`,
      new THREE.BoxGeometry(width, height, z.pad[1] - z.pad[0]), accessoryMaterials.pad,
      [pad.center[0], -pad.center[1], (z.pad[0] + z.pad[1]) / 2]);
  }
  for (const mount of COOLER.mounts) {
    const at = [mount.x, -mount.y, 0];
    addAccessory('stop', mount.ref, `${mount.ref} · compression stop ${hw.stop.part}`, ring(hw.stop.bore / 2, hw.stop.od / 2, z.stop), accessoryMaterials.peek, at);
    addAccessory('washer', mount.ref, `${mount.ref} · M3 washer`, ring(hw.washer.bore / 2, hw.washer.od / 2, z.washer), accessoryMaterials.steel, at);
    addAccessory('cornerScrewHead', mount.ref, `${mount.ref} · M3 support screw head · ${hw.screw.part}`,
      lathe([[0, z.screw_head[0]], [hw.screw.headDiameter / 2, z.screw_head[0]], [hw.screw.headDiameter / 2, z.screw_head[1]], [0, z.screw_head[1]]]), accessoryMaterials.steel, at);
    addAccessory('cornerScrewShaft', mount.ref, `${mount.ref} · M3 support screw shank · ${hw.screw.length} mm`,
      lathe([[0, z.screw_shaft[0]], [hw.screw.shankDiameter / 2, z.screw_shaft[0]], [hw.screw.shankDiameter / 2, z.screw_shaft[1]], [0, z.screw_shaft[1]]], 24), accessoryMaterials.steel, at);
  }
  makeLegs(z, `PD20 corner support (${COOLER.legs.boreDepth} mm blind M3 bore)`);
  for (const mount of COOLER.mounts) makeLabel(mount.ref, mount.ref, 'mount', mount);
  for (const pad of COOLER.pads) makeLabel(`${pad.id} · ${pad.device}`, pad.id, 'pad', { x: pad.center[0], y: pad.center[1] });
}

function makeLegs(z, noun) {
  const legs = COOLER.legs;
  for (const leg of legs.positions) {
    const [width, depth, thickness] = legs.base;
    // Native front side: the base meets the floor at the seat height, the pole meets the board front.
    const base = new THREE.ExtrudeGeometry(roundedRect(width, depth, legs.baseCornerRadius), { depth: thickness, bevelEnabled: false, curveSegments: 6 });
    base.translate(0, 0, z.leg[1] - thickness);
    const pole = lathe([[0, z.leg[0]], [legs.poleDiameter / 2, z.leg[0]], [legs.poleDiameter / 2, z.leg[1] - thickness], [0, z.leg[1] - thickness]], 32);
    const geometry = new THREE.BufferGeometry();
    const merged = [base, pole].map((part) => (part.index ? part.toNonIndexed() : part));
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(merged.flatMap((g) => [...g.attributes.position.array]), 3));
    geometry.setAttribute('normal', new THREE.Float32BufferAttribute(merged.flatMap((g) => [...g.attributes.normal.array]), 3));
    addAccessory('leg', leg.ref, `${leg.ref} · ${noun} · ${legs.seatHeight} mm seat`, geometry, accessoryMaterials.leg, [leg.x, -leg.y, 0]);
  }
}

function makeCooler() {
  if (PD20_COOLER) { makePd20Cooler(); return; }
  coolerGroup = new THREE.Group();
  coolerGroup.name = 'pd15-cooler-a1';
  assembly.add(coolerGroup);
  const z = COOLER.nativeZ;
  const hw = COOLER.hardware;
  const standard = (color, roughness, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness, side: THREE.DoubleSide });
  Object.assign(accessoryMaterials, {
    plate: standard('#2b2f35', .42, .55), pad: standard('#c4928c', .92), peek: standard('#cdb68c', .55), leg: standard('#5a666e', .8),
  });
  plateItem = addAccessory('plate', 'plate', `Aluminium cooling plate · ${COOLER.revision}`, decodeMesh(COOLER.plate.mesh),
    accessoryMaterials.plate, COOLER.plate.nativeTranslation);
  for (const pad of COOLER.pads) {
    const [width, height] = pad.size;
    addAccessory('pad', pad.id, `${pad.id} thermal pad · ${pad.device} · ${width} × ${height} mm`,
      new THREE.BoxGeometry(width, height, z.pad[1] - z.pad[0]), accessoryMaterials.pad,
      [pad.center[0], -pad.center[1], (z.pad[0] + z.pad[1]) / 2]);
  }
  const nutShape = new THREE.Shape();
  const nutRadius = hw.nut.acrossFlats / Math.sqrt(3);
  for (let i = 0; i < 6; i += 1) {
    const angle = Math.PI / 6 + i * Math.PI / 3;
    nutShape[i ? 'lineTo' : 'moveTo'](Math.cos(angle) * nutRadius, Math.sin(angle) * nutRadius);
  }
  nutShape.closePath();
  nutShape.holes.push(new THREE.Path().absarc(0, 0, hw.nut.bore / 2, 0, Math.PI * 2, true));
  for (const mount of COOLER.mounts) {
    const at = [mount.x, -mount.y, 0];
    const peek = accessoryMaterials.peek;
    addAccessory('screwHead', mount.ref, `${mount.ref} · M2 PEEK screw head · ${hw.screw.part}`,
      lathe([[0, z.screw_head[0]], [hw.screw.headDiameter / 2, z.screw_head[0]], [hw.screw.headDiameter / 2, z.screw_head[1]], [0, z.screw_head[1]]]), peek, at);
    addAccessory('screwShaft', mount.ref, `${mount.ref} · M2 PEEK screw shank · ${hw.screw.length} mm`,
      lathe([[0, z.screw_shaft[0]], [hw.screw.shankDiameter / 2, z.screw_shaft[0]], [hw.screw.shankDiameter / 2, z.screw_shaft[1]], [0, z.screw_shaft[1]]], 24), peek, at);
    addAccessory('frontWasher', mount.ref, `${mount.ref} · front washer ${hw.frontWasher.part}`,
      ring(hw.frontWasher.bore / 2, hw.frontWasher.od / 2, z.front_washer), peek, at);
    const [flange0, flange1] = z.stop_flange, [, pilot1] = z.stop_pilot;
    addAccessory('stop', mount.ref, `${mount.ref} · compression stop ${hw.stop.part}`,
      lathe([[hw.stop.bore / 2, flange0], [hw.stop.flangeOd / 2, flange0], [hw.stop.flangeOd / 2, flange1], [hw.stop.pilotOd / 2, flange1],
        [hw.stop.pilotOd / 2, pilot1], [hw.stop.bore / 2, pilot1], [hw.stop.bore / 2, flange0]]), peek, at);
    addAccessory('rearWasher', mount.ref, `${mount.ref} · rear washer ${hw.rearWasher.part}`,
      ring(hw.rearWasher.bore / 2, hw.rearWasher.od / 2, z.rear_washer), peek, at);
    const nut = new THREE.ExtrudeGeometry(nutShape, { depth: z.nut[1] - z.nut[0], bevelEnabled: false, curveSegments: 16 });
    nut.translate(0, 0, z.nut[0]);
    addAccessory('nut', mount.ref, `${mount.ref} · M2 PEEK nut ${hw.nut.part}`, nut, peek, at);
  }
  makeLegs(z, 'adhesive leg');
  for (const mount of COOLER.mounts) makeLabel(mount.ref, mount.ref, 'mount', mount);
  for (const pad of COOLER.pads) makeLabel(`${pad.id} · ${pad.device}`, pad.id, 'pad', { x: pad.center[0], y: pad.center[1] });
}

function makeLabel(text, id, kind, at) {
  const element = document.createElement('span');
  element.className = `cooler-label ${kind}`;
  element.dataset.label = id;
  htmlText(element, text);
  $('#cooler-labels').append(element);
  coolerLabels.push({ id, text, kind, at, element });
}

function accessoryOffset(kind) { return EXPLODE[kind] * state.separation; }

function updateAccessories() {
  if (!coolerGroup) return;
  for (const item of accessories) {
    item.object.position.z = item.base.z + item.explode * state.separation;
    item.object.visible = item.kind === 'plate' ? state.plate !== 'hidden' : item.kind === 'leg' ? state.legs : state.hardware;
  }
  // X-ray also looks through the plate (unless hidden); the chosen plate mode is kept for later.
  const transparent = state.plate === 'transparent' || state.mode === 'xray';
  setTransparency(plateItem.material, transparent, transparent ? .3 : 1, !transparent);
  // The plate's contact face is coplanar with the pad tops; cull it while translucent so it cannot z-fight them.
  const side = transparent ? THREE.FrontSide : THREE.DoubleSide;
  if (plateItem.material.side !== side) { plateItem.material.side = side; plateItem.material.needsUpdate = true; }
  $$('[data-plate]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.plate === state.plate)));
}

const labelPoint = new THREE.Vector3();
function updateLabels() {
  if (!coolerLabels.length) return;
  const rect = renderer.domElement.getBoundingClientRect();
  // Anchor on the face the camera looks at: screw heads/pads from the front, nuts/plate from the rear.
  const fromFront = labelPoint.copy(camera.position).applyMatrix4(assembly.matrixWorld.clone().invert()).z > -0.8;
  const z = COOLER.nativeZ;
  for (const label of coolerLabels) {
    let height;
    if (label.kind === 'mount' && PD20_COOLER) height = fromFront ? 0 : z.screw_head[0] + accessoryOffset('cornerScrewHead');
    else if (label.kind === 'mount') height = fromFront ? z.screw_head[1] + accessoryOffset('screwHead') : z.nut[0] + accessoryOffset('nut');
    else height = fromFront || state.plate === 'hidden' ? (z.pad[0] + z.pad[1]) / 2 + accessoryOffset('pad') : z.plate[0] + accessoryOffset('plate');
    labelPoint.set(label.at.x, -label.at.y, height).applyMatrix4(assembly.matrixWorld).project(camera);
    const hidden = !state.labels || labelPoint.z < -1 || labelPoint.z > 1;
    label.element.hidden = hidden;
    if (!hidden) {
      label.element.style.left = `${(labelPoint.x + 1) / 2 * rect.width}px`;
      label.element.style.top = `${(1 - labelPoint.y) / 2 * rect.height}px`;
    }
  }
}

function populatePd20CoolerControls() {
  const hw = COOLER.hardware;
  htmlText($('#cooler-revision'), COOLER.revision);
  htmlText($('#legs-toggle-text'), 'Corner supports');
  htmlText($('#labels-toggle-text'), `${COOLER.mounts.map((mount) => mount.ref).join('/')} and pad labels`);
  htmlText($('#accessory-about'), `${COOLER.revision} plate, pads, PEEK stops, M3 support screws, washers and printed corner supports are nominal, simplified mechanical solids from the canonical PD20 contract. They are not electrical components and do not prove fit, insulation, retention or thermal performance. Pads are drawn at the corner stop gap without simulated compression or PCB bow.`);
  const count = COOLER.mounts.length;
  const refs = COOLER.mounts.map((mount) => mount.ref).join('/');
  const rows = [
    ['plate', 'Aluminium plate', 1, `6061-T6, black anodized, floating · ${COOLER.plate.thickness} mm`],
    ['pad', `Thermal pads ${COOLER.pads.map((pad) => pad.id).join('/')}`, COOLER.pads.length,
      `${COOLER.pads.map((pad) => `${pad.id}→${pad.device}`).join(', ')} · ${COOLER.padNote} U2 has no pad.`],
    ['screw', 'M3 support screws (metal)', count, `${hw.screw.part} · head Ø${hw.screw.headDiameter} × ${hw.screw.headHeight}, shank Ø${hw.screw.shankDiameter} × ${hw.screw.length}`],
    ['washer', 'M3 washers (metal)', count, `Ø${hw.washer.od} / Ø${hw.washer.bore} × ${hw.washer.thickness} on the plate`],
    ['stop', `Compression stops ${hw.stop.part}`, count, `PEEK Ø${hw.stop.od} / Ø${hw.stop.bore} × ${hw.stop.height} on the B20 rear`],
    ['leg', `PD20 corner supports ${refs}`, COOLER.legs.positions.length,
      `${COOLER.legs.base[0]} × ${COOLER.legs.base[1]} × ${COOLER.legs.base[2]} base, Ø${COOLER.legs.poleDiameter} pole, ${COOLER.legs.seatHeight} mm seat, ${COOLER.legs.boreDepth} mm blind M3 bore`],
  ];
  for (const [kind, title, quantity, detail] of rows) {
    const item = document.createElement('li'); item.dataset.accessory = kind; item.dataset.count = String(quantity);
    const name = document.createElement('span'); htmlText(name, `${title} × ${quantity}`);
    const small = document.createElement('small'); htmlText(small, detail);
    item.append(name, small); $('#accessory-list').append(item);
  }
  htmlText($('#accessory-note'), `Mechanical accessories at the shared corner supports ${refs}, not fitted electrical parts. No new B20 hole: each support screw also clamps the plate. ${COOLER.status}`);
  htmlText($('#panel-foot-extra'), 'Installed: component face down on 18 mm corner supports · rear plate up');
}

function populateCoolerControls() {
  if (!COOLER) return;
  $('#cooler-section').hidden = false;
  if (PD20_COOLER) { populatePd20CoolerControls(); return; }
  const hw = COOLER.hardware;
  const count = COOLER.mounts.length;
  const rows = [
    ['plate', 'Aluminium plate', 1, `6061-T6, black anodized, floating · ${COOLER.plate.thickness} mm`],
    ['pad', `Thermal pads ${COOLER.pads.map((pad) => pad.id).join('/')}`, COOLER.pads.length,
      `${COOLER.pads.map((pad) => `${pad.id}→${pad.device}`).join(', ')} · ${COOLER.padNote} U3 has no pad.`],
    ['screw', 'M2 PEEK screws', count, `${hw.screw.part} · head Ø${hw.screw.headDiameter} × ${hw.screw.headHeight}, shank Ø${hw.screw.shankDiameter} × ${hw.screw.length}`],
    ['frontWasher', `Front washers ${hw.frontWasher.part}`, count, `Ø${hw.frontWasher.od} / Ø${hw.frontWasher.bore} × ${hw.frontWasher.thickness}`],
    ['stop', `Compression stops ${hw.stop.part}`, count, `Flange Ø${hw.stop.flangeOd} × ${hw.stop.height}, pilot Ø${hw.stop.pilotOd} × ${hw.stop.pilotLength} in the PCB hole`],
    ['rearWasher', 'Rear washers', count, `${hw.rearWasher.part} · Ø${hw.rearWasher.od} / Ø${hw.rearWasher.bore} × ${hw.rearWasher.thickness}`],
    ['nut', 'M2 PEEK nuts', count, `${hw.nut.part} · AF${hw.nut.acrossFlats} × ${hw.nut.height}`],
    ['leg', `Adhesive legs ${COOLER.legs.positions.map((leg) => leg.ref).join('/')}`, COOLER.legs.positions.length,
      `${COOLER.legs.base[0]} × ${COOLER.legs.base[1]} × ${COOLER.legs.base[2]} base, Ø${COOLER.legs.poleDiameter} pole, ${COOLER.legs.seatHeight} mm seat`],
  ];
  for (const [kind, title, quantity, detail] of rows) {
    const item = document.createElement('li'); item.dataset.accessory = kind; item.dataset.count = String(quantity);
    const name = document.createElement('span'); htmlText(name, `${title} × ${quantity}`);
    const small = document.createElement('small'); htmlText(small, detail);
    item.append(name, small); $('#accessory-list').append(item);
  }
  htmlText($('#accessory-note'), `Mechanical accessories at H8–H11, not fitted electrical parts. ${COOLER.status} Temporary alignment gauges (PD15-AG-A1) are removed before installation and are not shown.`);
  htmlText($('#panel-foot-extra'), 'Installed: component face down on 18 mm legs · rear plate up');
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
    setTransparency(board.substrate.material, xray, xray ? .14 : 1, !xray);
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
        const base = material.userData.base;
        if (xray) setTransparency(material, true, Math.min(base.opacity, .23), false);
        else setTransparency(material, base.transparent, base.opacity, base.depthWrite);
      }
    }
  }
  updateAccessories();
  if (highlight) highlight.visible = Boolean(state.selected && visibleInTree(state.selected.object));
  root.updateMatrixWorld(true);
  assemblyBounds.setFromObject(root);
  $('#explode').max = String(Math.max(65, Math.ceil(state.separation / 5) * 5));
  $('#explode').value = String(state.separation);
  htmlText($('#explode-value'), `${state.separation} mm`);
  $$('[data-mode]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.mode === state.mode)));
  if (INSTALLED) {
    const floor = root.localToWorld(new THREE.Vector3(0, 0, 0)).z;
    grid.position.z = Math.min(floor, assemblyBounds.min.z);
  }
  htmlText($('#assembly-caption'), state.mode === 'exploded' ? `${state.separation} mm added separation · original board alignment` : state.mode === 'xray' ? 'Transparent substrates & bodies · inspect copper layers' : 'Current PCB source · retained component models');
  requestRender();
}

function setTransparency(material, transparent, opacity, depthWrite) {
  // Three bakes OPAQUE into the compiled program; a changed transparent flag needs a recompile.
  if (material.transparent !== transparent) { material.transparent = transparent; material.needsUpdate = true; }
  material.opacity = opacity;
  material.depthWrite = depthWrite;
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
  // The stack test runs in native assembly coordinates (input board above
  // Board B), independent of PD15's installed display orientation.
  const input = [...boards.values()].find((board) => board.data.transform.rotationDegrees);
  const base = [...boards.values()].find((board) => !board.data.transform.rotationDegrees);
  root.updateMatrixWorld(true);
  const toNative = assembly.matrixWorld.clone().invert();
  const nativeNormal = normal.clone().transformDirection(toNative);
  const nativePosition = position.clone().applyMatrix4(toNative);
  const nativeBox = box.clone().applyMatrix4(toNative);
  const nativeBounds = (object) => new THREE.Box3().setFromObject(object).applyMatrix4(toNative);
  let extra = 0;
  if (input.visible && base.visible) {
    if (part.board === input && nativeNormal.z < 0) {
      extra = Math.max(0, nativeBounds(base.object).max.z + 6 - Math.min(nativePosition.z, nativeBox.min.z));
    } else if (part.board === base && nativeNormal.z > 0) {
      extra = Math.max(0, Math.max(nativePosition.z, nativeBox.max.z) + 6 - nativeBounds(input.object).min.z);
    }
  }
  if (extra > .01) {
    const previous = state.separation;
    state.separation = Math.ceil(previous + extra);
    if (state.mode !== 'xray') state.mode = 'exploded';
    updateDisplay();
    if (part.board === input) {
      const shift = new THREE.Vector3(0, 0, 1).transformDirection(assembly.matrixWorld)
        .multiplyScalar(state.separation - previous);
      position.add(shift);
      target.add(shift);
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

function pickHit(event) {
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  // Opaque accessories block like the boards; a transparent plate lets picks through.
  const blockers = accessories.map((item) => item.object).filter((mesh) => visibleInTree(mesh) && !mesh.material.transparent);
  const hits = raycaster.intersectObjects([...pickables.filter(visibleInTree), ...blockers], false);
  // An opaque board blocks picking components on the far side.
  return state.mode === 'xray' ? hits.find((item) => item.object.userData.part) : hits[0];
}

function pick(event) {
  return pickHit(event)?.object.userData.part || null;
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
    if (state.mode !== 'xray') state.mode = state.separation ? 'exploded' : 'assembled';
    updateDisplay();
  });
  for (const [id, key] of [['components-toggle', 'bodies'], ['copper-toggle', 'copper'], ['dnp-toggle', 'dnp']]) {
    $(`#${id}`).addEventListener('change', (event) => { state[key] = event.target.checked; updateDisplay(); });
  }
  $('#grid-toggle').addEventListener('change', (event) => { grid.visible = event.target.checked; requestRender(); });
  $$('[data-plate]').forEach((button) => button.addEventListener('click', () => { state.plate = button.dataset.plate; updateDisplay(); }));
  for (const [id, key] of [['hardware-toggle', 'hardware'], ['legs-toggle', 'legs'], ['labels-toggle', 'labels']]) {
    $(`#${id}`)?.addEventListener('change', (event) => { state[key] = event.target.checked; updateDisplay(); });
  }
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
    const hit = pickHit(event);
    const part = hit?.object.userData.part;
    const accessory = hit?.object.userData.accessory;
    $('#hover-label').hidden = !part && !accessory;
    renderer.domElement.style.cursor = part ? 'pointer' : 'grab';
    if (part || accessory) { htmlText($('#hover-label'), part ? `${part.data.ref} · ${part.data.value}` : `${accessory.label} · mechanical accessory`); $('#hover-label').style.left = `${Math.min(innerWidth - 220, event.clientX + 14)}px`; $('#hover-label').style.top = `${event.clientY + 15}px`; }
  });
  renderer.domElement.addEventListener('pointerleave', () => { $('#hover-label').hidden = true; });
  renderer.domElement.addEventListener('webglcontextlost', (event) => {
    event.preventDefault(); htmlText($('#status-text'), '3D context lost · reload this page');
  });
  addEventListener('resize', resize);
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
  htmlText($('#assembly-title'), variant.id === 'pd15' ? 'P15 r1 + Board B · PD15-Cooler-A1' : 'Board P r3 + B20 · PD20-Cooler-A1');
  const conversion = DATA.boards.find((board) => board.id === variant.conversionBoardId);
  if (!conversion) throw new Error(`Missing conversion board ${variant.conversionBoardId}`);
  const [cx0, cy0, cx1, cy1] = conversion.bounds;
  htmlText($('#panel-foot-size'), `${+(cx1 - cx0).toFixed(3)} × ${+(cy1 - cy0).toFixed(3)} mm`);
  if (INSTALLED) {
    htmlText($('[data-view="front"]'), 'Front');
    htmlText($('[data-view="back"]'), 'Rear');
  }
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
  if (COOLER) {
    $('#accessory-source-block').hidden = false;
    for (const [path, sha] of [[COOLER.contract, COOLER.contractSha256], [COOLER.plate.path, COOLER.plate.sha256], [COOLER.legs.source, COOLER.legs.sha256]]) {
      const row = document.createElement('div'); row.className = 'source-row';
      const link = document.createElement('a'); link.href = `https://github.com/Takazudo/zudo-pd/blob/main/${path}`; link.target = '_blank'; link.rel = 'noopener noreferrer'; htmlText(link, path);
      const hash = document.createElement('code'); htmlText(hash, `SHA-256 ${sha}`);
      row.append(link, hash); $('#accessory-sources').append(row);
    }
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
  if (COOLER) { htmlText($('#loading-message'), 'Building the cooling plate assembly…'); await nextPaint(); makeCooler(); }
  await Promise.all(textureTasks);
  populateControls(); populateCoolerControls(); populateInformation(); wireEvents(); updateDisplay();
  ready = true;
  setView('overview', false);
  htmlText($('#status-text'), 'Source-derived assembly · offline ready');
  $('#loading').hidden = true;
  window.__preview = {
    ready: true,
    snapshot: () => ({ bodies: state.bodies, copper: state.copper, dnp: state.dnp, visibleBodies: parts.filter((p) => !p.dnp && p.modeled && visibleInTree(p.object)).length, visibleDnp: parts.filter((p) => p.dnp && visibleInTree(p.object)).length, camera: { position: camera.position.toArray(), target: controls.target.toArray() }, variant: variant.id, mode: state.mode, separation: state.separation, view: state.view, renderedFrames, selected: state.selected ? `${state.selected.board.data.id}:${state.selected.data.ref}` : null, parts: parts.filter((part) => !part.dnp && part.modeled).length, bottomParts: parts.filter((part) => !part.dnp && part.modeled && part.data.side === 'B.Cu').length, boards: [...boards.values()].map((b) => ({ id: b.data.id, visible: b.object.visible, z: b.object.position.z, layers: b.layers.map((l) => ({ name: l.name, visible: l.mesh.visible })) })), viewNote: $('#view-note').textContent, installed: INSTALLED, cooler: COOLER ? { plate: state.plate, plateVisible: visibleInTree(plateItem.object), plateTransparent: plateItem.material.transparent, plateOpacity: plateItem.material.opacity, hardware: state.hardware, legs: state.legs, labels: coolerLabels.filter((label) => !label.element.hidden).map((label) => label.id), accessories: accessories.length, visibleAccessories: accessories.filter((item) => visibleInTree(item.object)).length } : null }),
    accessoryBounds: () => {
      root.updateMatrixWorld(true);
      const toInstalled = root.matrixWorld.clone().invert();
      const toNative = assembly.matrixWorld.clone().invert();
      const frame = (object, matrix) => { const box = new THREE.Box3().setFromObject(object).applyMatrix4(matrix); return [...box.min.toArray(), ...box.max.toArray()]; };
      return {
        accessories: accessories.map((item) => ({ kind: item.kind, id: item.id, installed: frame(item.object, toInstalled), native: frame(item.object, toNative) })),
        boards: [...boards.values()].map((board) => ({ id: board.data.id, installed: frame(board.substrate, toInstalled), native: frame(board.substrate, toNative) })),
        installedMatrix: assembly.matrix.toArray(),
        names: (() => { const names = []; root.traverse((object) => { if (object.name) names.push(object.name); }); return names; })(),
      };
    },
    projectNative: (x, y, z) => {
      root.updateMatrixWorld(true); camera.updateMatrixWorld();
      const point = new THREE.Vector3(x, y, z).applyMatrix4(assembly.matrixWorld).project(camera);
      return { x: (point.x + 1) * innerWidth / 2, y: (1 - point.y) * innerHeight / 2, depth: point.z };
    },
    hitAt: (x, y) => {
      const hit = pickHit({ clientX: x, clientY: y });
      if (!hit) return null;
      const data = hit.object.userData;
      return { part: data.part ? `${data.part.board.data.id}:${data.part.data.ref}` : null, accessory: data.accessory ? `${data.accessory.kind}:${data.accessory.id}` : null, board: data.boardId ?? data.part?.board.data.id ?? null };
    },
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
