// Record docs/demo.gif from the running app (synthetic graphs only).
//
//   python app.py &                       # serve on http://127.0.0.1:5000
//   node scripts/record_demo_gif.mjs      # needs Playwright and ffmpeg
//
// Three real replays, captured in real time with Playwright's video recorder:
//   1. greedy (left) dead-ends at E on the 5-airport teaching graph while
//      Dijkstra (right) finds A -> B -> D
//   2. closing E makes greedy replan through B
//   3. Dijkstra vs A* on the seeded 1,000-airport graph, query S022 -> S689.
//      This pair was picked because its A*/Dijkstra expansion ratio (62 / 284,
//      0.22) sits within the benchmark medians for that graph (0.16-0.21 by
//      distance band, rounded), not because it flatters A*, and because both
//      ends are far from the map's 180-degree seam.
// The caption bar is added to the page only for the recording.
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright"); // global install, as in tests/browser/smoke.mjs

const BASE = process.env.BASE || "http://127.0.0.1:5000";
const OUT = resolve(process.argv[2] || "docs/demo.gif");
const W = 1280, H = 760;

async function caption(page, text) {
  await page.evaluate((t) => {
    let el = document.getElementById("gif-caption");
    if (!el) {
      el = document.createElement("p");
      el.id = "gif-caption";
      el.style.cssText = "font:600 17px system-ui,sans-serif;margin:0 0 8px;padding:8px 12px;" +
        "background:#0b3d66;color:#fff;border-radius:6px";
      const status = document.getElementById("status");
      status.parentNode.insertBefore(el, status);
    }
    el.textContent = t;
  }, text);
}

const statusMatches = (page, re) =>
  page.waitForFunction((src) => new RegExp(src).test(document.getElementById("status").textContent), re.source, { timeout: 60000 });

async function go(page) {
  // forget the previous scene's status so the next wait sees this replay finish
  await page.evaluate(() => { document.getElementById("status").textContent = ""; });
  await page.click("#go");
}

async function main() {
  const dir = mkdtempSync(join(tmpdir(), "routex-gif-"));
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, recordVideo: { dir, size: { width: W, height: H } } });
  const page = await ctx.newPage();
  const t0 = Date.now();

  await page.goto(`${BASE}/?graph=fixture&origin=A&destination=D&algorithm=greedy&compare=dijkstra`);
  await statusMatches(page, /dead end|found|route/);
  const start = (Date.now() - t0) / 1000;
  await caption(page, "1 · Greedy (left) flies toward whatever looks closest and gets stuck at E; Dijkstra finds A → B → D");
  await page.selectOption("#speed", "2");
  await go(page);
  await statusMatches(page, /Replay finished/);
  await page.waitForTimeout(2200);

  await caption(page, "2 · Close airport E: the query changes, and greedy now replans through B");
  await page.check("input[name=closed][value=E]");
  await go(page);
  await statusMatches(page, /Replay finished/);
  await page.waitForTimeout(2200);

  await page.goto(`${BASE}/?graph=synthetic-1000&origin=S022&destination=S689&algorithm=dijkstra&compare=astar`);
  await statusMatches(page, /route/);
  await caption(page, "3 · 1,000 seeded airports: same route; A* expands 62 airports, Dijkstra 284");
  await page.selectOption("#speed", "40");
  await go(page);
  await statusMatches(page, /Replay finished/);
  await page.waitForTimeout(2800);

  const box = await page.evaluate(() => {
    const a = document.getElementById("gif-caption").getBoundingClientRect();
    const b = document.getElementById("progress").getBoundingClientRect();
    const p = document.getElementById("panels").getBoundingClientRect();
    return { x: Math.floor(p.left) - 8, y: Math.floor(a.top) - 8, w: Math.ceil(p.width) + 16, h: Math.ceil(b.bottom - a.top) + 16 };
  });
  await ctx.close();
  await browser.close();
  const video = join(dir, readdirSync(dir).find((f) => f.endsWith(".webm")));
  const crop = `crop=${box.w}:${box.h}:${box.x}:${box.y}`;
  const filters = `${crop},fps=8,scale=780:-1:flags=lanczos`;
  const run = (args) => {
    const r = spawnSync("ffmpeg", ["-loglevel", "error", "-y", ...args], { stdio: "inherit" });
    if (r.status) throw new Error(`ffmpeg failed: ${args.join(" ")}`);
  };
  const palette = join(dir, "palette.png");
  run(["-ss", String(start), "-i", video, "-vf", `${filters},palettegen=max_colors=64:stats_mode=diff`, palette]);
  run(["-ss", String(start), "-i", video, "-i", palette, "-lavfi", `${filters} [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`, OUT]);
  rmSync(dir, { recursive: true, force: true });
  console.log(`wrote ${OUT} (crop ${box.w}x${box.h} at ${box.x},${box.y})`);
}

main().catch((e) => { console.error(e); process.exit(1); });
