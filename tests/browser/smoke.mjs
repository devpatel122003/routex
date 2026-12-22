// Browser smoke test for the RouteX map (opt-in; needs Node + Playwright + Chromium).
//   node tests/browser/smoke.mjs                 # starts python app.py itself
//   SCREENSHOTS=docs/screenshots node tests/browser/smoke.mjs
// Covers: selecting a route, closing a hub, switching objective, cancelling a
// trace, comparing two algorithms, keyboard focus, reduced motion, share links,
// and layout at 390 px and 1440 px.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const PORT = process.env.ROUTEX_PORT || "5077";
const BASE = `http://127.0.0.1:${PORT}`;
const SHOTS = process.env.SCREENSHOTS;
const PY = process.env.PYTHON || "python";
if (SHOTS) mkdirSync(SHOTS, { recursive: true });

let passed = 0;
const results = [];
async function check(name, fn) {
  try { await fn(); passed++; results.push(`PASS ${name}`); }
  catch (e) { results.push(`FAIL ${name}: ${e.message.split("\n")[0]}`); }
}

const server = spawn(PY, ["app.py"], { env: { ...process.env, ROUTEX_PORT: PORT }, stdio: "ignore" });
const stop = () => { try { server.kill("SIGTERM"); } catch {} };
process.on("exit", stop);

async function waitForServer() {
  for (let i = 0; i < 100; i++) {
    try { if ((await fetch(`${BASE}/healthz`)).ok) return; } catch {}
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("server did not start");
}

const settle = (page) => page.waitForFunction(() => /Replay finished|route:|dead end|no feasible/.test(document.getElementById("status").textContent) && !document.getElementById("results").hasAttribute("aria-busy"));

async function main() {
  await waitForServer();
  const browser = await chromium.launch();
  const desk = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: SHOTS ? 2 : 1 });
  const page = await desk.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));

  await check("initial load renders the exact route from the server trace", async () => {
    await page.goto(BASE + "/");
    await page.waitForFunction(() => document.querySelectorAll("#itinerary li").length === 2);
    assert.match(await page.textContent("#status"), /A → B → D/);
    assert.equal(await page.locator("#map-a svg line.route").count() > 0, true);
  });

  await check("table and map stay in sync: hovering a row outlines its path", async () => {
    await page.hover("#compare-table tr[data-alg=dijkstra]");
    assert.equal(await page.locator("#map-a line.hl").count(), 2);
    await page.mouse.move(5, 5);
    assert.equal(await page.locator("#map-a line.hl").count(), 0);
  });

  await check("other options: Yen alternatives and the fare/legs front", async () => {
    await page.waitForFunction(() => /Hover or focus an option/.test(document.getElementById("options-note").textContent));
    const alts = await page.locator("#alternatives li").allTextContents();
    assert.equal(alts.length, 2, alts.join(" | ")); // only two loopless A→D routes exist
    assert.match(alts[0], /A → B → D: 898\.1 km/);
    const front = await page.locator("#pareto li").allTextContents();
    assert.deepEqual(front.map((t) => t.split(":")[0]), ["7.00 SYN with 2 leg(s)"]);
    await page.locator("#alternatives li").nth(1).focus();
    assert.equal(await page.locator("#map-a line.hl").count(), 2);
  });

  await check("select a route: greedy hits the dead end at E", async () => {
    await page.selectOption("#speed", "0");
    await page.selectOption("#algorithm", "greedy");
    await page.click("#go");
    await page.waitForFunction(() => /dead end/.test(document.getElementById("status").textContent));
    assert.match(await page.textContent("#explain"), /never backtracks/);
    assert.match(page.url(), /algorithm=greedy/);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/1-greedy-dead-end.png`, fullPage: true });
  });

  await check("close a hub: closing E sends greedy through B", async () => {
    await page.check("input[name=closed][value=E]");
    await page.click("#go");
    await page.waitForFunction(() => /A → B → D/.test(document.getElementById("status").textContent));
    assert.equal(await page.locator("#map-a text", { hasText: "E (closed)" }).count(), 1);
    assert.match(page.url(), /closed=E/);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/2-close-e.png`, fullPage: true });
  });

  await check("share link reproduces the query without JavaScript state", async () => {
    const p2 = await desk.newPage();
    await p2.goto(page.url());
    const row = await p2.textContent("#compare-table tr[data-alg=greedy]");
    assert.match(row, /A → B → D/);
    await p2.close();
  });

  await check("switch objective: lowest fare goes through C for 7 SYN", async () => {
    await page.uncheck("input[name=closed][value=E]");
    await page.selectOption("#objective", "fare");
    assert.equal(await page.inputValue("#algorithm"), "dijkstra"); // greedy is incompatible
    assert.equal(await page.$eval("#algorithm option[value=greedy]", (o) => o.disabled), true);
    await page.click("#go");
    await page.waitForFunction(() => /A → C → D/.test(document.getElementById("status").textContent));
    assert.match(await page.textContent("#stats-a"), /fare 7\.00 SYN/);
  });

  await check("infeasible query explains which legs were filtered", async () => {
    await page.fill("#max_stops", "0");
    await page.click("#go");
    await page.waitForFunction(() => /no feasible route/.test(document.getElementById("status").textContent));
    assert.match(await page.textContent("#explain"), /stop cap/i);
    await page.fill("#max_stops", "");
  });

  await check("unknown airport shows an error with a retry button", async () => {
    await page.fill("#origin", "ZZZ");
    await page.click("#go");
    await page.waitForFunction(() => /Request failed: unknown airport/.test(document.getElementById("status").textContent));
    assert.equal(await page.locator("#status button", { hasText: "Retry" }).count(), 1);
    await page.fill("#origin", "A");
  });

  await check("keyboard: controls show a visible focus ring", async () => {
    await page.focus("#origin");
    await page.keyboard.press("Tab");
    const style = await page.evaluate(() => getComputedStyle(document.activeElement).outlineStyle);
    assert.notEqual(style, "none");
  });

  await check("ALT is offered on stored legs and disabled on the range-only graph", async () => {
    await page.goto(`${BASE}/?graph=fixture&origin=A&destination=D&algorithm=alt`);
    await settle(page);
    assert.match(await page.textContent("#status"), /A → B → D/);
    assert.equal(await page.locator("#compare-table tr[data-alg=alt]").count(), 1);
    await page.goto(`${BASE}/?graph=fixture-range&origin=A&destination=D`);
    await settle(page);
    assert.equal(await page.$eval("#algorithm option[value=alt]", (o) => o.disabled), true);
    assert.equal(await page.locator("#compare-table tr[data-alg=alt]").count(), 0);
    // regression: the page used to miss the API's simulated_legs flag, so range-only
    // legs were drawn solid and the fare panel never said they have no fares
    assert.ok((await page.locator("#map-a line.sim").count()) > 0);
    await page.waitForFunction(() => /Range-only legs have no fares/.test(document.getElementById("pareto").textContent));
  });

  await check("cancel a trace on the 1,000-airport graph", async () => {
    await page.goto(`${BASE}/?graph=synthetic-1000&origin=S022&destination=S971&algorithm=dijkstra`);
    await settle(page);
    await page.selectOption("#speed", "2");
    await page.click("#go");
    await page.waitForFunction(() => /Replaying/.test(document.getElementById("status").textContent));
    await page.waitForTimeout(700);
    await page.locator("body").press("Escape");
    await page.waitForFunction(() => /cancelled/.test(document.getElementById("status").textContent));
    const prog = await page.textContent("#progress");
    assert.match(prog, /dijkstra: \d+ airports expanded/);
    assert.ok(Number(prog.match(/(\d+) airports/)[1]) < 986, "replay stopped before the end");
    assert.equal(await page.locator("#map-a line.route").count() > 0, true, "final route still shown");
    assert.equal(await page.locator("#map-a path.coast").count(), 1, "land outlines drawn");
    assert.equal(await page.isVisible("#land-note"), true);
  });

  await check("compare Dijkstra and A* on the same frozen query", async () => {
    await page.selectOption("#compare", "astar");
    await page.selectOption("#speed", "40");
    await page.click("#go");
    await page.waitForFunction(() => /Replay finished/.test(document.getElementById("status").textContent), null, { timeout: 60000 });
    assert.equal(await page.isVisible("#panel-b"), true);
    const prog = await page.textContent("#progress");
    const [d, a] = [...prog.matchAll(/(\d+) airports expanded/g)].map((m) => Number(m[1]));
    assert.ok(a < d, `A* expanded ${a}, Dijkstra ${d}`);
    const ka = (await page.textContent("#stats-a")).match(/([\d.]+) km/)[1];
    const kb = (await page.textContent("#stats-b")).match(/([\d.]+) km/)[1];
    assert.equal(ka, kb, "same route length");
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/3-compare-1000.png`, fullPage: true });
  });

  await check("no uncaught page errors on desktop", async () => assert.deepEqual(errors, []));

  const phone = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: SHOTS ? 2 : 1, reducedMotion: "reduce" });
  const mp = await phone.newPage();
  await check("390 px phone: no horizontal overflow", async () => {
    await mp.goto(BASE + "/?closed=E");
    await settle(mp);
    const w = await mp.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(w <= 390, `scrollWidth ${w}`);
    if (SHOTS) await mp.screenshot({ path: `${SHOTS}/4-phone-390.png`, fullPage: true });
  });
  await check("reduced motion: replay completes without animation", async () => {
    await mp.selectOption("#speed", "2");
    await mp.click("#go");
    await mp.waitForFunction(() => /Replay finished/.test(document.getElementById("status").textContent), null, { timeout: 3000 });
  });

  const nojs = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 1440, height: 900 } });
  const np = await nojs.newPage();
  await check("without JavaScript the server-rendered SVG and table still work", async () => {
    await np.goto(BASE + "/?closed=E");
    assert.equal(await np.locator("#map-a svg").count(), 1);
    assert.match(await np.textContent("#compare-table"), /dead end|A → B → D/);
  });

  await browser.close();
  stop();
  console.log(results.join("\n"));
  console.log(`${passed}/${results.length} browser checks passed`);
  process.exit(passed === results.length ? 0 : 1);
}

main().catch((e) => { console.error(e); stop(); process.exit(1); });
