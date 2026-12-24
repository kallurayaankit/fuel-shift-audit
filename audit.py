"""Offline fuel shift reconciliation. All inputs are synthetic."""
import csv
import json
import platform
import random
import sqlite3
import statistics
from pathlib import Path
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
BATCH = (ROOT / "checks.sql").read_text()
FIELDS = ("id", "site", "opening", "delivery", "sales", "closing")
RULES = ("Missing reading", "Outside tank capacity", "Variance over 50 L")
SIZE, SEED, RUNS = 100_000, 711, 10


def synthetic(size, seed):
    rng = random.Random(seed)
    for key in range(1, size + 1):
        site = f"S{rng.randrange(1, 81):03}"
        opening = rng.randint(10000, 26000)
        delivery = rng.choice([0, 0, 8000])
        sales = rng.randint(500, 9500)
        closing = opening + delivery - sales + rng.randint(-30, 30)
        event = rng.random()
        if event < .005:
            closing = None
        elif event < .008:
            closing = 41000
        elif event < .03:
            closing += rng.choice([-160, 120])
        yield key, site, opening, delivery, sales, closing


def load(db, rows):
    db.execute("""CREATE TABLE shifts (
        id INTEGER PRIMARY KEY, site TEXT NOT NULL, opening INTEGER NOT NULL,
        delivery INTEGER NOT NULL, sales INTEGER NOT NULL, closing INTEGER)""")
    db.executemany("INSERT INTO shifts VALUES (?,?,?,?,?,?)", rows)
    db.commit()


def baseline(db):
    exceptions = []
    for key, site, opening, delivery, sales, closing in db.execute(
        "SELECT * FROM shifts ORDER BY id"
    ):
        if closing is None:
            exceptions.append((key, site, None, 1, 0, 0))
            continue
        delta = closing - (opening + delivery - sales)
        capacity = not 0 <= closing <= 40000
        variance = abs(delta) > 50
        if capacity or variance:
            exceptions.append((key, site, delta, 0, int(capacity), int(variance)))
    return exceptions


def batch(db):
    return db.execute(BATCH).fetchall()


def benchmark(db):
    reference = baseline(db)
    if batch(db) != reference:
        raise ValueError("Warm-up mismatch")
    timings = []
    for i in range(RUNS):
        trial = {}
        for check in ((baseline, batch) if i % 2 == 0 else (batch, baseline)):
            start = perf_counter_ns()
            rows = check(db)
            trial[check.__name__] = (perf_counter_ns() - start) / 1e6
            if rows != reference:
                raise ValueError(f"Mismatch on trial {i+1} in {check.__name__}")
        timings.append(trial)
    return reference, timings


def dashboard(result):
    n = result["exceptions"]
    med = result["median_ms"]
    lines = [
        "# Fuel shift audit", "",
        "**SYNTHETIC DATA** · 80 fictional sites · Independent portfolio demo", "",
        "| Shifts | Review queue | Clear | Exact matches |",
        "| ---: | ---: | ---: | ---: |",
        f'| {SIZE:,} | {n:,} ({n/SIZE:.2%}) | {SIZE-n:,} | {RUNS}/{RUNS} pairs |',
        "", "## Median execution time", "",
        "Each bar uses the slower median as its full width. Shorter is faster.", "",
        "| Check | Milliseconds | Relative duration |", "|---|---:|:---|",
    ]
    for method, label in [("baseline", "Python loop"), ("batch", "SQLite batch")]:
        width = round(24 * med[method] / max(med.values()))
        lines.append(f'| {label} | {med[method]:.3f} | {"█"*width} |')
    lines.extend(["", "## Why shifts were flagged", "",
                  "Bars show the share of flagged shifts. A shift can trigger two rules.", "",
                  "| Control | Shifts | Share of queue | Review step |", "|---|---:|:---|---|"])
    actions = ["Request a closing reading", "Verify gauge and units", "Match receipts to meter totals"]
    for rule, action in zip(RULES, actions):
        count = result["controls"][rule]
        bar = "█" * round(24 * count / max(n, 1))
        lines.append(f"| {rule} | {count:,} | {bar} | {action} |")
    lines.extend(["", "## Paired trials in milliseconds", "",
                  "| Trial | First | Python | SQLite |", "|---:|---|---:|---:|"])
    for i, pair in enumerate(result["trials_ms"], 1):
        lines.append(f'| {i} | {next(iter(pair))} | {pair["baseline"]:.3f} | {pair["batch"]:.3f} |')
    lines.extend(["", result["environment"], "",
                  "In-memory checks only. No human effort or operational outcomes measured.", "",
                  "[First 25 exceptions](exceptions.csv) · [Raw measurements](results.json)", ""])
    return "\n".join(lines)


def export(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    db = sqlite3.connect(":memory:")
    load(db, synthetic(SIZE, SEED))
    queue, trials = benchmark(db)
    result = {
        "environment": (f"{platform.system()} {platform.machine()} · "
                        f"{platform.python_implementation()} {platform.python_version()} · "
                        f"SQLite {sqlite3.sqlite_version}"),
        "rows": SIZE, "seed": SEED, "exceptions": len(queue),
        "controls": {rule: sum(row[i] for row in queue) for i, rule in enumerate(RULES, 3)},
        "matched_pairs": len(trials), "trials_ms": trials,
        "median_ms": {key: statistics.median(t[key] for t in trials) for key in trials[0]},
    }
    header = ("id", "site", "delta_l", "missing", "capacity", "variance")
    export(out / "queue.csv", header, queue)
    export(out / "exceptions.csv", header, queue[:25])
    export(out / "synthetic_sample.csv", FIELDS, db.execute(
        "SELECT * FROM shifts WHERE id IN (%s) ORDER BY id" %
        ",".join("?" for _ in queue[:25]), [row[0] for row in queue[:25]]))
    db.close()
    (out / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    report = dashboard(result)
    (out / "dashboard.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
