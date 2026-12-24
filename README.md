# Fuel shift audit

**Ankit Kalluraya · Independent, assistant-assisted portfolio demonstration**

Which fuel shifts need a second look before closeout? This offline Python and SQL workflow compares a tank reading with the balance implied by deliveries and sales. It produces a review queue with a reason for each flag. All records and site identifiers are synthetic. An AI assistant helped write, test and document this project. It has no employer affiliation, production data or live model dependency.

**[View the results dashboard](evidence/dashboard.md)** · [Sample inputs](evidence/synthetic_sample.csv) · [Matching decisions](evidence/exceptions.csv) · [Test log](evidence/tests.txt)

## Measured result

On 100,000 simulated shifts across 80 sites, both implementations returned **3,029 identical exception records** in all ten paired trials. SQLite used **77.7% less median check time** in this run, calculated as 1 − batch median / baseline median.

| Implementation | Median elapsed | How it works |
| --- | ---: | --- |
| Python reference | 45.235 ms | Streams the table once and evaluates each row in Python |
| SQLite batch | 10.102 ms | Applies the rules in one query and transfers only exceptions to Python |

Linux x86_64, CPython 3.12.16, SQLite 3.55.0. [Full precision timings](evidence/results.json)

## Run locally

Use Python 3.12 with the standard sqlite3 module. From the project directory run

```sh
python3 -m unittest -v
python3 audit.py
```

The second command prints the dashboard and writes a fresh report, timings, full **output/queue.csv** and the first 25 flagged shifts with matching inputs under **output/**. The saved evidence stays unchanged. To try a different sample, change SEED in audit.py (default 711). No package installation, credentials or network connection required.

## Investigate a shift

Use the shift ID to join the two sample files. For example, shift 115 at S021 closed 122 litres above its expected balance. Compare delivery receipts and meter totals before deciding whether a correction is justified. The script never changes a source reading.

- Expected closing litres = opening + delivery − sales. The signed delta is the observed closing reading minus that expectation.
- A missing reading triggers only the missing flag. Its delta stays blank.
- Readings outside 0–40,000 litres trigger a capacity flag. Absolute deltas above 50 litres trigger a variance flag. Both boundaries are inclusive for passing.
- Each shift appears once in the queue. All 275 capacity flags in this sample also triggered variance, so the control counts overlap.

## Benchmark design and limits

The generator creates independent integer-litre shift snapshots and injects missing, implausible and displaced readings. Both methods use the same preloaded in-memory database. One untimed warm-up per method precedes ten pairs with alternating order. Python's perf_counter_ns measures query execution, transfer and construction of the complete ordered list. Each list must equal the warm-up reference in every field, including nulls and overlapping flags. A mismatch stops the run. Hand-calculated fixtures separately test both implementations.

The comparison includes the cost of transferring all rows into Python. It excludes data generation, loading, equality checks, file export and review. Results depend on hardware, load and the fraction of exceptions. This small benchmark measures software runtime only. It establishes no staff time savings, financial gains or detection accuracy on real sites. Thresholds are illustrative. Temperature, calibration, tank-specific capacity and continuity across shifts would need validation before operational use.
