import { copyFile, mkdir } from "node:fs/promises";
await mkdir("public/pdfjs", { recursive: true });
for (const name of ["pdf.min.mjs", "pdf.worker.min.mjs"])
  await copyFile(
    "node_modules/pdfjs-dist/build/" + name,
    "public/pdfjs/" + name,
  );
