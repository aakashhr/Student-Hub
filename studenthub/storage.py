"""Saving and loading: JSON file (atomic write) and CSV import / export."""
import csv
import io
import json
import os
import tempfile

from .models import SUBJECTS

CSV_FIELDS = ["roll_no", "name", "department", "year", "section", "gender", "dob", "email", "phone",
              "city", "attendance", "subject_1", "mark_1", "subject_2", "mark_2", "subject_3", "mark_3",
              "subject_4", "mark_4", "subject_5", "mark_5"]


def load_json(path):
    if not path or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, records):
    """Writes to a temporary file first, then renames it, so a crash never leaves half a file."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def to_csv(students):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(CSV_FIELDS + ["total", "percentage", "cgpa", "result"])
    for s in students:
        row = [s.roll_no, s.name, s.department, s.year, s.section, s.gender, s.dob, s.email, s.phone,
               s.city, s.attendance]
        for subj, mark in s.marks.items():
            row += [subj, mark]
        row += [""] * (len(CSV_FIELDS) - len(row))
        row += [s.total, s.percentage, s.cgpa, s.result]
        w.writerow(row)
    return buf.getvalue()


def from_csv(text):
    """Parses CSV text into dicts ready for validation. Accepts the export format."""
    rows = []
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    for r in reader:
        r = {(k or "").strip(): (v or "").strip() for k, v in r.items()}
        marks = {}
        for i in range(1, 6):
            subj, mark = r.get(f"subject_{i}"), r.get(f"mark_{i}")
            if subj:
                marks[subj] = mark
        if not marks and r.get("department", "").upper() in SUBJECTS:   # columns named after subjects
            for subj, _ in SUBJECTS[r["department"].upper()]:
                if subj in r:
                    marks[subj] = r[subj]
        d = {k: r.get(k, "") for k in CSV_FIELDS[:11]}
        d["marks"] = marks
        rows.append(d)
    return rows
