const { writeFileSync } = require("node:fs");
const { join } = require("node:path");
const { Resvg } = require("@resvg/resvg-js");
const sharp = require("sharp");

const publicDir = join(__dirname, "../../public");
const markPath =
  "M32 22 H68 A28 28 0 0 1 68 78 H32 A28 28 0 0 1 32 22 Z M33 34 H67 A16 16 0 0 1 67 66 H33 A16 16 0 0 1 33 34 Z M23 45 H38 V55 H23 Z M62 45 H77 V55 H62 Z M55 4 L38 52 H51 L45 96 L64 46 H50 Z";

function rasterSvg(size) {
  return Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="${size}" height="${size}">` +
      `<rect width="100" height="100" fill="#ffffff"/>` +
      `<path fill="#000000" fill-rule="evenodd" d="${markPath}"/>` +
      `</svg>`,
  );
}

function encodeIco(frames) {
  const count = frames.length;
  const header = Buffer.alloc(6);
  header.writeUInt16LE(0, 0);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(count, 4);
  const entries = [];
  let offset = 6 + 16 * count;
  for (const { size, png } of frames) {
    const entry = Buffer.alloc(16);
    entry[0] = size === 256 ? 0 : size;
    entry[1] = size === 256 ? 0 : size;
    entry.writeUInt16LE(1, 4);
    entry.writeUInt16LE(32, 6);
    entry.writeUInt32LE(png.length, 8);
    entry.writeUInt32LE(offset, 12);
    entries.push(entry);
    offset += png.length;
  }
  return Buffer.concat([header, ...entries, ...frames.map((frame) => frame.png)]);
}

async function renderFrame(size) {
  const oversampled = new Resvg(rasterSvg(size * 4), {
    fitTo: { mode: "width", value: size * 4 },
  })
    .render()
    .asPng();
  return sharp(oversampled)
    .removeAlpha()
    .resize(size, size)
    .png({ compressionLevel: 9 })
    .toBuffer();
}

async function renderFavicons() {
  const sizes = [16, 32, 48];
  const frames = {};
  for (const size of sizes) {
    frames[size] = await renderFrame(size);
  }
  writeFileSync(join(publicDir, "favicon-16x16.png"), frames[16]);
  writeFileSync(join(publicDir, "favicon-32x32.png"), frames[32]);
  writeFileSync(
    join(publicDir, "favicon.ico"),
    encodeIco(sizes.map((size) => ({ size, png: frames[size] }))),
  );
}

renderFavicons().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
