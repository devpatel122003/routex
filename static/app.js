/* RouteX map client. No build step, no external requests.
 * The search runs once on the server (its timing is reported from there);
 * this file only replays the saved trace, so animation speed never changes
 * the measured search time. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const SVGNS = "http://www.w3.org/2000/svg";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const BATCH = 2000;
  const W = 640, H = 360, PAD = 36;
  let graph = null;     // {name, airports, legs, simulated, byId, legKm}
  let session = null;   // current replay

  // ---------------------------------------------------------------- query
  const compatible = (alg, obj) =>
    (alg === "bfs") === (obj === "legs") &&
    !(alg === "greedy" && obj !== "distance") &&
    !(alg === "bidijkstra" && obj === "legs") &&
    !(alg === "alt" && (obj === "legs" || (graph && graph.simulated)));

  function readForm() {
    const f = $("query");
    const closed = [...f.querySelectorAll("input[name=closed]:checked")].map((x) => x.value);
    const csv = $("closed_csv");
    if (csv) csv.value.split(",").map((s) => s.trim()).filter(Boolean).forEach((c) => closed.push(c));
    const ms = $("max_stops").value.trim();
    return {
      graph: $("graph").value, origin: $("origin").value.trim(), destination: $("destination").value.trim(),
      objective: $("objective").value, algorithm: $("algorithm").value, compare: $("compare").value,
      range: Number($("range").value), max_stops: ms === "" ? null : Number(ms), closed: [...new Set(closed)].sort(),
    };
  }

  function shareURL(q) {
    const p = new URLSearchParams();
    for (const k of ["graph", "origin", "destination", "objective", "algorithm", "compare", "range"]) if (q[k] !== "") p.set(k, q[k]);
    if (q.max_stops !== null) p.set("max_stops", q.max_stops);
    q.closed.forEach((c) => p.append("closed", c));
    return `${location.pathname}?${p}`;
  }

  function syncOptions() {
    const obj = $("objective").value;
    for (const sel of [$("algorithm"), $("compare")]) {
      for (const o of sel.options) if (o.value) o.disabled = !compatible(o.value, obj);
      if (sel.value && !compatible(sel.value, obj)) {
        sel.value = sel.id === "compare" ? "" : (obj === "legs" ? "bfs" : "dijkstra");
      }
    }
  }

  // ---------------------------------------------------------------- projection
  const GLOBAL_GAP = 40; // degrees; keep in step with routex/viz.py
  const wrap = (l) => ((((l + 180) % 360) + 360) % 360) - 180;
  function centreLon(lons) {
    const xs = lons.map(wrap).sort((a, b) => a - b);
    let best = [xs[0] + 360 - xs[xs.length - 1], xs[xs.length - 1]];
    for (let i = 1; i < xs.length; i++) if (xs[i] - xs[i - 1] > best[0]) best = [xs[i] - xs[i - 1], xs[i - 1]];
    if (best[0] < GLOBAL_GAP) return 0;                  // whole-globe data: keep the seam in the Pacific
    return wrap(best[1] + best[0] / 2 + 180);
  }
  function projection(coords) {
    const c = centreLon(coords.map((p) => p[1]));
    const lon = (l) => wrap(l - c);
    const xs = coords.map((p) => lon(p[1])), ys = coords.map((p) => p[0]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const k = (W - 2 * PAD) / Math.max(x1 - x0, ((y1 - y0) * W) / H, 1e-6);
    const ox = PAD + (W - 2 * PAD - (x1 - x0) * k) / 2, oy = PAD + (H - 2 * PAD - (y1 - y0) * k) / 2;
    const xy = (p) => [ox + (lon(p[1]) - x0) * k, oy + (y1 - p[0]) * k];
    const segs = (a, b) => {
      const la = lon(a[1]), lb = lon(b[1]);
      if (Math.abs(lb - la) <= 180) return [[xy(a), xy(b)]];
      const edge = la > 0 ? 180 : -180;                 // shorter way crosses the seam
      const t = (edge - la) / (lb + (la > 0 ? 360 : -360) - la);
      const y = oy + (y1 - (a[0] + (b[0] - a[0]) * t)) * k;
      return [[xy(a), [ox + (edge - x0) * k, y]], [[ox + (-edge - x0) * k, y], xy(b)]];
    };
    return { xy, segs };
  }

  // ---------------------------------------------------------------- map
  const el = (name, attrs, parent) => {
    const e = document.createElementNS(SVGNS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  };

  function buildMap(container, q, title) {
    container.textContent = "";
    const proj = projection(graph.airports.map((a) => [a[1], a[2]]));
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": title });
    const landLayer = el("g", { class: "land", "aria-hidden": "true" }, svg);
    const legLayer = el("g", {}, svg), nodeLayer = el("g", {}, svg), routeLayer = el("g", {}, svg);
    const hlLayer = el("g", {}, svg);
    if (graph.airports.length > 60 && land) drawLand(landLayer, proj);
    const legs = new Map(), nodes = new Map();
    const addLeg = (a, b, layer = legLayer) => {
      const key = `${a}>${b}`;
      if (legs.has(key)) return legs.get(key);
      const lines = proj.segs(graph.byId.get(a), graph.byId.get(b)).map(([[x1, y1], [x2, y2]]) =>
        el("line", { x1, y1, x2, y2, class: `leg${graph.simulated ? " sim" : ""}` }, layer));
      legs.set(key, lines);
      return lines;
    };
    if (graph.legs.length <= 8000) graph.legs.forEach(([a, b]) => addLeg(a, b));
    const small = graph.airports.length <= 60;
    if (!small) svg.classList.add("dense");
    const closed = new Set(q.closed);
    for (const [id, lat, lon] of graph.airports) {
      const [x, y] = proj.xy([lat, lon]);
      if (closed.has(id)) {
        el("path", { d: `M${x - 6} ${y - 6}l12 12m0 -12l-12 12`, class: "closed-mark" }, nodeLayer);
      } else {
        nodes.set(id, el("circle", { cx: x, cy: y, r: small ? 5 : 2.5, class: "node" }, nodeLayer));
      }
      if (small || closed.has(id) || id === q.origin || id === q.destination) {
        const t = el("text", { x: x + 7, y: y - 7, class: "lbl" }, nodeLayer);
        t.textContent = id + (closed.has(id) ? " (closed)" : "");
      }
    }
    container.appendChild(svg);
    return {
      svg, legs, nodes,
      highlight(ids) {
        hlLayer.textContent = "";
        for (let i = 0; ids && i + 1 < ids.length; i++) {
          proj.segs(graph.byId.get(ids[i]), graph.byId.get(ids[i + 1])).forEach(([[x1, y1], [x2, y2]]) =>
            el("line", { x1, y1, x2, y2, class: "leg hl" }, hlLayer));
        }
      },
      reset() {
        svg.querySelectorAll(".rejected,.relaxed,.visited,.onroute").forEach((e) => e.classList.remove("rejected", "relaxed", "visited", "onroute"));
        routeLayer.textContent = "";
      },
      mark(a, b, cls) { (addLeg(a, b)).forEach((l) => { if (cls === "relaxed" && l.classList.contains("rejected")) return; l.classList.add(cls); }); },
      visit(id) { nodes.get(id)?.classList.add("visited"); },
      route(ids) {
        routeLayer.textContent = "";
        for (let i = 0; i + 1 < ids.length; i++) {
          proj.segs(graph.byId.get(ids[i]), graph.byId.get(ids[i + 1])).forEach(([[x1, y1], [x2, y2]]) =>
            el("line", { x1, y1, x2, y2, class: `leg route${graph.simulated ? " sim" : ""}` }, routeLayer));
        }
        ids.forEach((id) => nodes.get(id)?.classList.add("onroute"));
        if (!small) [ids[0], ids[ids.length - 1]].forEach((id) => {
          const [x, y] = proj.xy(graph.byId.get(id));
          el("text", { x: x + 6, y: y - 6, class: "lbl" }, routeLayer).textContent = id;
        });
      },
    };
  }

  // ---------------------------------------------------------------- data
  async function api(url, body, signal) {
    const res = await fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal } : { signal });
    const data = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
    if (!res.ok) throw new Error(data.detail ? `${data.error}: ${data.detail}` : data.error || `HTTP ${res.status}`);
    return data;
  }

  // Natural Earth 1:110m land outlines (public domain), drawn as strokes only so a
  // ring that crosses the projection seam is simply broken, never filled wrongly.
  let land = null;
  async function loadLand() {
    if (land !== null) return land;
    try { land = (await api("/geo/land-110m.json")).rings; } catch { land = false; }
    return land;
  }
  function drawLand(layer, proj) {
    let d = "";
    for (const ring of land) {
      let prev = null;
      for (const [lon, lat] of ring) {
        const [x, y] = proj.xy([lat, lon]);
        d += (prev === null || Math.abs(x - prev) > W / 2 ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1);
        prev = x;
      }
    }
    el("path", { d, class: "coast" }, layer);
  }

  async function loadGraph(name) {
    if (graph && graph.name === name) return graph;
    const g = await api(`/v1/graphs/${encodeURIComponent(name)}`);
    g.simulated = Boolean(g.simulated_legs); // the API's name; the rest of this file says simulated
    g.byId = new Map(g.airports.map((a) => [a[0], [a[1], a[2]]]));
    g.legKm = new Map(g.legs.map(([a, b, km, f]) => [`${a}>${b}`, { km, f }]));
    graph = g;
    syncOptions(); // some algorithms depend on the graph (ALT needs stored legs)
    return g;
  }

  // ---------------------------------------------------------------- replay
  function setStatus(text, isError) {
    const s = $("status");
    s.textContent = text;
    s.classList.toggle("error", !!isError);
  }

  function describe(r) {
    if (!r.itinerary || !r.itinerary.length) return `${r.error} · expanded ${r.expanded} · ${r.edges_examined} legs examined · ${r.elapsed_ms.toFixed(2)} ms on server`;
    const cost = r.cost === null || r.cost === undefined ? "fare n/a" : `fare ${r.cost.toFixed(2)} ${r.fare_currency || ""}`;
    const fb = r.fallback_reason ? ` · ${r.fallback_reason}` : "";
    return `${r.distance.toFixed(1)} km · ${r.stops} stop(s) · ${cost} · expanded ${r.expanded} · ${r.edges_examined} legs examined · ${r.elapsed_ms.toFixed(2)} ms on server${fb}`;
  }

  function renderItinerary(r) {
    const ol = $("itinerary");
    ol.textContent = "";
    $("explain").textContent = r.itinerary && r.itinerary.length ? "" : (r.explanation || r.error || "");
    const ids = r.itinerary || [];
    if (ids.length === 1) { const li = document.createElement("li"); li.textContent = `${ids[0]}: origin and destination are the same airport.`; ol.appendChild(li); }
    for (let i = 0; i + 1 < ids.length; i++) {
      const leg = graph.legKm.get(`${ids[i]}>${ids[i + 1]}`);
      const li = document.createElement("li");
      li.textContent = `${ids[i]} → ${ids[i + 1]}` + (leg ? `, ${leg.km.toFixed(1)} km` + (leg.f !== null ? `, fare ${leg.f} ${graph.fare_currency || ""}` : "") : graph.simulated ? ", simulated leg" : "");
      ol.appendChild(li);
    }
  }

  function makeTrack(panel, alg, data) {
    return { panel, alg, result: data.result, tid: data.trace_id, events: data.trace.events.slice(),
      done: data.trace.done, truncated: data.trace.truncated, total: data.trace.total, cursor: 0, expansions: 0, finished: false };
  }

  // Apply one expansion (and the relax/reject events that follow it).
  function stepTrack(t) {
    if (t.finished) return false;
    let applied = 0;
    while (t.cursor < t.events.length) {
      const ev = t.events[t.cursor];
      if (ev[0] === "expand" && applied > 0) break;
      t.cursor++; applied++;
      if (ev[0] === "expand") { t.panel.visit(ev[1]); t.expansions++; }
      else if (ev[0] === "reject") t.panel.mark(ev[1], ev[2], "rejected");
      else t.panel.mark(ev[1], ev[2], "relaxed");
    }
    if (t.cursor >= t.events.length && t.done) finishTrack(t);
    return applied > 0;
  }

  function finishTrack(t) {
    if (t.finished) return;
    t.finished = true;
    if (t.result.itinerary && t.result.itinerary.length) t.panel.route(t.result.itinerary);
  }

  async function prefetch(t, signal) {
    while (!t.done && !signal.aborted) {
      const b = await api(`/v1/trace/${t.tid}?offset=${t.events.length}&limit=${BATCH}`, null, signal);
      t.events.push(...b.events);
      t.done = b.done;
    }
  }

  function progress() {
    if (!session) return;
    $("progress").textContent = session.tracks.map((t) =>
      `${t.alg}: ${t.expansions} airports expanded${t.finished ? " (done)" : ""}${t.truncated ? " (trace truncated)" : ""}`).join(" · ");
  }

  function tick(now) {
    const s = session;
    if (!s || !s.playing) return;
    const speed = Number($("speed").value);
    if (speed === 0 || reduceMotion || s.instant) { while (s.tracks.some((t) => stepTrack(t))); }
    else {
      s.acc += Math.min(now - (s.last ?? now), 250);
      const per = 1000 / speed;
      while (s.acc >= per) { s.acc -= per; s.tracks.forEach(stepTrack); }
    }
    s.last = now;
    progress();
    if (s.tracks.every((t) => t.finished)) return endSession("Replay finished.");
    s.raf = requestAnimationFrame(tick);
  }

  function endSession(msg) {
    if (!session) return;
    cancelAnimationFrame(session.raf);
    session.playing = false;
    $("play").textContent = "Replay";
    progress();
    if (msg) setStatus(`${msg} ${session.summary}`);
  }

  function cancelReplay() {
    if (!session) return;
    session.abort.abort();
    session.tracks.forEach((t) => { t.panel.reset(); finishTrack(t); });
    endSession("Replay cancelled; the server-side search had already finished.");
  }

  async function run(animate) {
    const q = readForm();
    if (session) { session.abort.abort(); cancelAnimationFrame(session.raf); }
    history.replaceState(null, "", shareURL(q));
    const abort = new AbortController();
    $("results").setAttribute("aria-busy", "true");
    setStatus("Searching…");
    try {
      await loadGraph(q.graph);
      if (graph.airports.length > 60) await loadLand();
      const algs = [q.algorithm, ...(q.compare && q.compare !== q.algorithm ? [q.compare] : [])];
      const body = { graph: q.graph, origin: q.origin, destination: q.destination, objective: q.objective, closed: q.closed, range: q.range, max_stops: q.max_stops };
      const datas = await Promise.all(algs.map((a) => api("/v1/trace", { ...body, algorithm: a, limit: BATCH }, abort.signal)));
      $("panel-b").hidden = algs.length < 2;
      $("panels").classList.toggle("compare", algs.length > 1);
      const panels = algs.map((a, i) => buildMap($(i ? "map-b" : "map-a"), q, `Map of the ${a} search`));
      const tracks = datas.map((d, i) => makeTrack(panels[i], algs[i], d));
      tracks.forEach((t, i) => { $(i ? "cap-b" : "cap-a").textContent = t.alg; $(i ? "stats-b" : "stats-a").textContent = describe(t.result); });
      renderItinerary(tracks[0].result);
      const r = tracks[0].result;
      const summary = r.itinerary && r.itinerary.length ? `${q.algorithm} route: ${r.itinerary.join(" → ")}.` : `${q.algorithm}: ${r.error}.`;
      session = { tracks, abort, playing: true, acc: 0, last: null, raf: 0, summary, instant: !animate };
      tracks.forEach((t) => prefetch(t, abort.signal).catch((e) => { if (!abort.signal.aborted) setStatus(`Trace download failed: ${e.message}`, true); }));
      $("replay").hidden = false;
      $("play").textContent = "Pause";
      setStatus(animate && !reduceMotion ? `Replaying… ${summary}` : summary);
      session.raf = requestAnimationFrame(tick);
      highlightRow(q.algorithm);
      $("land-note").hidden = !(graph.airports.length > 60 && land);
      $("land-note").textContent = "Grey outlines: Natural Earth land (public domain), for orientation only. " +
        (graph.mode === "observed" ? "Airports and legs come from the imported dataset described above." : "The airports and legs are still synthetic.");
      loadOptions(body, abort.signal, panels[0]);
    } catch (e) {
      if (!abort.signal.aborted) showError(e.message);
    } finally {
      $("results").removeAttribute("aria-busy");
    }
  }

  function showError(msg) {
    const s = $("status");
    s.textContent = `Request failed: ${msg}. `;
    s.classList.add("error");
    const b = document.createElement("button");
    b.type = "button"; b.className = "secondary"; b.textContent = "Retry";
    b.addEventListener("click", () => run(true));
    s.appendChild(b);
  }

  // Alternatives (Yen) and fare/legs trade-offs for the same frozen query.
  function optionItem(o, panel, text) {
    const li = document.createElement("li");
    li.tabIndex = 0;
    li.textContent = text;
    const on = () => panel.highlight(o.itinerary), off = () => panel.highlight(null);
    li.addEventListener("mouseenter", on); li.addEventListener("focus", on);
    li.addEventListener("mouseleave", off); li.addEventListener("blur", off);
    return li;
  }
  async function loadOptions(body, signal, panel) {
    const alt = $("alternatives"), par = $("pareto"), note = $("options-note");
    alt.textContent = ""; par.textContent = ""; note.textContent = "Loading other options…";
    try {
      const objective = body.objective;
      const a = await api("/v1/alternatives", { graph: body.graph, origin: body.origin, destination: body.destination, objective, closed: body.closed, range: body.range, max_stops: body.max_stops, k: 3 }, signal);
      a.paths.forEach((p) => alt.appendChild(optionItem(p, panel,
        `${p.itinerary.join(" → ")}: ${p.distance.toFixed(1)} km` + (p.cost !== null ? `, fare ${p.cost.toFixed(2)} ${graph.fare_currency || ""}` : "") + `, ${p.stops} stop(s)`)));
      if (!a.paths.length) alt.appendChild(Object.assign(document.createElement("li"), { textContent: "No route under these constraints." }));
      let msg = a.note ? `${a.note}. ` : "";
      if (!graph.simulated && !graph.fare_currency) {
        par.appendChild(Object.assign(document.createElement("li"), { textContent: "This graph has no fares, so there is no fare trade-off." }));
      } else if (!graph.simulated) {
        const p = await api("/v1/pareto", { graph: body.graph, origin: body.origin, destination: body.destination, closed: body.closed, range: body.range, max_stops: body.max_stops }, signal);
        p.options.forEach((o) => par.appendChild(optionItem(o, panel,
          `${o.cost.toFixed(2)} ${graph.fare_currency || ""} with ${o.legs} leg(s): ${o.itinerary.join(" → ")}`)));
        if (!p.options.length) par.appendChild(Object.assign(document.createElement("li"), { textContent: "No fared route under these constraints." }));
        if (!p.complete) msg += p.note;
      } else {
        par.appendChild(Object.assign(document.createElement("li"), { textContent: "Range-only legs have no fares." }));
      }
      note.textContent = msg + "Hover or focus an option to outline it on the first map.";
    } catch (e) {
      if (!signal.aborted) note.textContent = `Could not load other options: ${e.message}`;
    }
  }

  function highlightRow(alg) {
    document.querySelectorAll("#compare-table tbody tr").forEach((tr) => tr.classList.toggle("active", tr.dataset.alg === alg));
  }

  // ---------------------------------------------------------------- wiring
  function init() {
    if (!window.ROUTEX || !window.ROUTEX.query) return;
    syncOptions();
    $("objective").addEventListener("change", syncOptions);
    $("range").addEventListener("input", () => { $("range-out").textContent = $("range").value; });
    $("graph").addEventListener("change", () => { location.href = `/?graph=${encodeURIComponent($("graph").value)}`; });
    $("query").addEventListener("submit", (e) => { e.preventDefault(); run(true); });
    $("reset").addEventListener("click", (e) => { e.preventDefault(); location.href = "/"; });
    const share = $("share");
    share.hidden = false;
    share.addEventListener("click", async () => {
      const url = location.href;
      try { await navigator.clipboard.writeText(url); setStatus("Share link copied."); }
      catch { setStatus(`Share link: ${url}`); }
    });
    $("play").addEventListener("click", () => {
      if (!session) return;
      if (session.playing) return endSession("Paused.");
      if (session.tracks.every((t) => t.finished)) { session.tracks.forEach((t) => { t.panel.reset(); t.cursor = 0; t.expansions = 0; t.finished = false; }); }
      session.playing = true; session.instant = false; session.last = null; $("play").textContent = "Pause";
      session.raf = requestAnimationFrame(tick);
    });
    $("step").addEventListener("click", () => {
      if (!session) return;
      if (session.playing) endSession("Paused.");
      session.tracks.forEach(stepTrack);
      progress();
    });
    $("cancel").addEventListener("click", cancelReplay);
    document.querySelectorAll("#compare-table tbody tr").forEach((tr) => {
      const ids = tr.dataset.itinerary ? tr.dataset.itinerary.split(" ") : null;
      const on = () => session && session.tracks[0].panel.highlight(ids);
      const off = () => session && session.tracks[0].panel.highlight(null);
      tr.addEventListener("mouseenter", on); tr.addEventListener("focus", on);
      tr.addEventListener("mouseleave", off); tr.addEventListener("blur", off);
      const pick = () => { $("objective").value = "distance"; syncOptions(); $("algorithm").value = tr.dataset.alg; run(true); };
      tr.addEventListener("click", pick);
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !e.target.closest("input,select,textarea")) return cancelReplay();
      if (e.target.closest("input,select,textarea,button,a,tr")) return;
      if (e.key === " ") { e.preventDefault(); $("play").click(); }
      else if (e.key === "ArrowRight") $("step").click();
    });
    run(false);
  }
  init();
})();
