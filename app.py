"""StudentHub - Student Record Management System (web app).

Run:  python app.py      then open http://127.0.0.1:5080
In VS Code: Terminal > Run Build Task (Ctrl+Shift+B).
"""
import os

from flask import (Flask, render_template, request, redirect, url_for, flash, jsonify, Response, abort)

from studenthub import analytics, storage
from studenthub.models import DEPARTMENTS, SUBJECTS, GRADES, PASS_MARK, MIN_ATTENDANCE, grade_for, ValidationError
from studenthub.repository import StudentRepository, NotFound, Duplicate, SORT_KEYS
from studenthub.seed import generate
from studenthub.ds import ALGORITHMS

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.environ.get("STUDENTHUB_DATA", os.path.join(BASE, "data", "students.json"))
PORT = int(os.environ.get("PORT", 5080))

app = Flask(__name__)
app.secret_key = os.environ.get("STUDENTHUB_SECRET", "studenthub-dev-secret")
app.json.sort_keys = False

repo = StudentRepository(DATA_FILE)


def _boot():
    records = storage.load_json(DATA_FILE)
    if not records:
        records = generate()
        storage.save_json(DATA_FILE, records)
    repo.load(records)


_boot()

ALGO_NAMES = {"merge": "Merge sort", "quick": "Quick sort", "heap": "Heap sort", "insertion": "Insertion sort"}
SORT_NAMES = {"roll_no": "Roll number", "name": "Name", "cgpa": "CGPA", "percentage": "Percentage",
              "attendance": "Attendance", "department": "Department", "year": "Year"}


@app.context_processor
def globals_():
    return {"DEPARTMENTS": DEPARTMENTS, "SUBJECTS": SUBJECTS, "total_students": len(repo),
            "undo_size": len(repo.undo_stack), "redo_size": len(repo.redo_stack), "grade_for": grade_for}


def form_to_data(form):
    data = {k: form.get(k, "") for k in ("roll_no", "name", "department", "year", "section", "gender", "dob",
                                          "email", "phone", "city", "attendance")}
    dept = data["department"].upper()
    data["marks"] = {subj: form.get(f"mark_{i}", "") for i, (subj, _) in enumerate(SUBJECTS.get(dept, []))}
    return data


# ===================================================================== pages
@app.route("/")
def dashboard():
    students = repo.all()
    return render_template("dashboard.html", ov=analytics.overview(students),
                           depts=analytics.department_stats(students),
                           hist=analytics.cgpa_histogram(students),
                           toppers=repo.rank_list(k=5), activity=repo.activity.to_list()[:8])


@app.route("/students")
def students():
    a = request.args
    q, dept, year, section, result = (a.get("q", ""), a.get("department", ""), a.get("year", ""),
                                      a.get("section", ""), a.get("result", ""))
    cmin, cmax = a.get("cgpa_min", ""), a.get("cgpa_max", "")
    sort, order, algo = a.get("sort", "roll_no"), a.get("order", "asc"), a.get("algo", "merge")
    if sort not in SORT_KEYS: sort = "roll_no"
    if algo not in ALGORITHMS: algo = "merge"
    try:
        pool, info = repo.search(q, dept, year, result, cmin or None, cmax or None, section)
    except ValueError:
        pool, info = repo.search(q, dept, year, result, None, None, section)
        flash("CGPA range must be numbers between 0 and 10.", "error")
    rows, sort_stats = repo.sorted(pool, sort, order, algo)
    per = 15
    pages = max(1, (len(rows) + per - 1) // per)
    page = min(max(1, int(a.get("page", 1) or 1)), pages)
    args = {k: v for k, v in a.items() if k != "page"}
    return render_template("students.html", rows=rows[(page - 1) * per: page * per], count=len(rows), page=page,
                           pages=pages, args=args, info=info, sort_stats=sort_stats, f=a, sort=sort, order=order,
                           algo=algo, ALGO_NAMES=ALGO_NAMES, SORT_NAMES=SORT_NAMES)


@app.route("/students/new", methods=["GET", "POST"])
def student_new():
    if request.method == "POST":
        data = form_to_data(request.form)
        try:
            s = repo.add(data)
            flash(f"Added {s.name} ({s.roll_no}). Hash table, AVL trees and trie were updated.", "ok")
            return redirect(url_for("student_detail", roll=s.roll_no))
        except (ValidationError, Duplicate) as e:
            errors = e.errors if isinstance(e, ValidationError) else {"roll_no": str(e)}
            return render_template("student_form.html", s=data, errors=errors, mode="new"), 400
    return render_template("student_form.html", s={"department": "CSE", "year": 1, "section": "A",
                                                   "city": "Bengaluru", "marks": {}}, errors={}, mode="new")


@app.route("/students/<roll>")
def student_detail(roll):
    try:
        s = repo.get(roll)
    except NotFound:
        abort(404)
    rows = []
    credits_total = points_total = 0
    for subj, cr in s.subjects:
        m = s.marks.get(subj, 0)
        g, p = grade_for(m)
        rows.append({"subject": subj, "credits": cr, "mark": m, "grade": g, "points": p, "cp": cr * p})
        credits_total += cr; points_total += cr * p
    return render_template("student_detail.html", s=s, rows=rows, credits_total=credits_total,
                           points_total=points_total, rank=repo.rank_of(s), PASS_MARK=PASS_MARK,
                           MIN_ATTENDANCE=MIN_ATTENDANCE, probe=repo.by_roll.probe(s.roll_no))


@app.route("/students/<roll>/edit", methods=["GET", "POST"])
def student_edit(roll):
    try:
        s = repo.get(roll)
    except NotFound:
        abort(404)
    if request.method == "POST":
        data = form_to_data(request.form)
        try:
            s, changed = repo.update(roll, data)
            flash(f"Updated {s.name}: " + (", ".join(changed) if changed else "nothing changed") + ".", "ok")
            return redirect(url_for("student_detail", roll=s.roll_no))
        except ValidationError as e:
            data["roll_no"] = s.roll_no
            return render_template("student_form.html", s=data, errors=e.errors, mode="edit"), 400
    return render_template("student_form.html", s=s.to_dict(), errors={}, mode="edit")


@app.post("/students/<roll>/delete")
def student_delete(roll):
    try:
        s = repo.delete(roll)
        flash(f"Deleted {s.name} ({s.roll_no}). Use Undo to bring the record back.", "ok")
    except NotFound:
        flash("No such student.", "error")
    return redirect(url_for("students"))


@app.post("/undo")
def undo():
    r = repo.undo()
    flash(f"Undo: reversed the last {r['undone']} of {r['roll_no']}." if r else "Nothing to undo.", "ok" if r else "info")
    return redirect(request.referrer or url_for("students"))


@app.post("/redo")
def redo():
    r = repo.redo()
    flash(f"Redo: applied the {r['redone']} of {r['roll_no']} again." if r else "Nothing to redo.", "ok" if r else "info")
    return redirect(request.referrer or url_for("students"))


@app.route("/ranklist")
def ranklist():
    dept, year, k = request.args.get("department", ""), request.args.get("year", ""), request.args.get("k", "25")
    try:
        k = max(1, min(500, int(k)))
    except ValueError:
        k = 25
    return render_template("ranklist.html", ranked=repo.rank_list(dept, k, year), dept=dept, year=year, k=k)


@app.route("/analytics")
def analytics_page():
    students = repo.all()
    dept = request.args.get("department", "CSE")
    if dept not in DEPARTMENTS:
        dept = "CSE"
    return render_template("analytics.html", ov=analytics.overview(students),
                           depts=analytics.department_stats(students), dept=dept,
                           subjects=analytics.subject_stats(students, dept),
                           grades=analytics.grade_distribution(students),
                           GRADES=GRADES)


@app.route("/ds-lab")
def ds_lab():
    roll = request.args.get("roll", "")
    first = repo.records[(2 * len(repo)) // 3].roll_no if len(repo) else ""   # a record deep in the array
    bench = repo.search_benchmark(roll or first) if len(repo) else None
    return render_template("ds_lab.html", st=repo.ds_state(), bench=bench, sorts=repo.sort_benchmark(),
                           roll=roll or first)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/import", methods=["GET", "POST"])
def import_csv():
    report = None
    if request.method == "POST":
        f = request.files.get("file")
        if not f or not f.filename:
            flash("Choose a CSV file first.", "error")
        else:
            text = f.read().decode("utf-8", errors="replace")
            report = {"added": [], "skipped": []}
            for i, row in enumerate(storage.from_csv(text), start=2):
                try:
                    s = repo.add(row)
                    report["added"].append(s.roll_no)
                except (ValidationError, Duplicate) as e:
                    report["skipped"].append({"line": i, "roll_no": row.get("roll_no", ""), "reason": str(e)})
            flash(f"Imported {len(report['added'])} students, skipped {len(report['skipped'])}.",
                  "ok" if report["added"] else "info")
    return render_template("import.html", report=report)


@app.route("/export.csv")
def export_csv():
    pool, _ = repo.search(request.args.get("q", ""), request.args.get("department", ""))
    rows, _ = repo.sorted(pool, "roll_no")
    return Response(storage.to_csv(rows), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=students.csv"})


@app.post("/reset")
def reset():
    records = generate()
    storage.save_json(DATA_FILE, records)
    repo.load(records)
    flash("Sample data restored: 150 students.", "ok")
    return redirect(url_for("dashboard"))


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify(error="not found"), 404
    return render_template("404.html"), 404


# ===================================================================== JSON API
@app.get("/api/students")
def api_list():
    a = request.args
    pool, info = repo.search(a.get("q", ""), a.get("department", ""), a.get("year", ""), a.get("result", ""),
                             a.get("cgpa_min") or None, a.get("cgpa_max") or None)
    rows, st = repo.sorted(pool, a.get("sort", "roll_no"), a.get("order", "asc"), a.get("algo", "merge"))
    return jsonify(count=len(rows), search=info, sort=st, students=[s.to_dict() for s in rows])


@app.post("/api/students")
def api_add():
    try:
        s = repo.add(request.get_json(force=True) or {})
        return jsonify(s.to_dict()), 201
    except ValidationError as e:
        return jsonify(error="validation failed", fields=e.errors), 400
    except Duplicate as e:
        return jsonify(error=str(e)), 409


@app.get("/api/students/<roll>")
def api_get(roll):
    try:
        s = repo.get(roll)
        return jsonify(student=s.to_dict(), rank=repo.rank_of(s), probe=repo.by_roll.probe(s.roll_no))
    except NotFound:
        return jsonify(error="not found"), 404


@app.put("/api/students/<roll>")
def api_update(roll):
    try:
        s, changed = repo.update(roll, request.get_json(force=True) or {})
        return jsonify(student=s.to_dict(), changed=changed)
    except NotFound:
        return jsonify(error="not found"), 404
    except ValidationError as e:
        return jsonify(error="validation failed", fields=e.errors), 400


@app.delete("/api/students/<roll>")
def api_delete(roll):
    try:
        return jsonify(deleted=repo.delete(roll).roll_no)
    except NotFound:
        return jsonify(error="not found"), 404


@app.post("/api/undo")
def api_undo():
    return jsonify(result=repo.undo())


@app.post("/api/redo")
def api_redo():
    return jsonify(result=repo.redo())


@app.get("/api/autocomplete")
def api_autocomplete():
    q = request.args.get("q", "")
    return jsonify(results=repo.autocomplete(q) if q.strip() else [], words=repo.names.words_with_prefix(q, 6))


@app.get("/api/ranklist")
def api_ranklist():
    ranked = repo.rank_list(request.args.get("department", ""), request.args.get("k") or 10, request.args.get("year", ""))
    return jsonify(ranklist=[{"rank": r, "roll_no": s.roll_no, "name": s.name, "department": s.department,
                              "cgpa": s.cgpa, "percentage": s.percentage} for r, s in ranked])


@app.get("/api/stats")
def api_stats():
    st = repo.all()
    return jsonify(overview=analytics.overview(st), departments=analytics.department_stats(st),
                   cgpa_histogram=analytics.cgpa_histogram(st), grades=analytics.grade_distribution(st),
                   scatter=analytics.attendance_vs_cgpa(st))


@app.get("/api/subjects/<dept>")
def api_subjects(dept):
    return jsonify(subjects=SUBJECTS.get(dept.upper(), []))


@app.get("/api/ds")
def api_ds():
    return jsonify(repo.ds_state())


@app.get("/api/ds/probe")
def api_probe():
    roll = request.args.get("roll", "")
    return jsonify(hash=repo.by_roll.probe(roll.upper()), benchmark=repo.search_benchmark(roll) if roll else None)


@app.get("/api/ds/sort")
def api_sort_bench():
    return jsonify(results=repo.sort_benchmark(request.args.get("key", "cgpa")))


@app.get("/api/health")
def health():
    return jsonify(status="ok", students=len(repo))


if __name__ == "__main__":
    print(f"\n  StudentHub is running:  http://127.0.0.1:{PORT}\n")
    app.run(host="127.0.0.1", port=PORT, debug=False)
