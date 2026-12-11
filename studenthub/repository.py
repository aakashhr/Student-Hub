"""StudentRepository - the heart of the system.

One record lives in several data structures at once, each chosen for the job
it does best:

    DynamicArray  records      the master list, in insertion order        (display, scans)
    HashTable     by_roll      roll number -> record                       O(1) search / duplicate check
    AVLTree       by_cgpa      (cgpa, roll) -> record, kept sorted         O(log n) range query, min, max
    AVLTree       by_name      (name, roll) -> record                      alphabetical listing
    Trie          names        name prefix -> roll numbers                 instant "search as you type"
    Stack         undo / redo  previous operations                         Undo / Redo
    CircularQueue activity     last 25 actions                             activity feed
    BinaryHeap    (on demand)  top-k by CGPA                               rank list / toppers

Every change goes through add / update / delete, which keep all the indexes
consistent and save the data to a JSON file.
"""
import threading
import time
from copy import deepcopy
from datetime import datetime

from .ds import (DynamicArray, HashTable, AVLTree, Trie, Stack, CircularQueue, top_k,
                 ALGORITHMS, linear_search, binary_search)
from .models import Student, validate, ValidationError, DEPARTMENTS
from . import storage


class NotFound(KeyError):
    pass


class Duplicate(ValueError):
    pass


SORT_KEYS = {
    "roll_no": lambda s: s.roll_no,
    "name": lambda s: (s.name.lower(), s.roll_no),
    "cgpa": lambda s: (s.cgpa, s.roll_no),
    "percentage": lambda s: (s.percentage, s.roll_no),
    "attendance": lambda s: (s.attendance, s.roll_no),
    "department": lambda s: (s.department, s.roll_no),
    "year": lambda s: (s.year, s.roll_no),
}


class StudentRepository:
    def __init__(self, path=None, autosave=True):
        self.path = path
        self.autosave = autosave and path is not None
        self.lock = threading.RLock()
        self.records = DynamicArray()
        self.by_roll = HashTable()
        self.by_cgpa = AVLTree()
        self.by_name = AVLTree()
        self.names = Trie()
        self.undo_stack = Stack(limit=50)
        self.redo_stack = Stack(limit=50)
        self.activity = CircularQueue(25)

    # ================================================================ indexing helpers
    def _index(self, s):
        self.by_roll.put(s.roll_no, s)
        self.by_cgpa.insert((s.cgpa, s.roll_no), s)
        self.by_name.insert((s.name.lower(), s.roll_no), s)
        for word in s.name.split():
            self.names.insert(word, s.roll_no)
        self.names.insert(s.roll_no, s.roll_no)        # prefix search also works on roll numbers

    def _unindex(self, s):
        self.by_roll.remove(s.roll_no)
        self.by_cgpa.delete((s.cgpa, s.roll_no))
        self.by_name.delete((s.name.lower(), s.roll_no))
        for word in s.name.split():
            self.names.remove(word, s.roll_no)
        self.names.remove(s.roll_no, s.roll_no)

    def _log(self, action, s, detail=""):
        self.activity.enqueue({"time": datetime.now().strftime("%H:%M:%S"), "action": action,
                               "roll_no": s.roll_no, "name": s.name, "detail": detail})

    def _save(self):
        if self.autosave:
            storage.save_json(self.path, [s.to_dict(full=False) for s in self.records])

    # ================================================================ load
    def load(self, records):
        with self.lock:
            self.records.clear(); self.by_roll.clear(); self.by_cgpa.clear()
            self.by_name.clear(); self.names.clear()
            for d in records:
                s = d if isinstance(d, Student) else Student.from_dict(d)
                if s.roll_no in self.by_roll:
                    continue
                self.records.append(s)
                self._index(s)
            self.undo_stack.clear(); self.redo_stack.clear()
        return len(self.records)

    # ================================================================ CRUD
    def add(self, data, record_undo=True):
        with self.lock:
            clean = validate(data)
            if clean["roll_no"] in self.by_roll:                      # O(1) duplicate check
                raise Duplicate(f"roll number {clean['roll_no']} already exists")
            if any(s.email == clean["email"] for s in self.records):   # O(n) scan
                raise ValidationError({"email": "already used by another student"})
            s = Student(**clean)
            self.records.append(s)                                     # O(1) amortised
            self._index(s)
            if record_undo:
                self.undo_stack.push(("add", None, s.to_dict(full=False)))
                self.redo_stack.clear()
            self._log("Added", s, f"CGPA {s.cgpa}")
            self._save()
            return s

    def get(self, roll_no):
        s = self.by_roll.get(str(roll_no).upper())                     # O(1)
        if s is None:
            raise NotFound(roll_no)
        return s

    def update(self, roll_no, data, record_undo=True):
        with self.lock:
            s = self.get(roll_no)
            merged = s.to_dict(full=False)
            merged.update({k: v for k, v in data.items() if k not in ("roll_no", "created_at", "updated_at")})
            if "marks" in data:
                merged["marks"] = data["marks"]
            clean = validate(merged, existing_roll=s.roll_no)
            if clean["email"] != s.email and any(o.email == clean["email"] for o in self.records if o is not s):
                raise ValidationError({"email": "already used by another student"})
            before = s.to_dict(full=False)
            changed = [k for k in clean if clean[k] != before.get(k)]
            if not changed:
                return s, []
            self._unindex(s)                                            # name / CGPA may change
            for k, v in clean.items():
                setattr(s, k, v)
            s.updated_at = datetime.now().isoformat(timespec="seconds")
            self._index(s)
            if record_undo:
                self.undo_stack.push(("update", before, s.to_dict(full=False)))
                self.redo_stack.clear()
            self._log("Updated", s, ", ".join(changed))
            self._save()
            return s, changed

    def delete(self, roll_no, record_undo=True):
        with self.lock:
            s = self.get(roll_no)
            self._unindex(s)
            self.records.remove_where(lambda r: r is s)                 # O(n) shift
            if record_undo:
                self.undo_stack.push(("delete", s.to_dict(full=False), None))
                self.redo_stack.clear()
            self._log("Deleted", s)
            self._save()
            return s

    # ================================================================ undo / redo (two stacks)
    def _apply(self, op, before, after, reverse):
        if op == "add":
            if reverse:
                self.delete(after["roll_no"], record_undo=False)
            else:
                self._restore(after)
        elif op == "delete":
            if reverse:
                self._restore(before)
            else:
                self.delete(before["roll_no"], record_undo=False)
        elif op == "update":
            target = before if reverse else after
            self.update(target["roll_no"], target, record_undo=False)

    def _restore(self, d):
        s = Student.from_dict(d)
        self.records.append(s)
        self._index(s)
        self._log("Restored", s)
        self._save()

    def undo(self):
        with self.lock:
            if self.undo_stack.is_empty():
                return None
            op = self.undo_stack.pop()
            self._apply(*op, reverse=True)
            self.redo_stack.push(op)
            return {"undone": op[0], "roll_no": (op[2] or op[1])["roll_no"]}

    def redo(self):
        with self.lock:
            if self.redo_stack.is_empty():
                return None
            op = self.redo_stack.pop()
            self._apply(*op, reverse=False)
            self.undo_stack.push(op)
            return {"redone": op[0], "roll_no": (op[2] or op[1])["roll_no"]}

    # ================================================================ search
    def search(self, q="", department="", year="", result="", cgpa_min=None, cgpa_max=None, section=""):
        """Combined search. Picks the fastest structure for the query and reports which one."""
        q = (q or "").strip()
        steps, method = 0, "DynamicArray scan (all records)"
        if cgpa_min is not None or cgpa_max is not None:
            lo = float(cgpa_min) if cgpa_min not in (None, "") else 0.0
            hi = float(cgpa_max) if cgpa_max not in (None, "") else 10.0
            pool = self.by_cgpa.range((lo, ""), (hi, "￿"))
            method = f"AVL range query CGPA {lo}–{hi}"
        else:
            pool = list(self.records)
        if q:
            exact = self.by_roll.get(q.upper())
            if exact is not None:
                pool = [exact] if exact in pool else []
                method = "HashTable lookup by roll number"
                steps = self.by_roll.last_probe
            else:
                words = q.split()
                ids = None
                for w in words:                                     # every word must match a prefix
                    found, st = self.names.ids_with_prefix(w)
                    steps += st
                    ids = found if ids is None else ids & found
                if ids:
                    pool = [s for s in pool if s.roll_no in ids]
                    method = ("Trie prefix search" + (" + AVL range" if "AVL" in method else ""))
                else:                                               # fall back to substring scan
                    ql = q.lower()
                    pool = [s for s in pool if ql in s.name.lower() or ql in s.email or ql in s.city.lower()
                            or ql in s.phone]
                    method = "Linear search (substring)"
                    steps = len(self.records)
        if department:
            pool = [s for s in pool if s.department == department]
        if year:
            pool = [s for s in pool if str(s.year) == str(year)]
        if section:
            pool = [s for s in pool if s.section == section]
        if result:
            pool = [s for s in pool if s.result == result]
        return pool, {"method": method, "steps": steps}

    def autocomplete(self, prefix, limit=8):
        ids, _ = self.names.ids_with_prefix(prefix)
        out = []
        for roll in sorted(ids)[:limit]:
            s = self.by_roll.get(roll)
            if s:
                out.append({"roll_no": s.roll_no, "name": s.name, "department": s.department})
        return out

    # ================================================================ display / sorting
    def sorted(self, items, key="roll_no", order="asc", algorithm="merge"):
        fn = ALGORITHMS.get(algorithm, ALGORITHMS["merge"])
        k = SORT_KEYS.get(key, SORT_KEYS["roll_no"])
        return fn(items, key=k, reverse=(order == "desc"))

    # ================================================================ rank list
    def rank_list(self, department="", k=None, year=""):
        pool = [s for s in self.records if (not department or s.department == department)
                and (not year or str(s.year) == str(year))]
        k = len(pool) if not k else min(int(k), len(pool))
        best = top_k(pool, k, score=lambda s: (s.cgpa, s.percentage, -int(s.roll_no[-3:])))
        ranked, prev, rank = [], None, 0
        for i, s in enumerate(best, 1):
            key = (s.cgpa, s.percentage)
            if key != prev:                     # standard competition ranking: 1, 2, 2, 4
                rank = i
                prev = key
            ranked.append((rank, s))
        return ranked

    def rank_of(self, s):
        """Overall and department rank of one student."""
        overall = 1 + sum(1 for o in self.records if (o.cgpa, o.percentage) > (s.cgpa, s.percentage))
        dept = 1 + sum(1 for o in self.records if o.department == s.department
                       and (o.cgpa, o.percentage) > (s.cgpa, s.percentage))
        dept_n = sum(1 for o in self.records if o.department == s.department)
        return {"overall": overall, "of": len(self.records), "department": dept, "department_of": dept_n}

    # ================================================================ benchmark (DS Lab)
    def search_benchmark(self, roll_no):
        roll_no = roll_no.upper()
        items = list(self.records)
        t = time.perf_counter()
        idx, lin_steps = linear_search(items, roll_no, key=lambda s: s.roll_no)
        lin_ms = (time.perf_counter() - t) * 1000
        sorted_items, _ = ALGORITHMS["merge"](items, key=lambda s: s.roll_no)
        t = time.perf_counter()
        bidx, bin_steps = binary_search(sorted_items, roll_no, key=lambda s: s.roll_no)
        bin_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        found = self.by_roll.get(roll_no)
        hash_ms = (time.perf_counter() - t) * 1000
        avl_found = None
        if found:
            avl_found = self.by_cgpa.find((found.cgpa, found.roll_no))
        return {
            "roll_no": roll_no, "n": len(items), "found": found is not None,
            "linear": {"steps": lin_steps, "ms": round(lin_ms, 4), "complexity": "O(n)"},
            "binary": {"steps": bin_steps, "ms": round(bin_ms, 4), "complexity": "O(log n)", "needs": "sorted array"},
            "hash": {"steps": self.by_roll.last_probe, "ms": round(hash_ms, 4), "complexity": "O(1) average",
                     "probe": self.by_roll.probe(roll_no)},
            "avl": {"steps": self.by_cgpa.last_steps if avl_found else None, "complexity": "O(log n)"},
        }

    def sort_benchmark(self, key="cgpa"):
        items = list(self.records)
        out = []
        for name, fn in ALGORITHMS.items():
            _, st = fn(items, key=SORT_KEYS.get(key, SORT_KEYS["cgpa"]))
            out.append(st)
        return out

    def ds_state(self):
        return {
            "array": self.records.stats(),
            "hash": self.by_roll.stats(),
            "avl_cgpa": self.by_cgpa.stats(),
            "avl_name": self.by_name.stats(),
            "trie": self.names.stats(),
            "undo": [self._describe(op) for op in self.undo_stack.to_list()[:10]],
            "redo": [self._describe(op) for op in self.redo_stack.to_list()[:10]],
            "undo_size": len(self.undo_stack), "redo_size": len(self.redo_stack),
            "queue": self.activity.state(),
            "activity": self.activity.to_list(),
            "tree": self.by_cgpa.snapshot(4, label=lambda k, v: f"{k[0]:.2f}"),
        }

    @staticmethod
    def _describe(op):
        kind, before, after = op
        d = after or before
        return {"op": kind, "roll_no": d["roll_no"], "name": d["name"]}

    def __len__(self):
        return len(self.records)

    def all(self):
        return list(self.records)
