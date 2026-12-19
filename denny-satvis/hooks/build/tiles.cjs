// Use the original Natural Earth II pyramid for close-ups. The pinned app's
// build dependency sharp writes the WebP tiles expected by its TMS manifest.
const fs = require("node:fs");
const path = require("node:path");
const sharp = require("node:module").createRequire(require.resolve("@vite-pwa/assets-generator"))("sharp");
async function convert(source) {
  let count = 0;
  for (const level of [3, 4, 5]) {
    const size = 2 ** level;
    for (let x = 0; x < 2 * size; x++) {
      const target = path.join("data/imagery/NaturalEarthII", String(level), String(x));
      fs.mkdirSync(target, {recursive: true});
      for (let y = 0; y < size; y++) {
        const input = path.join(source, String(level), String(x), y + ".jpg");
        const info = await sharp(input).webp({quality: 85}).toFile(path.join(target, y + ".webp"));
        if (info.width !== 256 || info.height !== 256) throw Error(input);
        count++;
      }
    }
  }
  console.log("Converted", count, "Natural Earth II tiles");
}
convert(process.argv[2]).catch(error => {console.error(error); process.exitCode = 1});
