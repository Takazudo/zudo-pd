import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

// Test-only access to the real renderer through Three's supported devtools event.
// Never imported by the viewer or embedded in the published HTML.
export function installDepthProbe() {
  window.__THREE_DEVTOOLS__ = new EventTarget();
  window.__THREE_DEVTOOLS__.addEventListener('observe', ({ detail: renderer }) => {
    if (!renderer.isWebGLRenderer) return;
    const render = renderer.render.bind(renderer);
    const probe = { renderer, scene: null, camera: null, boards: null };
    renderer.render = (scene, camera) => {
      probe.scene = scene; probe.camera = camera;
      window.__depthProbe = probe;
      return render(scene, camera);
    };
  });
}

// All mutations are restored before returning. Each actual/oracle pair keeps
// its geometry, camera and appearance; the oracle disables the copper depth test.
// Surface acceptance uses flat colour on the real copper mesh to separate lost
// fragments from texture/MSAA colour differences. Production-material pairs are
// retained for visual review. Body/opposite-face tests keep production textures.
// Independent geometric masks plus one-pixel erosion exclude mixed edge samples.
export function measureDepthProbe({ boardId, face, direction, distance, mode = 'surface', images = false, capMask = false, flatCopper = false }) {
  const { renderer, scene, camera } = window.__depthProbe;
  const boards = window.__depthProbe.boards ??= JSON.parse(document.querySelector('#preview-data').textContent).boards.map((board) => ({
    id: board.id, thickness: board.thickness, bounds: board.bounds, copper: board.copper.map(({ layer }) => ({ layer })),
  }));
  const board = boards.find((b) => b.id === boardId);
  let substrate;
  scene.traverse((object) => { if (object.userData.boardId === boardId) substrate = object; });
  if (!substrate) throw new Error(`No substrate for ${boardId}`);
  const group = substrate.parent;
  const layers = group.children.filter((object) => object.isMesh && object.material.map);
  if (layers.length !== board.copper.length) throw new Error(`Copper layer identity mismatch for ${boardId}`);
  const name = mode === 'opposite' ? (face === 'F.Cu' ? 'B.Cu' : 'F.Cu') : face;
  const copper = layers[board.copper.findIndex((layer) => layer.layer === name)];
  const objects = [];
  scene.traverse((object) => objects.push([object, object.visible]));
  const pose = { position: camera.position.clone(), quaternion: camera.quaternion.clone(), up: camera.up.clone() };
  const depthTest = copper.material.depthTest;
  const side = copper.material.side;
  const copperAppearance = { map: copper.material.map, color: copper.material.color.clone(), opacity: copper.material.opacity };
  const Vec3 = camera.position.constructor;
  const gl = renderer.getContext();
  const width = gl.drawingBufferWidth, height = gl.drawingBufferHeight;
  const read = () => {
    renderer.render(scene, camera);
    const pixels = new Uint8Array(width * height * 4);
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    return pixels;
  };
  const difference = (a, b, i) => Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2]));
  const encode = (pixels) => {
    const canvas = document.createElement('canvas'); canvas.width = width; canvas.height = height;
    const context = canvas.getContext('2d'); const output = context.createImageData(width, height);
    for (let y = 0; y < height; y += 1) output.data.set(pixels.subarray(y * width * 4, (y + 1) * width * 4), (height - 1 - y) * width * 4);
    context.putImageData(output, 0, 0); return canvas.toDataURL('image/png').split(',')[1];
  };
  try {
    if (flatCopper) {
      copper.material.map = null;
      copper.material.color.setRGB(1, 1, 1);
      copper.material.opacity = 1;
      copper.material.needsUpdate = true;
    }
    for (const [object] of objects) if (object.isMesh || object.isLine || object.isPoints || object.isSprite) object.visible = false;
    for (let object = substrate; object; object = object.parent) object.visible = true;
    group.updateWorldMatrix(true, true);
    const [x0, y0, x1, y1] = board.bounds;
    const center = new Vec3((x0 + x1) / 2, -(y0 + y1) / 2, face === 'F.Cu' ? 0 : -board.thickness).applyMatrix4(group.matrixWorld);
    const normal = new Vec3(direction[0], direction[1], direction[2] * (face === 'F.Cu' ? 1 : -1)).normalize().transformDirection(group.matrixWorld);
    camera.position.copy(center).addScaledVector(normal, distance);
    camera.up.set(0, 1, 0).transformDirection(group.matrixWorld);
    camera.lookAt(center); camera.updateMatrixWorld(true);
    const bare = read();
    const componentMeshes = [];
    if (mode === 'components') {
      for (const [object] of objects) {
        const part = object.userData.part;
        if (object.isMesh && part?.board.data.id === boardId && part.data.side === face && !part.dnp) {
          componentMeshes.push(object);
          for (let parent = object; parent; parent = parent.parent) parent.visible = true;
        }
      }
    }
    const body = mode === 'components' ? read() : bare;
    let capCoverage = null;
    if (capMask && mode === 'surface') {
      // Independent geometric mask: only the requested native substrate cap is
      // white; the opposite cap and walls are black with ordinary LessEqual depth.
      // Native triangle order/Float32 values are retained. Copper stays hidden;
      // its production depth function cannot influence which pixels qualify.
      const groups = substrate.geometry.groups;
      if (!groups.some((g) => g.materialIndex === 0) || !groups.some((g) => g.materialIndex === 1)
        || groups.some((g) => g.materialIndex !== 0 && g.materialIndex !== 1)) {
        throw new Error(`Unexpected native substrate cap/wall groups for ${boardId}`);
      }
      const Material = copper.material.constructor;
      const white = new Material({ color: 0xffffff, toneMapped: false, side: 2 });
      const black = new Material({ color: 0, toneMapped: false, side: 2 });
      const substrateMaterial = substrate.material, background = scene.background;
      white.onBeforeCompile = substrateMaterial.onBeforeCompile;
      black.onBeforeCompile = substrateMaterial.onBeforeCompile;
      const substrateGeometry = substrate.geometry;
      const coverageGeometry = substrateGeometry.clone();
      coverageGeometry.clearGroups();
      let start = 0, count = 0, materialIndex = -1;
      const flush = () => { if (count) coverageGeometry.addGroup(start, count, materialIndex); };
      const sign = face === 'F.Cu' ? 1 : -1;
      for (const group of groups) for (let triangle = group.start; triangle < group.start + group.count; triangle += 3) {
        const vertex = substrateGeometry.index ? substrateGeometry.index.getX(triangle) : triangle;
        const next = group.materialIndex === 0 && substrateGeometry.attributes.normal.getZ(vertex) * sign > .5 ? 0 : 1;
        if (next !== materialIndex || start + count !== triangle) { flush(); start = triangle; count = 0; materialIndex = next; }
        count += 3;
      }
      flush();
      try {
        substrate.geometry = coverageGeometry;
        substrate.material = [white, black];
        scene.background = new background.constructor(0);
        capCoverage = read();
      } finally {
        substrate.geometry = substrateGeometry;
        substrate.material = substrateMaterial; scene.background = background;
        coverageGeometry.dispose();
        white.dispose(); black.dispose();
      }
    }
    let componentCoverage = null;
    if (mode === 'components') {
      // A geometric ID mask avoids interpreting an antialiased, subpixel pin
      // fringe as a fully opaque body pixel at distant views. It changes only
      // the sampling mask; the reference and tested image retain real materials.
      const Material = copper.material.constructor;
      const white = new Material({ color: 0xffffff, toneMapped: false, side: 2 });
      const black = new Material({ color: 0, toneMapped: false, side: 2 });
      const savedMaterials = componentMeshes.map((mesh) => [mesh, mesh.material]);
      const substrateMaterial = substrate.material, background = scene.background;
      try {
        substrate.material = black;
        scene.background = new background.constructor(0);
        for (const [mesh] of savedMaterials) mesh.material = white;
        componentCoverage = read();
      } finally {
        substrate.material = substrateMaterial; scene.background = background;
        for (const [mesh, material] of savedMaterials) mesh.material = material;
        white.dispose(); black.dispose();
      }
    }
    copper.visible = true;
    copper.material.depthTest = depthTest;
    const actual = read();
    copper.material.depthTest = false;
    // A hidden reverse face must have a nonempty positive-control image even
    // when production correctly culls it. Only this opposite-face oracle opens
    // culling; surface and component comparisons keep production face settings.
    if (mode === 'opposite') { copper.material.side = 2; copper.material.needsUpdate = true; }
    const oracle = read();
    const mask = new Uint8Array(width * height);
    for (let pixel = 0; pixel < mask.length; pixel += 1) {
      const i = pixel * 4;
      mask[pixel] = Number(difference(oracle, body, i) > 10
        && (!componentCoverage || (componentCoverage[i] >= 254 && componentCoverage[i + 1] >= 254 && componentCoverage[i + 2] >= 254)));
    }
    let samples = 0, mismatches = 0, unmaskedSamples = 0, unmaskedMismatches = 0;
    const diff = images ? actual.slice() : null;
    const reference = mode === 'surface' ? oracle : body;
    for (let y = 1; y < height - 1; y += 1) for (let x = 1; x < width - 1; x += 1) {
      const p = y * width + x;
      if (!mask[p] || !mask[p - 1] || !mask[p + 1] || !mask[p - width] || !mask[p + width]
        || !mask[p - width - 1] || !mask[p - width + 1] || !mask[p + width - 1] || !mask[p + width + 1]) continue;
      const mismatch = difference(actual, reference, p * 4) > 6;
      unmaskedSamples += 1;
      if (mismatch) unmaskedMismatches += 1;
      if (capCoverage) {
        let fullCap = true;
        for (let dy = -1; dy <= 1; dy += 1) for (let dx = -1; dx <= 1; dx += 1) {
          const i = (p + dy * width + dx) * 4;
          if (capCoverage[i] < 254 || capCoverage[i + 1] < 254 || capCoverage[i + 2] < 254) fullCap = false;
        }
        if (!fullCap) {
          if (diff && mismatch) diff.set([255, 160, 0, 255], p * 4);
          continue;
        }
      }
      samples += 1;
      if (mismatch) {
        mismatches += 1;
        if (diff) diff.set([255, 0, 180, 255], p * 4);
      }
    }
    return { boardId, face, mode, direction, distance, depthBits: gl.getParameter(gl.DEPTH_BITS), near: camera.near, far: camera.far,
      width, height, samples, mismatches, ratio: samples ? mismatches / samples : null, componentMeshes: componentMeshes.length,
      probeStyle: flatCopper ? 'flat-colour copper fragment coverage' : 'production materials',
      capMask: Boolean(capCoverage), flatCopper, unmaskedSamples, unmaskedMismatches,
      geometryEdgeSamples: unmaskedSamples - samples, geometryEdgeMismatches: unmaskedMismatches - mismatches,
      ...(images ? { actual: encode(actual), oracle: encode(oracle), difference: encode(diff), ...(capCoverage ? { coverage: encode(capCoverage) } : {}) } : {}) };
  } finally {
    for (const [object, visible] of objects) object.visible = visible;
    copper.material.depthTest = depthTest;
    if (flatCopper) {
      copper.material.map = copperAppearance.map;
      copper.material.color.copy(copperAppearance.color);
      copper.material.opacity = copperAppearance.opacity;
      copper.material.needsUpdate = true;
    }
    if (copper.material.side !== side) { copper.material.side = side; copper.material.needsUpdate = true; }
    camera.position.copy(pose.position); camera.quaternion.copy(pose.quaternion); camera.up.copy(pose.up); camera.updateMatrixWorld(true);
    renderer.render(scene, camera);
  }
}

export async function runDepthChecks({ browser, id, publicDir, outDir, check }) {
  // Production caps DPR at two. Use that supported density so the 27 mm input
  // boards retain a measurable copper interior even at 580 mm and grazing view.
  const context = await browser.newContext({ viewport: { width: 1000, height: 760 }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
  const page = await context.newPage();
  const url = pathToFileURL(path.join(publicDir, `${id}-3d.html`)).href;
  const errors = [], requests = [], results = [];
  page.on('request', (request) => requests.push(request.url()));
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
  page.on('pageerror', (error) => errors.push(error.message));
  await page.addInitScript(installDepthProbe);
  try {
    await page.goto(url, { waitUntil: 'load', timeout: 90000 });
    await page.waitForFunction(() => window.__preview?.ready && window.__depthProbe, null, { timeout: 90000 });
    await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const boards = await page.evaluate(() => JSON.parse(document.querySelector('#preview-data').textContent).boards.map((b) => ({
      id: b.id, small: b.bounds[2] - b.bounds[0] < 60,
      populated: ['F.Cu', 'B.Cu'].filter((side) => b.footprints.some((f) => f.side === side && !f.dnp && f.models.length)),
    })));
    let savedFailure = false;
    for (const [index, board] of boards.entries()) {
      // Retain the same minimum sample quorum on small boards at long range.
      await page.setViewportSize(board.small ? { width: 1400, height: 1000 } : { width: 1000, height: 760 });
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      for (const face of ['F.Cu', 'B.Cu']) {
        const probes = [
          ['surface', 'normal', [0, 0, 1], board.small ? 80 : 160],
          ['surface', 'oblique', [.8, -.5, 1], 350],
          ['surface', 'grazing', [1, 0, .12], 350],
          ['surface', 'distant', [.5, .2, 1], 580],
          ['surface', 'distant-grazing', [1, 0, .12], 580],
          ['opposite', 'normal', [0, 0, 1], board.small ? 80 : 160],
          ['opposite', 'distant', [.5, .2, 1], 580],
        ];
        if (!board.small) probes.push(['surface', 'close-grazing', [1, 0, .12], 45]);
        if (board.populated.includes(face)) probes.push(
          ['components', 'normal', [0, 0, 1], board.small ? 80 : 160],
          ['components', 'grazing', [1, 0, .12], 220],
          ['components', 'distant', [.5, .2, 1], 580],
        );
        for (const [mode, pose, direction, distance] of probes) {
          const key = `${id}-depth-${board.id}-${face.replace('.', '-')}-${mode}-${pose}`;
          const args = { boardId: board.id, face, mode, direction, distance,
            capMask: mode === 'surface', flatCopper: mode === 'surface' };
          const result = await page.evaluate(measureDepthProbe, args);
          // A meaningful interior must exist. Six RGB levels and 0.5% (+8 pixels)
          // tolerate rasterization boundaries, not contiguous missing triangles.
          const minimum = mode === 'components' ? 24 : 64;
          const limit = 8 + Math.ceil(result.samples * .005);
          const ok = result.depthBits > 0 && result.samples >= minimum && result.mismatches <= limit;
          const record = { pose, ...result, minimum, limit, ok };
          results.push(record);
          const expected = mode === 'surface' ? 'flat-colour surface fragment coverage matches depth-free reference'
            : mode === 'opposite' ? 'opposite copper stays behind opaque substrate' : 'opaque components occlude copper';
          check(ok, `${id}: ${board.id} ${face} ${pose} ${distance} mm ${expected}`, record);
          // Keep a matched reference pair for review plus the first failing probe;
          // all numerical results are retained even when there are many failures.
          if ((index === 0 && face === 'F.Cu' && mode === 'surface' && pose === 'oblique') || (!ok && !savedFailure)) {
            const styles = mode === 'surface' ? ['coverage', 'production'] : ['production'];
            for (const style of styles) {
              const evidence = await page.evaluate(measureDepthProbe, { ...args, flatCopper: style === 'coverage', images: true });
              for (const image of ['actual', 'oracle', 'difference', 'coverage']) if (evidence[image]) {
                fs.writeFileSync(path.join(outDir, `${key}-${style}-${image === 'coverage' ? 'mask' : image}.png`), Buffer.from(evidence[image], 'base64'));
              }
            }
            if (!ok) savedFailure = true;
          }
        }
      }
    }
    check(errors.length === 0, `${id}: rendered-depth probes have no console/page errors`, errors);
    check(requests.every((request) => request === url || request.startsWith('data:') || request.startsWith('blob:')),
      `${id}: rendered-depth probes remain self-contained`, requests.filter((request) => request !== url && !request.startsWith('data:') && !request.startsWith('blob:')));
  } catch (error) {
    check(false, `${id}: rendered-depth regression completed`, { error: error.message, errors });
  } finally {
    fs.writeFileSync(path.join(outDir, `${id}-depth-results.json`), JSON.stringify({ variant: id, results, errors }, null, 2) + '\n');
    await context.close();
  }
}
