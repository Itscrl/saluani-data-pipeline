# Recorded fixture run

Executed on 1 December 2026 with Python 3.12.14 and DuckDB 2.0.1 on Windows. A fresh virtual environment installed the package with `python -m pip install .`; all 18 tests passed. The installed CLI ran the demo twice.

| Measurement | Initial run | Exact replay |
| --- | ---: | ---: |
| Run ID | `dc4c8e3c54de477f980a4c5355fd88ce` | `5b8edceae2e24217bcf4087570d0908b` |
| Input rows | 10 | 10 |
| Inserted rows | 10 | 0 |
| Duplicate rows | 0 | 10 |
| Rejected rows | 0 | 0 |
| Fact rows after run | 10 | 10 |
| Daily stock rows | 6 | 6 |
| Elapsed seconds | 0.176220 | 0.133584 |

Source SHA-256: `e3803bfd466b1a03bd1a3086375d28d764feabb333d0d63a99c4e674b61c6084`. Both runs finished with `committed` status and readable Parquet exports. These timings describe one tiny local fixture, not a throughput benchmark.

| Reporting date | Tomato closing, kg | Cabbage closing, crates |
| --- | ---: | ---: |
| 2026-11-01 | 70 | 8 |
| 2026-11-02 | 50 | 5 |
| 2026-11-03 | 48 | 10 |

The late-event test adds a 10 kg fulfilled sale occurring on November 2 but received on November 5. Tomato closing balances become 70, 40 and 38 kg. The earlier partition remains identical; repeating the explicit November 2–3 backfill leaves all balances unchanged. Additional tests reject altered batch identities and conflicting event IDs, inject a failed transformation, detect deliberately corrupted stock balances, and check that an invalid CLI batch returns exit code 1.

Example analysis is in [`analysis.sql`](../src/saluani_pipeline/sql/analysis.sql). Run `saluani report --state data/demo` to join the dimensions and display daily opening, movement, closing and simulated alert fields. It never sums unlike units into an overall inventory total.
