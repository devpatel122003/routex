# Benchmark run on OpenFlights data

This run was computed from the OpenFlights airport and route databases
(https://openflights.org/data.php), made available under the Open Database
License (ODbL) v1.0, with contents under the Database Contents License. Route data
was last updated in June 2014.

`queries.jsonl.gz` holds 1,000 sampled airport pairs with the distances each
solver computed. The airport and route databases themselves are not included;
`scripts/fetch_openflights.py` downloads them, checks their SHA-256 values, and
converts them. If you reuse these files, credit OpenFlights and keep this notice.
