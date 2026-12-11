"""End-to-end tests of the web pages and the JSON API (uses a temporary data file)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["STUDENTHUB_DATA"] = os.path.join(tempfile.mkdtemp(), "students.json")

import app as webapp  # noqa: E402

FORM = {"roll_no": "2026AIML777", "name": "Bhuvan J", "gender": "Male", "dob": "2007-08-01",
        "email": "bhuvan.j@alliance.edu.in", "phone": "8123456789", "city": "Chintamani",
        "department": "AIML", "year": "1", "section": "B", "attendance": "88",
        "mark_0": "91", "mark_1": "85", "mark_2": "77", "mark_3": "96", "mark_4": "69"}


class TestWebApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = webapp.app.test_client()

    def setUp(self):
        self.c.post("/reset")

    def test_pages_load(self):
        for url in ["/", "/students", "/students?q=pri&sort=cgpa&order=desc&algo=heap", "/students?cgpa_min=7&cgpa_max=8",
                    "/students/new", "/ranklist?k=10&department=CSE", "/analytics?department=ME", "/ds-lab",
                    "/import", "/about", "/export.csv"]:
            r = self.c.get(url)
            self.assertEqual(r.status_code, 200, url)
        self.assertEqual(self.c.get("/students/XYZ").status_code, 404)

    def test_add_view_edit_delete_undo_through_forms(self):
        r = self.c.post("/students/new", data=FORM, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Bhuvan J", r.data)
        self.assertIn(b"Report card", r.data)
        r = self.c.post("/students/2026AIML777/edit", data=dict(FORM, city="Kolar"), follow_redirects=True)
        self.assertIn(b"Kolar", r.data)
        r = self.c.post("/students/2026AIML777/delete", follow_redirects=True)
        self.assertIn(b"Deleted Bhuvan J", r.data)
        self.assertEqual(self.c.get("/students/2026AIML777").status_code, 404)
        self.c.post("/undo")
        self.assertEqual(self.c.get("/students/2026AIML777").status_code, 200)

    def test_form_shows_errors(self):
        r = self.c.post("/students/new", data=dict(FORM, email="bad", mark_0="150"))
        self.assertEqual(r.status_code, 400)
        self.assertIn(b"not a valid e-mail", r.data)
        self.assertIn(b"0 to 100", r.data)

    def test_api_crud(self):
        body = {"roll_no": "2026ME555", "name": "Aakash HR", "department": "ME", "year": 1, "section": "C",
                "gender": "Male", "dob": "2007-01-20", "email": "aakash.hr@alliance.edu.in", "phone": "9000012345",
                "city": "Bengaluru", "attendance": 79,
                "marks": {"Thermodynamics": 72, "Fluid Mechanics": 64, "Strength of Materials": 58,
                          "Machine Design": 81, "Engineering Mathematics": 77}}
        r = self.c.post("/api/students", json=body)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.c.post("/api/students", json=body).status_code, 409)
        r = self.c.get("/api/students/2026ME555").get_json()
        self.assertEqual(r["student"]["name"], "Aakash Hr")
        self.assertTrue(r["probe"]["found"])
        r = self.c.put("/api/students/2026ME555", json={"attendance": 70}).get_json()
        self.assertEqual(r["student"]["result"], "DETAINED")
        self.assertEqual(self.c.delete("/api/students/2026ME555").status_code, 200)
        self.assertEqual(self.c.get("/api/students/2026ME555").status_code, 404)
        self.assertIsNotNone(self.c.post("/api/undo").get_json()["result"])

    def test_api_search_rank_ds(self):
        d = self.c.get("/api/students?q=2025&department=CSE&sort=cgpa&order=desc").get_json()
        self.assertTrue(all(s["department"] == "CSE" for s in d["students"]))
        a = self.c.get("/api/autocomplete?q=san").get_json()
        self.assertTrue(all(any(w.lower().startswith("san") for w in s["name"].split()) for s in a["results"]))
        rl = self.c.get("/api/ranklist?k=3").get_json()["ranklist"]
        self.assertEqual(len(rl), 3)
        ds = self.c.get("/api/ds").get_json()
        self.assertEqual(ds["array"]["size"], 150)
        self.assertTrue(self.c.get("/api/ds/probe?roll=" + rl[0]["roll_no"]).get_json()["hash"]["found"])
        st = self.c.get("/api/stats").get_json()
        self.assertEqual(st["overview"]["students"], 150)

    def test_csv_export_import(self):
        csv_text = self.c.get("/export.csv").data
        self.assertTrue(csv_text.startswith(b"roll_no,name"))
        from io import BytesIO
        r = self.c.post("/import", data={"file": (BytesIO(csv_text), "students.csv")},
                        content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"Imported 0 students, skipped 150", r.data)     # all are duplicates


if __name__ == "__main__":
    unittest.main()
