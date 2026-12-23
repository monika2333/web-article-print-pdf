import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import net from 'node:net';
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';

// Headless-Chrome PDF printer over the DevTools protocol (no npm deps).
// Usage: node render.mjs <config.json>
// Config: { html, output, displayHeaderFooter?, footerTemplate?, headerTemplate?,
//           margin?: {top,bottom,left,right} in mm/cm/in numbers,
//           preferCSSPageSize?, outline?, tagged?, pageRanges?, scale? }
// Notes:
//  - Node 22+ supplies global WebSocket/fetch; Node 24 was used in the original run.
//  - Wait for document.fonts.check() for every family, not just fonts.ready.
//  - CSS @page margins are used when preferCSSPageSize=true and margins are 0.
//  - Header/footer templates use Chrome print CSS px; pageNumber/totalPages are
//    substituted by Chrome.

const configPath = process.argv[2];
if (!configPath) {
  console.error('Usage: node render.mjs <config.json>');
  process.exit(2);
}
const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));
const chromePath =
  cfg.chrome ||
  process.env.CHROME_PATH ||
  [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/microsoft-edge',
  ].find((p) => fs.existsSync(p));
if (!chromePath) {
  throw new Error('No Chrome/Edge executable found. Set CHROME_PATH or config.chrome.');
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.on('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const p = srv.address().port;
      srv.close(() => resolve(p));
    });
  });
}

const port = await freePort();
const userDir = fs.mkdtempSync(path.join(os.tmpdir(), 'article-print-chrome-'));
const chrome = spawn(
  chromePath,
  [
    '--headless=new',
    '--disable-gpu',
    '--disable-extensions',
    '--disable-background-networking',
    '--disable-component-update',
    '--disable-default-apps',
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-scrollbars',
    '--mute-audio',
    '--allow-file-access-from-files',
    '--force-color-profile=srgb',
    '--font-render-hinting=none',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${userDir}`,
    'about:blank',
  ],
  { stdio: ['ignore', 'ignore', 'pipe'] }
);
let chromeErr = '';
chrome.stderr.on('data', (d) => {
  chromeErr += d.toString();
});

async function waitForVersion() {
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (res.ok) return await res.json();
    } catch {}
    await sleep(150);
  }
  throw new Error(`Chrome did not start.\n${chromeErr}`);
}

let ws;
let cdpSend;
try {
  const version = await waitForVersion();
  ws = new WebSocket(version.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true });
    ws.addEventListener('error', reject, { once: true });
  });

  let nextId = 0;
  const pending = new Map();
  const listeners = new Map();
  ws.addEventListener('message', (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id) {
      const p = pending.get(msg.id);
      if (!p) return;
      pending.delete(msg.id);
      if (msg.error) p.reject(new Error(JSON.stringify(msg.error)));
      else p.resolve(msg.result);
      return;
    }
    const list = listeners.get(msg.method);
    if (list) for (const fn of [...list]) fn(msg.params, msg.sessionId);
  });
  function send(method, params = {}, sessionId) {
    return new Promise((resolve, reject) => {
      const id = ++nextId;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
    });
  }
  cdpSend = send;
  function once(method, sessionId, timeout = 30000) {
    return new Promise((resolve, reject) => {
      const key = method;
      const entry = (params, sid) => {
        if (sid !== sessionId) return;
        cleanup();
        resolve(params);
      };
      const timer = setTimeout(() => {
        cleanup();
        reject(new Error(`Timeout waiting for ${method}`));
      }, timeout);
      const cleanup = () => {
        clearTimeout(timer);
        const list = listeners.get(key) || [];
        listeners.set(key, list.filter((f) => f !== entry));
      };
      listeners.set(key, [...(listeners.get(key) || []), entry]);
    });
  }

  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Page.enable', {}, sessionId);
  await send('Runtime.enable', {}, sessionId);
  await send('Emulation.setEmulatedMedia', { media: 'print' }, sessionId);

  const fileURL = pathToFileURL(path.resolve(cfg.html)).href;
  const load = once('Page.loadEventFired', sessionId, 45000);
  await send('Page.navigate', { url: fileURL }, sessionId);
  await load;

  // Wait for webfonts, images, and layout to settle.
  let ready = false;
  for (let i = 0; i < 120; i++) {
    const { result } = await send(
      'Runtime.evaluate',
      {
        expression: `(async () => {
          const families = ['Source Serif 4', 'Newsreader', 'Inter', 'IBM Plex Mono'];
          for (const fam of families) {
            try {
              await document.fonts.load('400 10pt "' + fam + '"', 'Everything continues 0123456789');
              await document.fonts.load('italic 400 10pt "' + fam + '"', 'in 2027 so much');
            } catch (e) {}
          }
          try { await document.fonts.ready; } catch (e) {}
          const imgs = Array.from(document.images);
          imgs.forEach((im) => { try { im.decode && im.decode(); } catch (e) {} });
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          return {
            state: document.readyState,
            fonts: document.fonts ? document.fonts.status : 'n/a',
            fontFaces: document.fonts ? document.fonts.size : 0,
            images: imgs.length,
            failed: imgs.filter((im) => !im.complete || !im.naturalWidth).map((im) => im.getAttribute('src')),
            height: document.documentElement.scrollHeight,
            title: document.title,
            checks: Object.fromEntries(families.map((fam) => [fam, document.fonts.check('10pt "' + fam + '"', 'Everything 0123')])),
            fontStatus: Array.from(document.fonts).map((f) => f.family + ':' + f.status)
          };
        })()`,
        awaitPromise: true,
        returnByValue: true,
      },
      sessionId
    );
    const val = result.value;
    if (
      val &&
      val.state === 'complete' &&
      val.fonts === 'loaded' &&
      val.failed.length === 0 &&
      val.checks &&
      Object.values(val.checks).every(Boolean)
    ) {
      ready = true;
      console.log(
        `[render] ready: title=${JSON.stringify(val.title)} fonts=${val.fontFaces} checks=${JSON.stringify(val.checks)} images=${val.images} layoutHeight=${val.height}px`
      );
      break;
    }
    await sleep(250);
  }
  if (!ready) {
    const debug = await send('Runtime.evaluate', {
      expression: `JSON.stringify({readyState: document.readyState, fontStatus: Array.from(document.fonts).map(f => [f.family, f.status]), imageFailures: Array.from(document.images).filter(i => !i.complete || !i.naturalWidth).map(i => i.getAttribute('src'))})`,
      returnByValue: true,
    }, sessionId);
    throw new Error('Page did not become fully ready (fonts/images failed): ' + (debug.result && debug.result.value));
  }
  await sleep(350);

  const margin = cfg.margin || { top: 0, bottom: 0, left: 0, right: 0 };
  function inches(v) {
    if (typeof v === 'number') return v;
    const m = String(v).trim().match(/^(-?[\d.]+)\s*(mm|cm|in|px)?$/);
    if (!m) throw new Error(`Bad margin value: ${v}`);
    const n = parseFloat(m[1]);
    const u = m[2] || 'in';
    if (u === 'mm') return n / 25.4;
    if (u === 'cm') return n / 2.54;
    if (u === 'px') return n / 96;
    return n;
  }
  const printParams = {
    printBackground: true,
    preferCSSPageSize: cfg.preferCSSPageSize !== false,
    displayHeaderFooter: Boolean(cfg.displayHeaderFooter),
    headerTemplate: cfg.headerTemplate || '<span></span>',
    footerTemplate: cfg.footerTemplate || '<span></span>',
    marginTop: inches(margin.top),
    marginBottom: inches(margin.bottom),
    marginLeft: inches(margin.left),
    marginRight: inches(margin.right),
    generateTaggedPDF: cfg.tagged !== false,
    generateDocumentOutline: cfg.outline !== false,
  };
  if (cfg.pageRanges) printParams.pageRanges = cfg.pageRanges;
  if (cfg.scale) printParams.scale = cfg.scale;
  if (cfg.paperWidth) printParams.paperWidth = cfg.paperWidth;
  if (cfg.paperHeight) printParams.paperHeight = cfg.paperHeight;
  if (cfg.landscape) printParams.landscape = cfg.landscape;

  const result = await send('Page.printToPDF', printParams, sessionId);
  fs.mkdirSync(path.dirname(path.resolve(cfg.output)), { recursive: true });
  fs.writeFileSync(cfg.output, Buffer.from(result.data, 'base64'));
  console.log(`[render] wrote ${cfg.output} (${fs.statSync(cfg.output).size} bytes)`);
} finally {
  try {
    if (cdpSend) await cdpSend('Browser.close').catch(() => {});
  } catch {}
  try {
    if (ws && ws.readyState === WebSocket.OPEN) ws.close();
  } catch {}
  try {
    chrome.kill();
  } catch {}
  await sleep(200);
  try {
    fs.rmSync(userDir, { recursive: true, force: true });
  } catch {}
}
