# Demo: 75-second script and how to record it

The screenshots in `docs/screenshots/` are real captures from
`SCREENSHOTS=docs/screenshots node tests/browser/smoke.mjs`. `docs/demo.gif`
(19.5 s, no sound) is recorded from the running app by
`node scripts/record_demo_gif.mjs` with `python app.py` serving; it needs
Playwright and ffmpeg. No narrated video has been recorded yet. This is the
script for one.

## Script (about 75 s)

| Time | On screen | Say |
|---|---|---|
| 0:00–0:10 | `/` with algorithm **greedy**, speed **2 airports/s**, press **Find route** | "Five fictional airports. Greedy always flies to whichever airport is closest to the destination." |
| 0:10–0:20 | Replay reaches E and stops; A→E is drawn as the leg it tried and the red explanation appears | "From A, E is closest to D, but E has no onward flight. Greedy never backtracks, so it is stuck." |
| 0:20–0:30 | Change algorithm to **dijkstra**, Find route | "Exact search finds A → B → D, 898 km." |
| 0:30–0:40 | Tick **B** under Closed airports, Find route | "Close the intermediate airport B and it replans through C. Closures are part of the query, so nothing stale comes from the cache." |
| 0:40–0:45 | Switch objective to **Lowest synthetic fare** | "On synthetic fares the cheapest route is via C for 7. These are not real prices." |
| 0:45–1:05 | Graph **1,000 airports**, From S022 To S971, Compare with **astar**, speed 40/s, Find route | "Same frozen query on a seeded 1,000-airport graph. Both searches find the same route length; A* expands fewer airports because the great-circle distance tells it which way to look." |
| 1:05–1:15 | Scroll to the chart `astar_ratio.svg` in BENCHMARKS.md | "Across 1,000 queries per graph, A* expanded a median of 14 to 33 percent of Dijkstra's airports, with identical route lengths. The absolute saving grows with distance. The relative saving is not largest on the longest queries. The table links to the raw data." |

## Recording steps (local, nothing uploaded)

```bash
python -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-lock.txt
python app.py                        # leave running, open http://127.0.0.1:5000
```

Record the browser window with any screen recorder (macOS: Cmd+Shift+5; Linux:
OBS or `wf-recorder`; Windows: Win+G). Use a 1440×900 window, zoom 100%, and keep
the cursor still during replays. Stop the server with Ctrl+C afterwards.

For a scripted capture, Playwright can record video:
`browser.newContext({ recordVideo: { dir: "docs/video" } })` around the same steps
as `tests/browser/smoke.mjs`.
