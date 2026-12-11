"""Benchmark: why each data structure was chosen.

Builds 10,000 students in memory (not saved) and times the operations that
StudentHub uses, against the simple alternative. Prints a table and writes
docs/benchmark.md.

Run:  python scripts/benchmark.py
"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from studenthub.repository import StudentRepository          # noqa: E402
from studenthub.models import Student, SUBJECTS             # noqa: E402
from studenthub.seed import FIRST_M, FIRST_F, LAST, CITIES  # noqa: E402
from studenthub.ds import ALGORITHMS, linear_search, binary_search  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
rng = random.Random(7)


def make(i):
    dept = rng.choice(list(SUBJECTS))
    year = rng.randint(1, 4)
    name = f"{rng.choice(FIRST_M + FIRST_F)} {rng.choice(LAST)}"
    return Student(roll_no=f"{2027 - year}{dept}{i:05d}",
                   name=name, department=dept, year=year, section="A", gender="Male", dob="2005-01-01",
                   email=f"s{i}@x.in", phone="9000000000", city=rng.choice(CITIES),
                   attendance=round(rng.uniform(60, 99), 1),
                   marks={s: rng.randint(25, 99) for s, _ in SUBJECTS[dept]})


def timeit(fn, repeat=200):
    best = float("inf")
    for _ in range(3):
        t = time.perf_counter()
        for _ in range(repeat):
            fn()
        best = min(best, (time.perf_counter() - t) / repeat)
    return best * 1e6   # microseconds


def main():
    print(f"Building {N:,} students in all data structures...")
    t = time.perf_counter()
    repo = StudentRepository()
    repo.load([make(i) for i in range(N)])
    print(f"  loaded in {time.perf_counter() - t:.2f} s\n")
    items = repo.all()
    targets = [items[rng.randrange(N)].roll_no for _ in range(50)]
    sorted_items, _ = ALGORITHMS["merge"](items, key=lambda s: s.roll_no)

    rows = []
    def row(task, slow_name, slow_us, fast_name, fast_us):
        rows.append((task, slow_name, slow_us, fast_name, fast_us, slow_us / fast_us if fast_us else 0))

    it = iter(targets * 1000)
    row("Find one student by roll number", "linear search (array)",
        timeit(lambda: linear_search(items, next(it), key=lambda s: s.roll_no), 50),
        "hash table", timeit(lambda: repo.by_roll.get(next(it)), 2000))
    row("Find one student by roll number", "linear search (array)", rows[-1][2],
        "binary search (sorted array)", timeit(lambda: binary_search(sorted_items, next(it), key=lambda s: s.roll_no), 2000))
    row("Students with CGPA 8.0 to 8.5", "scan every record",
        timeit(lambda: [s for s in items if 8.0 <= s.cgpa <= 8.5], 5),
        "AVL tree range query", timeit(lambda: repo.by_cgpa.range((8.0, ""), (8.5, "￿")), 50))
    row("Names starting with \"pri\"", "scan every name",
        timeit(lambda: [s for s in items if any(w.lower().startswith("pri") for w in s.name.split())], 20),
        "trie prefix lookup", timeit(lambda: repo.names.ids_with_prefix("pri"), 200))
    row("Top 10 by CGPA", "sort everyone (merge sort)",
        timeit(lambda: ALGORITHMS["merge"](items, key=lambda s: s.cgpa, reverse=True), 1),
        "heap top-k", timeit(lambda: repo.rank_list(k=10), 3))

    sort_rows = []
    sample = items[:2000]
    for name, fn in ALGORITHMS.items():
        data = items if name != "insertion" else sample
        _, st = fn(data, key=lambda s: (s.cgpa, s.roll_no))
        sort_rows.append((st["algorithm"], st["n"], st["comparisons"], st["ms"], st["complexity"]))

    lines = [f"# Benchmark on {N:,} students", "",
             "| Task | Simple way | Time (µs) | StudentHub way | Time (µs) | Faster |",
             "|---|---|---:|---|---:|---:|"]
    for task, a, at, b, bt, x in rows:
        lines.append(f"| {task} | {a} | {at:,.1f} | {b} | {bt:,.2f} | {x:,.0f}× |")
    lines += ["", "## Sorting by CGPA", "", "| Algorithm | n | Comparisons | Time (ms) | Complexity |", "|---|---:|---:|---:|---|"]
    for a, n, c, ms, cx in sort_rows:
        lines.append(f"| {a} | {n:,} | {c:,} | {ms:,.1f} | {cx} |")
    lines += ["", f"Hash table: {repo.by_roll.stats()['buckets']:,} buckets, load factor {repo.by_roll.stats()['load_factor']}, "
              f"longest chain {repo.by_roll.stats()['longest_chain']}. AVL tree height {repo.by_cgpa.height} "
              f"for {N:,} nodes. Dynamic array capacity {repo.records.capacity:,} after {repo.records.resize_count} resizes.",
              "", "Insertion sort is O(n²), so it was run on the first 2,000 students only."]
    text = "\n".join(lines)
    print(text)
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "benchmark.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
