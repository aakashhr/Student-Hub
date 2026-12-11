"""Tests for StudentRepository: CRUD keeps every index consistent, undo/redo, search, ranks."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from studenthub.repository import StudentRepository, NotFound, Duplicate
from studenthub.models import ValidationError, grade_for
from studenthub.seed import generate
from studenthub import storage, analytics

NEW = {"roll_no": "2026CSE901", "name": "Sarvambh S", "department": "CSE", "year": 1, "section": "A",
       "gender": "Male", "dob": "2007-03-14", "email": "sarvambh.test@alliance.edu.in", "phone": "9876543210",
       "city": "Bengaluru", "attendance": 91.5,
       "marks": {"Data Structures": 95, "Database Systems": 88, "Operating Systems": 79,
                 "Computer Networks": 91, "Discrete Mathematics": 84}}


def consistent(test, repo):
    """Every structure must hold exactly the same set of students."""
    rolls = sorted(s.roll_no for s in repo.records)
    test.assertEqual(len(set(rolls)), len(rolls))
    test.assertEqual(sorted(repo.by_roll.keys()), rolls)
    test.assertEqual(sorted(k[1] for k, _ in repo.by_cgpa.inorder()), rolls)
    test.assertEqual(sorted(k[1] for k, _ in repo.by_name.inorder()), rolls)
    test.assertTrue(repo.by_cgpa.is_balanced())
    for s in repo.records:
        test.assertIs(repo.by_roll.get(s.roll_no), s)
        test.assertIs(repo.by_cgpa.find((s.cgpa, s.roll_no)), s)
        test.assertIn(s.roll_no, repo.names.ids_with_prefix(s.name.split()[0][:3])[0])


class TestRepository(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "students.json")
        self.repo = StudentRepository(self.path)
        self.repo.load(generate())

    def test_seed_loaded(self):
        self.assertEqual(len(self.repo), 150)
        consistent(self, self.repo)

    def test_add_get_and_saved(self):
        s = self.repo.add(NEW)
        self.assertEqual(self.repo.get("2026cse901").name, "Sarvambh S")
        self.assertEqual(s.cgpa, round((10 * 4 + 9 * 4 + 8 * 4 + 10 * 3 + 9 * 3) / 18, 2))
        self.assertEqual(s.result, "PASS")
        consistent(self, self.repo)
        saved = storage.load_json(self.path)
        self.assertIn("2026CSE901", [d["roll_no"] for d in saved])

    def test_duplicate_and_validation(self):
        self.repo.add(NEW)
        with self.assertRaises(Duplicate):
            self.repo.add(NEW)
        bad = dict(NEW, roll_no="CSE1", email="nope", phone="12345", attendance=140,
                   marks=dict(NEW["marks"], **{"Data Structures": 120}))
        with self.assertRaises(ValidationError) as cm:
            self.repo.add(bad)
        for f in ("roll_no", "email", "phone", "attendance", "marks.Data Structures"):
            self.assertIn(f, cm.exception.errors)
        dup_mail = dict(NEW, roll_no="2026CSE902")
        with self.assertRaises(ValidationError):
            self.repo.add(dup_mail)

    def test_update_reindexes(self):
        s = self.repo.add(NEW)
        old_cgpa = s.cgpa
        self.repo.update(s.roll_no, {"name": "Aakash HR", "marks": dict(NEW["marks"], **{"Data Structures": 35})})
        self.assertEqual(self.repo.get(s.roll_no).name, "Aakash Hr")
        self.assertLess(s.cgpa, old_cgpa)
        self.assertEqual(s.result, "FAIL")
        self.assertNotIn(s.roll_no, self.repo.names.ids_with_prefix("sarvambh")[0])
        self.assertIn(s.roll_no, self.repo.names.ids_with_prefix("aakash")[0])
        consistent(self, self.repo)

    def test_delete_then_undo_redo(self):
        roll = self.repo.records[10].roll_no
        self.repo.delete(roll)
        with self.assertRaises(NotFound):
            self.repo.get(roll)
        self.assertEqual(len(self.repo), 149)
        consistent(self, self.repo)
        self.repo.undo()
        self.assertEqual(self.repo.get(roll).roll_no, roll)
        consistent(self, self.repo)
        self.repo.redo()
        self.assertEqual(len(self.repo), 149)
        self.assertIsNone(self.repo.redo())

    def test_undo_add_and_update(self):
        s = self.repo.add(NEW)
        self.repo.update(s.roll_no, {"city": "Mysuru"})
        self.repo.undo()
        self.assertEqual(self.repo.get(s.roll_no).city, "Bengaluru")
        self.repo.undo()
        self.assertNotIn(s.roll_no, self.repo.by_roll)
        self.assertEqual(len(self.repo), 150)
        consistent(self, self.repo)
        self.assertIsNone(self.repo.undo())

    def test_search_paths(self):
        s = self.repo.records[5]
        pool, info = self.repo.search(s.roll_no)
        self.assertEqual(pool, [s]); self.assertIn("HashTable", info["method"])
        first = s.name.split()[0]
        pool, info = self.repo.search(first[:3])
        self.assertIn(s, pool); self.assertIn("Trie", info["method"])
        self.assertTrue(all(any(w.lower().startswith(first[:3].lower()) for w in p.name.split()) or
                            p.roll_no.lower().startswith(first[:3].lower()) for p in pool))
        pool, info = self.repo.search(cgpa_min=8, cgpa_max=9)
        self.assertTrue(pool and all(8 <= p.cgpa <= 9 for p in pool)); self.assertIn("AVL", info["method"])
        self.assertEqual(len(pool), sum(1 for p in self.repo.records if 8 <= p.cgpa <= 9))
        pool, info = self.repo.search(s.city)
        self.assertIn(s, pool)
        pool, _ = self.repo.search(department="ECE", result="PASS")
        self.assertTrue(all(p.department == "ECE" and p.result == "PASS" for p in pool))

    def test_sorted_and_rank_list(self):
        rows, st = self.repo.sorted(self.repo.all(), "cgpa", "desc", "quick")
        self.assertEqual([r.cgpa for r in rows], sorted([r.cgpa for r in rows], reverse=True))
        self.assertEqual(st["n"], 150)
        ranked = self.repo.rank_list(k=10)
        self.assertEqual(len(ranked), 10)
        self.assertEqual(ranked[0][0], 1)
        scores = [(s.cgpa, s.percentage) for _, s in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))
        best = max(self.repo.records, key=lambda s: (s.cgpa, s.percentage))
        self.assertEqual(ranked[0][1].cgpa, best.cgpa)
        self.assertEqual(self.repo.rank_of(ranked[0][1])["overall"], 1)

    def test_benchmarks_and_state(self):
        roll = self.repo.records[100].roll_no
        b = self.repo.search_benchmark(roll)
        self.assertTrue(b["found"])
        self.assertEqual(b["linear"]["steps"], 101)
        self.assertLessEqual(b["binary"]["steps"], 8)
        self.assertLessEqual(b["hash"]["steps"], 5)
        st = self.repo.ds_state()
        self.assertEqual(st["array"]["size"], 150)
        self.assertTrue(st["avl_cgpa"]["balanced"])

    def test_csv_round_trip(self):
        text = storage.to_csv(self.repo.all()[:5])
        other = StudentRepository()
        added = [other.add(r) for r in storage.from_csv(text)]
        self.assertEqual(len(added), 5)
        for s in added:
            self.assertEqual(s.cgpa, self.repo.get(s.roll_no).cgpa)

    def test_grades_and_analytics(self):
        self.assertEqual(grade_for(90), ("O", 10))
        self.assertEqual(grade_for(39.5), ("F", 0))
        self.assertEqual(grade_for(40), ("P", 4))
        ov = analytics.overview(self.repo.all())
        self.assertEqual(sum(ov["results"].values()), 150)
        subj = analytics.subject_stats(self.repo.all(), "CSE")
        self.assertEqual(len(subj), 5)
        cse = [s for s in self.repo.all() if s.department == "CSE"]
        self.assertEqual(subj[0]["max"], max(s.marks["Data Structures"] for s in cse))
        self.assertEqual(sum(b["count"] for b in analytics.cgpa_histogram(self.repo.all())), 150)


if __name__ == "__main__":
    unittest.main()
