# Local verification

Files added include .github/workflows/test.yml, .gitignore, PROJECT.md, app.py, bench.py, requirements.txt, results.jsonl, routing.py, test_routes.py, README.md, BENCHMARKS.md and RELEASE.md.

Local tests passed with `python -m pytest -q`. Greedy reached 29 of 100 destinations. Dijkstra and A* each reached 33. All three agreed on distance for paths the greedy search completed. See the README for limitations and commands. Hosted CI and remote pushes remain pending. Database checks used local PostgreSQL processes. Compose startup was not tested.

