import sharp from "sharp";
import { mkdir, copyFile } from "node:fs/promises";

const dir = process.env.CM_RENDER_DIR || "../studio";
await mkdir("public/model", { recursive: true });
for (const layer of ["frame", "base", "dock", "uncovered"]) {
  await sharp(dir + "/" + layer + ".png")
    .webp({ quality: 88, alphaQuality: 95 })
    .toFile("public/model/" + layer + ".webp");
  if (layer !== "uncovered")
    await copyFile(
      dir + "/" + layer + ".svg",
      "public/model/" + layer + ".svg",
    );
}
