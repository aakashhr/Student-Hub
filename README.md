# StudentHub – Student Record Management System

A complete, web-based student record management system built on **data structures written from scratch**
(dynamic array, hash table with linked-list chaining, AVL trees, trie, stacks, circular queue, binary heap,
four sorting algorithms and binary search). Runs from Visual Studio Code with one key press and opens in the browser.

**Live demo:** https://studenthub-h56g.onrender.com · **Repository:** https://github.com/27sarvamb-ai/student-record-management-system

---

## Features

| Area | What you can do |
|---|---|
| **Add** | Form with full validation: roll number format (`2026CSE043`), name, e-mail, 10-digit phone, date of birth, department, year, section, attendance and marks for the five subjects of the department. Duplicate roll numbers are rejected in O(1) by the hash table. |
| **Search** | One search box that picks the fastest structure: roll number → **hash table**, name prefix → **trie** (search-as-you-type), CGPA range → **AVL tree**, anything else → linear scan. Filters for department, year, section and result. The page shows which method was used and how many steps it took. |
| **Update** | Edit any field; every index (hash table, both AVL trees, trie) is updated so they never disagree. |
| **Delete** | Delete with confirmation; **Undo / Redo** (two stacks) bring it back. |
| **Display** | Sort by roll number, name, CGPA, percentage, attendance, department or year, ascending or descending, with **merge, quick, heap or insertion sort**. Shows comparisons and time. Pagination. |
| **Report card** | Marks, grades, credits, grade points, CGPA formula, PASS / FAIL / DETAINED, overall and department rank, printable. |
| **Rank list** | Top-k students overall, per department or per year using a **min-heap** (O(n log k)); ties share a rank. |
| **Exam analytics** | Highest, lowest, average, median and standard deviation per subject (and who scored them), grade distribution, attendance-vs-CGPA scatter with correlation, department comparison. |
| **Data Structures Lab** | Live view of every structure: array capacity and resizes, hash buckets and chains, AVL tree drawing and rotations, trie autocomplete, undo/redo stacks, circular queue ring, and side-by-side linear vs binary vs hash search and sorting-algorithm comparison. |
| **Import / Export** | CSV export (all or filtered) and CSV import with a per-row validation report. |
| **REST API** | JSON endpoints for every operation (see below). |
| **Storage** | Records saved to `data/students.json` after every change with an atomic write (temp file + rename). |

## Data structures

| Structure | File | Used for | Complexity |
|---|---|---|---|
| Dynamic array | `studenthub/ds/dynamic_array.py` | Master list of records | append O(1)*, delete O(n) |
| Hash table + singly linked list | `ds/hash_table.py`, `ds/linked_list.py` | Roll number → record, duplicate check | O(1) average |
| AVL tree (×2) | `ds/avl_tree.py` | CGPA index (range, min, max) and name index | O(log n), range O(log n + k) |
| Trie | `ds/trie.py` | Name / roll-number prefix search | O(m) for a prefix of length m |
| Stack (×2) | `ds/stack_queue.py` | Undo and Redo | O(1) |
| Circular queue | `ds/stack_queue.py` | Last 25 activities | O(1) |
| Binary heap | `ds/heap.py` | Rank list / top-k | O(n log k) |
| Merge, quick, heap, insertion sort | `ds/sorting.py` | Sorting the list | O(n log n) / O(n²) |
| Linear and binary search | `ds/sorting.py` | Comparison on the DS Lab page | O(n) / O(log n) |

\* amortised – the array doubles its capacity when full and halves it when only a quarter is used.

### Benchmark on 10,000 students (`scripts/benchmark.py`)

| Task | Simple way | StudentHub way | Faster |
|---|---|---|---:|
| Find a student by roll number | linear search, 205 µs | hash table, 1.1 µs | 186× |
| Students with CGPA 8.0–8.5 | scan all, 18.5 ms | AVL range query, 0.08 ms | 218× |
| Names starting with "pri" | scan all, 2.7 ms | trie, 2.4 µs | 1,142× |
| Top 10 by CGPA | sort everyone, 652 ms | heap top-k, 57 ms | 12× |

Sorting 10,000 students by CGPA: merge sort 120,447 comparisons, quick sort 173,446, heap sort 235,362.
Insertion sort needed 976,396 comparisons for only 2,000 students (O(n²)).

## Run it

### In Visual Studio Code (recommended)
1. Install **Python 3.10+** (tick "Add Python to PATH") and **VS Code**.
2. `File → Open Folder…` and choose this folder (or open `studenthub.code-workspace`).
3. Press **Ctrl + Shift + B** (Terminal → Run Build Task).
   The task creates a virtual environment, installs Flask, starts the server and opens
   **http://127.0.0.1:5080** in your browser.
4. Stop with **Ctrl + C** in the terminal.

Other tasks (Terminal → Run Task): **Run tests**, **Benchmark data structures (10,000 students)**.

### From a terminal
```bash
pip install -r requirements.txt
python app.py            # open http://127.0.0.1:5080
```
On Windows you can also double-click `run_studenthub.bat`.

## Tests
```bash
python -m unittest discover -s tests -v
```
33 tests: every data structure against Python's built-ins on thousands of random operations,
the repository (all indexes stay consistent after add / update / delete / undo / redo), and the web pages and API.

## REST API

| Method and path | Purpose |
|---|---|
| `GET /api/students?q=&department=&year=&result=&cgpa_min=&cgpa_max=&sort=&order=&algo=` | Search, filter and sort |
| `POST /api/students` | Add (JSON body) |
| `GET / PUT / DELETE /api/students/<roll>` | Read, update, delete |
| `POST /api/undo`, `POST /api/redo` | Undo / redo |
| `GET /api/autocomplete?q=` | Trie prefix search |
| `GET /api/ranklist?k=10&department=&year=` | Top-k (heap) |
| `GET /api/stats` | Overview, departments, histogram, grades, scatter |
| `GET /api/ds`, `GET /api/ds/probe?roll=`, `GET /api/ds/sort?key=` | Data-structure state, hash lookup trace, sort comparison |
| `GET /export.csv`, `POST /import` | CSV export / import |

## Project structure
```
app.py                      Flask web app (pages + JSON API)
studenthub/
  ds/                       data structures and algorithms, from scratch
  models.py                 Student record, validation, grading (O, A+, A, B+, B, C, P, F)
  repository.py             keeps the array and all indexes in sync; undo/redo; search; ranks
  analytics.py              highest / lowest / average / median / std dev, distributions
  storage.py                JSON (atomic) and CSV
  seed.py                   150 realistic sample students (seed 2026)
templates/, static/         web pages, CSS and SVG charts (no external libraries)
tests/                      33 unit and integration tests
scripts/benchmark.py        10,000-student benchmark
.vscode/tasks.json          Run Build Task = start the web app
render.yaml, Procfile       free deployment on Render
```

## Grading rules
O ≥ 90 (10 points), A+ ≥ 80 (9), A ≥ 70 (8), B+ ≥ 60 (7), B ≥ 50 (6), C ≥ 45 (5), P ≥ 40 (4), F < 40 (0).
CGPA = Σ(credits × grade points) ÷ Σ credits. **DETAINED** if attendance < 75 %, **FAIL** if any subject < 40, otherwise **PASS**.

## Deploy free on Render
1. Push this folder to a GitHub repository.
2. On https://render.com: **New → Blueprint**, pick the repository, **Apply**. `render.yaml` does the rest.
3. The free plan sleeps after 15 minutes without visitors (the first visit then takes about a minute), and
   changes made on the live site are reset when it restarts; the 150 sample students are always restored.
