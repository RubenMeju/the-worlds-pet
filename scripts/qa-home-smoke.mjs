#!/usr/bin/env node
// Smoke E2E de la home en Chromium vía CDP, sin dependencias externas.
// Uso local: APP_URL=http://127.0.0.1:5173 node scripts/qa-home-smoke.mjs
// Requiere Chrome/Chromium (CHROME_BIN o rutas habituales / caché de Playwright).
// Salida: JSON por stdout; si QA_OUT_DIR está definido guarda capturas y summary.json.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";

const APP_URL = (process.env.APP_URL || "http://127.0.0.1:5173").replace(/\/$/, "");
const OUT_DIR = process.env.QA_OUT_DIR || "";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function findChrome() {
  const fixed = [
    process.env.CHROME_BIN,
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const p of fixed) if (fs.existsSync(p)) return p;
  const cache = path.join(os.homedir(), ".cache", "ms-playwright");
  if (fs.existsSync(cache)) {
    for (const dir of fs.readdirSync(cache).sort().reverse()) {
      for (const rel of [
        ["chrome-linux64", "chrome"],
        ["chrome-linux", "chrome"],
      ]) {
        const candidate = path.join(cache, dir, ...rel);
        if (fs.existsSync(candidate)) return candidate;
      }
    }
  }
  return null;
}

async function connectCdp(port, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  let page = null;
  while (Date.now() < deadline) {
    try {
      const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      page = targets.find((t) => t.type === "page");
      if (page) break;
    } catch {
      // aún arrancando
    }
    await sleep(200);
  }
  if (!page) throw new Error("Chromium no expuso un target de página");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  let id = 0;
  const pending = new Map();
  const consoleErrors = [];
  const failedRequests = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      pending.get(m.id)(m);
      pending.delete(m.id);
    } else if (m.method === "Runtime.exceptionThrown") {
      consoleErrors.push(
        m.params.exceptionDetails?.text +
          ": " +
          (m.params.exceptionDetails?.exception?.description || ""),
      );
    } else if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
      consoleErrors.push(
        m.params.args.map((a) => a.value ?? a.description ?? "").join(" "),
      );
    } else if (m.method === "Network.responseReceived") {
      const { status, url } = m.params.response;
      if (status >= 400 && !(status === 403 && url.includes("/api/auth/me"))) {
        failedRequests.push(`${status} ${url}`);
      }
    }
  };
  await new Promise((resolve, reject) => {
    ws.onopen = resolve;
    ws.onerror = () => reject(new Error("WebSocket CDP falló"));
  });
  const send = (method, params = {}) =>
    new Promise((resolve) => {
      const i = ++id;
      pending.set(i, resolve);
      ws.send(JSON.stringify({ id: i, method, params }));
    });
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");
  return { ws, send, consoleErrors, failedRequests };
}

const chromeBin = findChrome();
if (!chromeBin) {
  console.error("No se encontró Chrome/Chromium (define CHROME_BIN)");
  process.exit(2);
}
const port = 9300 + Math.floor(Math.random() * 400);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "home-smoke-"));
const chrome = spawn(
  chromeBin,
  [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu-sandbox",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    `--remote-debugging-port=${port}`,
    "--window-size=1440,1000",
    "--no-first-run",
    "--no-default-browser-check",
    `--user-data-dir=${profile}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);

const result = {
  url: APP_URL,
  browser: chromeBin,
  desktop: null,
  reducedMotion: null,
  mobile: null,
  consoleErrors: [],
  failedRequests: [],
  pass: false,
};

try {
  const cdp = await connectCdp(port);
  const { send, consoleErrors, failedRequests, ws } = cdp;
  const evalJs = async (expression) => {
    const r = await send("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    return r.result?.result?.value;
  };

  const petData = () =>
    evalJs(`(() => {
      const mount = document.querySelector('.pet-canvas-mount');
      if (!mount || !mount.querySelector('canvas')) return null;
      return { ...mount.dataset };
    })()`);

  const waitReady = async (maxMs = 45000) => {
    const deadline = Date.now() + maxMs;
    while (Date.now() < deadline) {
      const d = await petData();
      const ready = await evalJs(
        `Boolean(document.querySelector('.pet-canvas-wrap.is-ready'))`,
      );
      if (d && d.rigClip && ready) return d;
      await sleep(300);
    }
    return null;
  };

  const navigate = async (query = "") => {
    await send("Page.navigate", { url: `${APP_URL}/${query}` });
    await sleep(500);
  };

  const screenshot = async (name) => {
    if (!OUT_DIR) return;
    fs.mkdirSync(OUT_DIR, { recursive: true });
    const shot = await send("Page.captureScreenshot", { format: "png" });
    if (shot.result?.data) {
      fs.writeFileSync(path.join(OUT_DIR, `${name}.png`), Buffer.from(shot.result.data, "base64"));
    }
  };

  // --- Escritorio -----------------------------------------------------
  await send("Emulation.setDeviceMetricsOverride", {
    width: 1440,
    height: 1000,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await navigate("?debugRig=1");
  const desktopReady = await waitReady(60000);
  // En SwiftShader la primera carga puede superar el umbral de sueño: un
  // gesto despierta a Meli antes de medir layout y paseo.
  await evalJs(`window.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))`);
  await sleep(1500);
  const desktopLayout = await evalJs(`(() => {
    const q = (s) => document.querySelector(s);
    const rect = (s) => {
      const e = q(s);
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
    };
    const canvas = q('.pet-canvas-mount canvas');
    let gl = null;
    try {
      const g = canvas.getContext('webgl2') || canvas.getContext('webgl');
      const ext = g.getExtension('WEBGL_debug_renderer_info');
      gl = {
        renderer: ext ? g.getParameter(ext.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER),
      };
    } catch (e) { gl = { error: String(e) }; }
    return {
      phase: document.documentElement.dataset.phase,
      action: q('.pet-stage')?.dataset.action,
      viewport: {
        w: innerWidth, h: innerHeight,
        scrollW: document.documentElement.scrollWidth,
        scrollH: document.documentElement.scrollHeight,
      },
      overflow: document.documentElement.scrollWidth > innerWidth + 1 || document.documentElement.scrollHeight > innerHeight + 1,
      canvas: Boolean(canvas),
      gl,
      frame: rect('.pet-home-anchor'),
      actor: rect('.pet-roam-actor'),
      chat: rect('.chat-column'),
      intro: document.documentElement.dataset.intro,
      name: q('.pet-name')?.textContent,
      state: q('.pet-state')?.textContent,
    };
  })()`);
  await screenshot("desktop");

  // Paseo: esperar hasta ~30 s a que Meli se mueva/gire.
  let roam = null;
  for (let i = 0; i < 120; i++) {
    await sleep(250);
    const d = await petData();
    if (!d) continue;
    const speed = parseFloat(d.rigLocoSpeed || "0");
    const wind = parseFloat(d.rigWindSpeed || "0");
    const accel = Math.abs(parseFloat(d.rigAccel || "0"));
    const yaw = Math.abs(parseFloat(d.rigYawRate || "0"));
    const clip = d.rigClip || "";
    const moving = ["walk_loop", "trot_loop", "sit_to_stand", "turn_left", "turn_right"].includes(clip);
    if (moving || speed > 20 || wind > 0.05 || accel > 0.1 || yaw > 0.1) {
      roam = {
        clip,
        phase: d.rigLocoPhase,
        speed,
        wind,
        accel,
        yawRate: yaw,
        heading: d.rigHeading,
      };
      if (moving && wind > 0.05) break;
    }
  }
  result.desktop = {
    ready: Boolean(desktopReady),
    layout: desktopLayout,
    roam,
    errors: [],
  };
  const desktopErrors = consoleErrors.length + failedRequests.length;
  result.desktop.errors = [...consoleErrors, ...failedRequests];
  const desktopPass =
    Boolean(desktopReady) &&
    desktopLayout?.canvas &&
    !desktopLayout?.overflow &&
    Boolean(roam) &&
    desktopErrors === 0;

  // --- Reduced motion -------------------------------------------------
  consoleErrors.length = 0;
  failedRequests.length = 0;
  await send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-reduced-motion", value: "reduce" }],
  });
  await navigate("?debugRig=1");
  const rmReady = await waitReady(60000);
  await sleep(1000);
  const rmStart = await petData();
  const rmClips = new Set([rmStart?.rigClip || ""]);
  let rmSpeed = 0;
  let rmWind = 0;
  for (let i = 0; i < 24; i++) {
    await sleep(500);
    const d = await petData();
    if (!d) continue;
    rmClips.add(d.rigClip || "");
    rmSpeed = Math.max(rmSpeed, Math.abs(parseFloat(d.rigLocoSpeed || "0")));
    rmWind = Math.max(rmWind, Math.abs(parseFloat(d.rigWindSpeed || "0")));
  }
  const rmClipsArr = [...rmClips];
  const rmStable = rmClipsArr.every((c) => c === "idle_breath" || c === "idle_bored");
  result.reducedMotion = {
    ready: Boolean(rmReady),
    clips: rmClipsArr,
    stable: rmStable,
    speed: rmSpeed,
    wind: rmWind,
    errors: [...consoleErrors, ...failedRequests],
  };
  const rmPass =
    Boolean(rmReady) &&
    rmStable &&
    rmSpeed === 0 &&
    rmWind === 0 &&
    consoleErrors.length === 0 &&
    failedRequests.length === 0;

  // --- Móvil ----------------------------------------------------------
  consoleErrors.length = 0;
  failedRequests.length = 0;
  await send("Emulation.setEmulatedMedia", { features: [] });
  await send("Emulation.setDeviceMetricsOverride", {
    width: 390,
    height: 844,
    deviceScaleFactor: 2,
    mobile: true,
  });
  await navigate("?debugRig=1");
  const mobileReady = await waitReady(60000);
  await sleep(1200);
  const mobileLayout = await evalJs(`(() => {
    const q = (s) => document.querySelector(s);
    const rect = (s) => {
      const e = q(s);
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
    };
    return {
      viewport: {
        w: innerWidth, h: innerHeight,
        scrollW: document.documentElement.scrollWidth,
        scrollH: document.documentElement.scrollHeight,
      },
      overflow: document.documentElement.scrollWidth > innerWidth + 1 || document.documentElement.scrollHeight > innerHeight + 1,
      stage: rect('.pet-stage'),
      frame: rect('.pet-home-anchor'),
      actor: rect('.pet-roam-actor'),
      chat: rect('.chat-column'),
      composer: rect('.composer-panel'),
      action: q('.pet-stage')?.dataset.action,
    };
  })()`);
  await screenshot("mobile");
  result.mobile = {
    ready: Boolean(mobileReady),
    layout: mobileLayout,
    errors: [...consoleErrors, ...failedRequests],
  };
  const mobilePass =
    Boolean(mobileReady) &&
    !mobileLayout?.overflow &&
    (mobileLayout?.frame?.w ?? 0) > 100 &&
    consoleErrors.length === 0 &&
    failedRequests.length === 0;

  result.consoleErrors = [...new Set([...result.desktop.errors, ...result.reducedMotion.errors, ...result.mobile.errors])];
  result.pass = Boolean(desktopPass && rmPass && mobilePass);
  ws.close();
} catch (error) {
  result.error = String(error?.stack || error);
} finally {
  try {
    chrome.kill("SIGKILL");
  } catch {}
  if (OUT_DIR) {
    try {
      fs.mkdirSync(OUT_DIR, { recursive: true });
      fs.writeFileSync(path.join(OUT_DIR, "summary.json"), JSON.stringify(result, null, 2));
    } catch {}
  }
}
console.log(JSON.stringify(result, null, 2));
process.exit(result.pass ? 0 : 1);
