# Fuel shift audit

**SYNTHETIC DATA** · 80 fictional sites · Independent portfolio demo

| Shifts | Review queue | Clear | Exact matches |
| ---: | ---: | ---: | ---: |
| 100,000 | 3,029 (3.03%) | 96,971 | 10/10 pairs |

## Median execution time

Each bar uses the slower median as its full width. Shorter is faster.

| Check | Milliseconds | Relative duration |
|---|---:|:---|
| Python loop | 45.235 | ████████████████████████ |
| SQLite batch | 10.102 | █████ |

## Why shifts were flagged

Bars show the share of flagged shifts. A shift can trigger two rules.

| Control | Shifts | Share of queue | Review step |
|---|---:|:---|---|
| Missing reading | 523 | ████ | Request a closing reading |
| Outside tank capacity | 275 | ██ | Verify gauge and units |
| Variance over 50 L | 2,506 | ████████████████████ | Match receipts to meter totals |

## Paired trials in milliseconds

| Trial | First | Python | SQLite |
|---:|---|---:|---:|
| 1 | baseline | 44.684 | 11.848 |
| 2 | batch | 45.362 | 11.262 |
| 3 | baseline | 43.335 | 10.652 |
| 4 | batch | 45.675 | 9.982 |
| 5 | baseline | 44.052 | 9.839 |
| 6 | batch | 46.946 | 10.102 |
| 7 | baseline | 45.108 | 10.692 |
| 8 | batch | 44.681 | 10.056 |
| 9 | baseline | 45.917 | 10.102 |
| 10 | batch | 45.451 | 9.846 |

Linux x86_64 · CPython 3.12.16 · SQLite 3.55.0

In-memory checks only. No human effort or operational outcomes measured.

[First 25 exceptions](exceptions.csv) · [Raw measurements](results.json)
