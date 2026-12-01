// Check a rendered deck for layout problems and take a screenshot of every
// slide, by driving a headless Chrome (or Edge) over the DevTools protocol.
//
//     node tools/check_deck.mjs <deck>                   # dark theme, all slides
//     node tools/check_deck.mjs <deck> --light           # light theme
//     node tools/check_deck.mjs <deck> --slides 3,7-9    # only some slides
//     node tools/check_deck.mjs <deck> --shots DIR       # also save NN.png per slide
//
// <deck> is a directory name under lecture/ (e.g. 08_parallel_io) or a path to
// the rendered .html; render it first. Each slide is shown at 1280x720, i.e. at
// the deck's own size, and measured in slide pixels:
//
//   OVERFLOW   content reaches into the footer (or below the slide)
//   WIDE       content sticks out on the right
//   ASIDE      an .aside is covered by the content above it
//   SCROLL     a code block needs a scrollbar
//   BROKEN     an image failed to load
//   small:N    the smallest text on the slide is N px (body text is 30 px)
//
// Exit status is 1 if any slide has one of the first five problems.
// Needs Node 22+ (built-in WebSocket and fetch) and nothing from npm. Set
// CHROME to the browser binary if it is not found automatically.

import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const W = 1280, H = 720;

function usage(msg) {
  if (msg) console.error(msg);
  console.error("usage: node tools/check_deck.mjs <deck> [--light] [--slides 3,7-9] [--shots DIR]");
  process.exit(2);
}

function parseArgs(argv) {
  const a = { theme: "dark", slides: null, shots: null, deck: null };
  for (let i = 0; i < argv.length; i++) {
    const v = argv[i];
    if (v === "--light") a.theme = "light";
    else if (v === "--dark") a.theme = "dark";
    else if (v === "--slides") a.slides = argv[++i];
    else if (v === "--shots") a.shots = argv[++i];
    else if (v.startsWith("--")) usage("unknown option " + v);
    else a.deck = v;
  }
  if (!a.deck) usage();
  if (a.slides) {
    const set = new Set();
    for (const part of a.slides.split(",")) {
      const [lo, hi] = part.split("-").map(Number);
      for (let n = lo; n <= (hi || lo); n++) set.add(n);
    }
    a.slides = set;
  }
  return a;
}

function deckHtml(deck) {
  if (deck.endsWith(".html")) return resolve(deck);
  const name = deck.replace(/[\\/]+$/, "").split(/[\\/]/).pop();
  return join(ROOT, "lecture", name, name + ".html");
}

function findBrowser() {
  const c = [process.env.CHROME,
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"];
  const hit = c.find((p) => p && existsSync(p));
  if (!hit) usage("no Chrome/Edge found; set CHROME to the browser binary");
  return hit;
}

function launch(bin, profile) {
  const proc = spawn(bin, ["--headless=new", "--remote-debugging-port=0",
    "--user-data-dir=" + profile, "--no-first-run", "--no-default-browser-check",
    "--disable-extensions", "--hide-scrollbars", "--allow-file-access-from-files",
    "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  return new Promise((ok, fail) => {
    let buf = "";
    const t = setTimeout(() => fail(new Error("browser did not start")), 30000);
    proc.stderr.on("data", (d) => {
      buf += d;
      const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) { clearTimeout(t); ok({ proc, ws: m[1] }); }
    });
    proc.on("exit", () => fail(new Error("browser exited:\n" + buf)));
  });
}

// minimal DevTools protocol client: one socket, flat sessions
function cdp(url) {
  const ws = new WebSocket(url);
  let id = 0;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { ok, fail } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? fail(new Error(msg.error.message)) : ok(msg.result);
    }
  };
  const send = (method, params = {}, sessionId) => new Promise((ok, fail) => {
    const n = ++id;
    pending.set(n, { ok, fail });
    ws.send(JSON.stringify({ id: n, method, params, sessionId }));
  });
  return new Promise((ok) => { ws.onopen = () => ok({ send, close: () => ws.close() }); });
}

// Runs inside the page: go to slide i and measure it, in slide pixels.
const MEASURE = `async (i) => {
  const s = Reveal.getSlides()[i];
  const ix = Reveal.getIndices(s);
  Reveal.slide(ix.h, ix.v);
  await new Promise((r) => setTimeout(r, 300));
  await Promise.all([...s.querySelectorAll("img")].map((im) => im.complete ? 0 :
    new Promise((r) => { im.addEventListener("load", r); im.addEventListener("error", r); setTimeout(r, 4000); })));
  await document.fonts.ready;
  // formulas change size while MathJax typesets them
  if (window.MathJax && MathJax.Hub && MathJax.Hub.Queue)
    await new Promise((r) => { MathJax.Hub.Queue(r); setTimeout(r, 5000); });
  // relative to the slide area, not the <section>: title and section slides
  // are vertically centred inside it
  const sc = Reveal.getScale(), sb = document.querySelector(".reveal .slides").getBoundingClientRect();
  const Y = (v) => (v - sb.top) / sc, X = (v) => (v - sb.left) / sc;
  const foot = document.querySelector(".reveal .footer");
  const footerTop = foot && foot.textContent.trim() ? Y(foot.getBoundingClientRect().top) : ${H};
  let bottom = 0, right = 0, minFont = Infinity;
  for (const e of s.querySelectorAll("*")) {
    if (e.closest(".aside, aside, .notes, script, style")) continue;
    const cs = getComputedStyle(e);
    if (cs.display === "none" || cs.visibility === "hidden") continue;
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    bottom = Math.max(bottom, Y(r.bottom));
    right = Math.max(right, X(r.right));
    const ownText = [...e.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim());
    if (ownText) minFont = Math.min(minFont, parseFloat(cs.fontSize));
  }
  const asides = [...s.querySelectorAll(".aside, aside")].filter((a) => a.getBoundingClientRect().height);
  const asideTop = asides.length ? Math.min(...asides.map((a) => Y(a.getBoundingClientRect().top))) : null;
  const scroll = [...s.querySelectorAll("pre")].filter((p) => {
    const c = p.querySelector("code") || p;
    return c.scrollHeight > c.clientHeight + 2 || c.scrollWidth > c.clientWidth + 2;
  }).length;
  const broken = [...s.querySelectorAll("img")].filter((im) => !im.naturalWidth).map((im) => im.getAttribute("src"));
  const h = s.querySelector("h1, h2");
  return { title: h ? h.textContent.trim() : "", bottom, right, footerTop, asideTop,
           scroll, broken, minFont: isFinite(minFont) ? minFont : null };
}`;

async function main() {
  const a = parseArgs(process.argv.slice(2));
  const html = deckHtml(a.deck);
  if (!existsSync(html)) usage("not found: " + html + " (render the deck first)");
  if (a.shots) mkdirSync(a.shots, { recursive: true });

  const profile = mkdtempSync(join(tmpdir(), "check-deck-"));
  const { proc, ws } = await launch(findBrowser(), profile);
  let failed = 0;
  try {
    const c = await cdp(ws);
    const { targetId } = await c.send("Target.createTarget", { url: "about:blank" });
    const { sessionId } = await c.send("Target.attachToTarget", { targetId, flatten: true });
    const S = (m, p) => c.send(m, p, sessionId);
    await S("Page.enable");
    await S("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    const url = pathToFileURL(html).href + "?theme=" + a.theme;
    await S("Page.navigate", { url });
    const evaluate = async (expr) => {
      const r = await S("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || "page error");
      return r.result.value;
    };
    for (let t = 0; ; t++) {
      if (await evaluate("typeof Reveal !== 'undefined' && Reveal.isReady && Reveal.isReady()")) break;
      if (t > 300) throw new Error("deck did not become ready: " + url);
      await new Promise((r) => setTimeout(r, 100));
    }
    const total = await evaluate("Reveal.getSlides().length");
    // the slide fits between the top margin and the footer; leave a hair of air
    for (let i = 0; i < total; i++) {
      const n = i + 1;
      if (a.slides && !a.slides.has(n)) continue;
      const m = await evaluate("(" + MEASURE + ")(" + i + ")");
      const flags = [];
      if (m.bottom > Math.min(m.footerTop, H) - 2) flags.push("OVERFLOW");
      if (m.right > W + 1) flags.push("WIDE");
      if (m.asideTop !== null && m.asideTop < m.bottom - 1) flags.push("ASIDE");
      if (m.scroll) flags.push("SCROLL");
      if (m.broken.length) flags.push("BROKEN " + m.broken.join(" "));
      if (flags.length) failed++;
      if (m.minFont !== null && m.minFont < 18) flags.push("small:" + Math.round(m.minFont));
      console.log("%s  bottom %s/%s  %s%s", String(n).padStart(3), String(Math.round(m.bottom)).padStart(4),
                  Math.round(Math.min(m.footerTop, H)), m.title.slice(0, 48).padEnd(48),
                  flags.length ? "  " + flags.join(" ") : "");
      if (a.shots) {
        const shot = await S("Page.captureScreenshot", { format: "png" });
        writeFileSync(join(a.shots, String(n).padStart(2, "0") + ".png"), Buffer.from(shot.data, "base64"));
      }
    }
    c.close();
  } finally {
    proc.kill();
    try { rmSync(profile, { recursive: true, force: true }); } catch { /* browser may still hold it */ }
  }
  console.log(failed ? `\n${failed} slide(s) with layout problems` : "\nno layout problems");
  process.exit(failed ? 1 : 0);
}

main().catch((e) => { console.error(e.message || e); process.exit(2); });
