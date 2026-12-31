#!/usr/bin/env node
// Presupuesto de build: falla si los chunks críticos o el póster WebP crecen
// por encima de lo acordado en la auditoría de rendimiento.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const ROOT = process.cwd();
const DIST = path.join(ROOT, "apps/web/dist/assets");
const failures = [];

function gzipKb(file) {
  return zlib.gzipSync(fs.readFileSync(file), { level: 9 }).length / 1024;
}

function findOne(prefix, ext) {
  if (!fs.existsSync(DIST)) return null;
  const files = fs
    .readdirSync(DIST)
    .filter((f) => f.startsWith(prefix) && f.endsWith(ext))
    .sort();
  return files.length ? path.join(DIST, files[files.length - 1]) : null;
}

const checks = [
  { name: "PetCanvas3D JS (gzip)", file: findOne("PetCanvas3D-", ".js"), limit: 220 },
  { name: "index JS (gzip)", file: findOne("index-", ".js"), limit: 140 },
  { name: "index CSS (gzip)", file: findOne("index-", ".css"), limit: 25 },
];

for (const c of checks) {
  if (!c.file) {
    failures.push(`${c.name}: no encontrado en dist`);
    continue;
  }
  const kb = gzipKb(c.file);
  const ok = kb <= c.limit;
  console.log(`${ok ? "OK" : "FAIL"} ${c.name}: ${kb.toFixed(1)} KB (límite ${c.limit} KB) — ${path.basename(c.file)}`);
  if (!ok) failures.push(`${c.name}: ${kb.toFixed(1)} KB > ${c.limit} KB`);
}

const poster = path.join(ROOT, "apps/web/public/pet/pip-poster.webp");
if (!fs.existsSync(poster)) {
  failures.push("póster WebP ausente");
} else {
  const kb = fs.statSync(poster).size / 1024;
  const ok = kb <= 180;
  console.log(`${ok ? "OK" : "FAIL"} póster WebP: ${kb.toFixed(1)} KB (límite 180 KB)`);
  if (!ok) failures.push(`póster WebP: ${kb.toFixed(1)} KB > 180 KB`);
}

if (failures.length) {
  console.error(`\nPresupuesto incumplido:\n- ${failures.join("\n- ")}`);
  process.exit(1);
}
console.log("\nPresupuesto de build OK");
