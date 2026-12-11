"""Statistics for the analytics page: highest, lowest, average, rank and distributions.

The aggregates are computed in a single pass over the array where possible.
"""
import math

from .models import DEPARTMENTS, GRADES, grade_for, SUBJECTS
from .ds import merge_sort


def _summary(values):
    n = len(values)
    if n == 0:
        return {"n": 0, "min": None, "max": None, "mean": None, "median": None, "std": None}
    lo = hi = values[0]
    total = 0.0
    for v in values:                         # one pass for min, max and sum
        if v < lo: lo = v
        if v > hi: hi = v
        total += v
    mean = total / n
    var = sum((v - mean) ** 2 for v in values) / n
    s, _ = merge_sort(values)
    median = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    return {"n": n, "min": round(lo, 2), "max": round(hi, 2), "mean": round(mean, 2),
            "median": round(median, 2), "std": round(math.sqrt(var), 2)}


def overview(students):
    n = len(students)
    results = {"PASS": 0, "FAIL": 0, "DETAINED": 0}
    for s in students:
        results[s.result] += 1
    cg = _summary([s.cgpa for s in students])
    att = _summary([s.attendance for s in students])
    top = max(students, key=lambda s: (s.cgpa, s.percentage)) if students else None
    return {
        "students": n,
        "departments": len({s.department for s in students}),
        "pass_rate": round(100 * results["PASS"] / n, 1) if n else 0,
        "results": results,
        "cgpa": cg,
        "attendance": att,
        "low_attendance": sum(1 for s in students if s.attendance < 75),
        "with_backlogs": sum(1 for s in students if s.backlogs),
        "topper": {"roll_no": top.roll_no, "name": top.name, "cgpa": top.cgpa, "department": top.department} if top else None,
    }


def department_stats(students):
    out = []
    for code, name in DEPARTMENTS.items():
        group = [s for s in students if s.department == code]
        if not group:
            continue
        sm = _summary([s.cgpa for s in group])
        best = max(group, key=lambda s: (s.cgpa, s.percentage))
        out.append({"code": code, "name": name, "students": len(group), "avg_cgpa": sm["mean"],
                    "max_cgpa": sm["max"], "min_cgpa": sm["min"],
                    "pass_rate": round(100 * sum(1 for s in group if s.result == "PASS") / len(group), 1),
                    "avg_attendance": round(sum(s.attendance for s in group) / len(group), 1),
                    "topper": best.name, "topper_roll": best.roll_no})
    return out


def subject_stats(students, department):
    """Highest, lowest and average mark of every subject of one department, with who got them."""
    group = [s for s in students if s.department == department]
    out = []
    for subj, credits in SUBJECTS.get(department, []):
        rows = [(s.marks.get(subj), s) for s in group if subj in s.marks]
        if not rows:
            continue
        marks = [m for m, _ in rows]
        sm = _summary(marks)
        hi = [s.name for m, s in rows if m == sm["max"]]
        lo = [s.name for m, s in rows if m == sm["min"]]
        fails = sum(1 for m in marks if m < 40)
        out.append({"subject": subj, "credits": credits, **sm, "highest_by": hi[:3], "lowest_by": lo[:3],
                    "fail": fails, "pass_rate": round(100 * (len(marks) - fails) / len(marks), 1)})
    return out


def grade_distribution(students):
    counts = {letter: 0 for _, letter, _ in GRADES}
    for s in students:
        for m in s.marks.values():
            counts[grade_for(m)[0]] += 1
    return counts


def cgpa_histogram(students, width=0.5):
    """Counts per CGPA band; everything under 4.0 goes into one band."""
    bands = [{"bin": "below 4.0", "count": 0}]
    edges = [4.0 + i * width for i in range(int(6 / width))]
    bands += [{"bin": f"{b:.1f}–{b + width:.1f}", "count": 0} for b in edges]
    for s in students:
        if s.cgpa < 4.0:
            bands[0]["count"] += 1
        else:
            bands[1 + min(len(edges) - 1, int((s.cgpa - 4.0) // width))]["count"] += 1
    return bands


def attendance_vs_cgpa(students):
    return [{"x": s.attendance, "y": s.cgpa, "roll_no": s.roll_no, "name": s.name, "dept": s.department}
            for s in students]
