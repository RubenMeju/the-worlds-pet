// Fase 7 — smoke real en Chromium vía CDP (requiere Chromium con --remote-debugging-port).
// Uso: CDP_PORT=9223 APP_URL=http://127.0.0.1:4175/ node qa_runtime_cdp.mjs
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const CDP_PORT = process.env.CDP_PORT || "9223";
const APP_URL = process.env.APP_URL || "http://127.0.0.1:4175/";
const OUT_DIR = path.join(HERE, "renders", "fase7");
fs.mkdirSync(OUT_DIR, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function connect() {
  const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
  const page = targets.find((t) => t.type === "page");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0;
  const pending = new Map();
  const errors = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    } else if (m.method === "Runtime.exceptionThrown") {
      errors.push(m.params.exceptionDetails?.text || "exception");
    } else if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
      errors.push(m.params.args.map((a) => a.value ?? a.description ?? "").join(" "));
    }
  };
  await new Promise((r) => (ws.onopen = r));
  const send = (method, params = {}) =>
    new Promise((res) => {
      const i = ++id;
      pending.set(i, res);
      ws.send(JSON.stringify({ id: i, method, params }));
    });
  await send("Page.enable");
  await send("Runtime.enable");
  return { ws, send, errors };
}

const cdp = await connect();
const evalJs = async (expr) => {
  const r = await cdp.send("Runtime.evaluate", { expression: expr, returnByValue: true });
  return r.result?.result?.value;
};
const datas = () =>
  evalJs(`(()=>{const m=document.querySelector('.pet-canvas-mount'); if(!m||!m.querySelector('canvas')) return null; return {...m.dataset};})()`);
const ready = async (max = 80) => {
  for (let i = 0; i < max; i++) {
    await sleep(500);
    const d = await datas();
    if (d && d.rigClip) return d;
  }
  return null;
};

const result = { url: APP_URL, loadOk: false, roam: null, reducedMotion: null, errors: [] };
await cdp.send("Page.navigate", { url: APP_URL + (APP_URL.includes("?") ? "&" : "?") + "debugRig=1" });
const first = await ready(80);
result.loadOk = Boolean(first);
let best = null;
for (let i = 0; i < 100; i++) {
  await sleep(250);
  const d = await datas();
  if (!d) continue;
  const speed = parseFloat(d.rigLocoSpeed || "0");
  const wind = parseFloat(d.rigWindSpeed || "0");
  const accel = parseFloat(d.rigAccel || "0");
  const yaw = parseFloat(d.rigYawRate || "0");
  if (speed > 20 || wind > 0.05 || Math.abs(accel) > 0.1 || Math.abs(yaw) > 0.1) {
    const score = wind + speed / 200;
    if (!best || score > best._score) best = { ...d, _score: score };
  }
  if (best && speed > 40 && (Math.abs(accel) > 0.05 || Math.abs(yaw) > 0.1)) break;
}
if (best) {
  const { _score, ...clean } = best;
  result.roam = {
    clip: clean.rigClip, phase: clean.rigLocoPhase, speed: clean.rigLocoSpeed,
    wind: clean.rigWindSpeed, accel: clean.rigAccel, accelSide: clean.rigAccelSide,
    yawRate: clean.rigYawRate, turnLag: clean.rigTurnLag, heading: clean.rigHeading,
  };
}
const shot = await cdp.send("Page.captureScreenshot", { format: "png" });
if (shot.result?.data) fs.writeFileSync(path.join(OUT_DIR, "runtime_smoke.png"), Buffer.from(shot.result.data, "base64"));

// reduced-motion: no debe haber secundaria ni paseo
await cdp.send("Emulation.setEmulatedMedia", {
  features: [{ name: "prefers-reduced-motion", value: "reduce" }],
});
await cdp.send("Page.navigate", { url: APP_URL + (APP_URL.includes("?") ? "&" : "?") + "debugRig=1" });
const rm = await ready(80);
await sleep(2500);
const rmData = await datas();
result.reducedMotion = {
  loadOk: Boolean(rm),
  speed: rmData?.rigLocoSpeed ?? null,
  wind: rmData?.rigWindSpeed ?? null,
  accel: rmData?.rigAccel ?? null,
  yawRate: rmData?.rigYawRate ?? null,
};
result.errors = cdp.errors;
result.pass = Boolean(
  result.loadOk &&
    result.roam &&
    parseFloat(result.roam.wind || "0") > 0.05 &&
    result.reducedMotion?.loadOk &&
    parseFloat(result.reducedMotion.speed || "0") === 0 &&
    parseFloat(result.reducedMotion.wind || "0") === 0 &&
    result.errors.length === 0,
);
fs.writeFileSync(path.join(OUT_DIR, "runtime_smoke.json"), JSON.stringify(result, null, 1));
console.log(JSON.stringify(result, null, 1));
cdp.ws.close();
process.exit(result.pass ? 0 : 1);
