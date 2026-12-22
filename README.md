# RouteX

RouteX finds routes between fictional airports. You can compare the shortest distance, the lowest fare and the fewest flights, then see how closures change the answer.

## Try a simple example

From A to D, the next airport closest to D is E. But E has no onward flight. Searching the whole network finds a way through B or C. The cheapest route through C costs 5 + 2 = 7.

**What to look for**

Open http://127.0.0.1:5000 and choose Close E. Watch how the greedy algorithm, which picks the closest next stop, changes its route. The map compares distances. Use the API below to compare fares.

## Get the code

If you already have the implementation branch, skip this step. Otherwise, install Git and run

```bash
git clone --branch implementation https://github.com/devpatel122003/routex.git
cd routex
```

## Run the demo

Use Python 3.12. From this folder in Bash, run the following commands in order. 
 
```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and close E to see the greedy dead end disappear. Red indicates a rejected leg. POST {"origin":"A","destination":"D","objective":"fare","algorithm":"dijkstra"} to /v1/route. The answer is 7 via C. Add "closed":["C"] for 11 via B. Use objective legs with bfs or distance with greedy, dijkstra or astar. Range is in km, default 6000. max_stops counts intermediate airports. range_only=true builds geographic connections without fares. Unknown airports return 404. An infeasible route returns an empty itinerary.

The fixed graph is synthetic. The map shows the demonstration pair only. Great-circle distance bounds the remaining length, but provides no fare bound. A* falls back to zero heuristic for fares. Stop constraints increase the state space. A greedy choice of E strands the traveler even though B and C connect to D.

## Verification

After stopping the demo, run these commands in the same environment.

```bash
python -m pytest -q
python bench.py
```

Stop the server with Ctrl+C if running. Use a disposable working copy for generated state.

## How it works

```text
Flask request → constraint cache → directed graph → search → offline SVG
```

Start with [routing.py](routing.py) to see how the search algorithms choose and reject flights.

## Measured results

Greedy reached 29 of 100 destinations. Dijkstra and A* each reached 33. All three agreed on distance for paths the greedy search completed.

[Benchmark details](BENCHMARKS.md) · [Raw results](results.jsonl) · [Project requirements](PROJECT.md)
