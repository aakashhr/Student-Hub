"""Student record, validation and the grading rules."""
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, date

DEPARTMENTS = {
    "CSE": "Computer Science and Engineering",
    "AIML": "Artificial Intelligence and Machine Learning",
    "ECE": "Electronics and Communication Engineering",
    "EEE": "Electrical and Electronics Engineering",
    "ME": "Mechanical Engineering",
    "CIVIL": "Civil Engineering",
}

# Five subjects per department with their credits (total 18 credits).
SUBJECTS = {
    "CSE": [("Data Structures", 4), ("Database Systems", 4), ("Operating Systems", 4), ("Computer Networks", 3), ("Discrete Mathematics", 3)],
    "AIML": [("Machine Learning", 4), ("Data Structures", 4), ("Probability and Statistics", 4), ("Python Programming", 3), ("Linear Algebra", 3)],
    "ECE": [("Signals and Systems", 4), ("Analog Circuits", 4), ("Digital Electronics", 4), ("Microprocessors", 3), ("Engineering Mathematics", 3)],
    "EEE": [("Electrical Machines", 4), ("Power Systems", 4), ("Control Systems", 4), ("Network Analysis", 3), ("Engineering Mathematics", 3)],
    "ME": [("Thermodynamics", 4), ("Fluid Mechanics", 4), ("Strength of Materials", 4), ("Machine Design", 3), ("Engineering Mathematics", 3)],
    "CIVIL": [("Structural Analysis", 4), ("Surveying", 4), ("Geotechnical Engineering", 4), ("Building Materials", 3), ("Engineering Mathematics", 3)],
}

# Grade bands (10-point scale, as used by most Indian universities)
GRADES = [(90, "O", 10), (80, "A+", 9), (70, "A", 8), (60, "B+", 7), (50, "B", 6), (45, "C", 5), (40, "P", 4), (0, "F", 0)]
PASS_MARK = 40
MIN_ATTENDANCE = 75

ROLL_RE = re.compile(r"^\d{4}[A-Z]{2,5}\d{3}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,59}$")


def grade_for(mark):
    for cutoff, letter, point in GRADES:
        if mark >= cutoff:
            return letter, point
    return "F", 0


class ValidationError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(f"{k}: {v}" for k, v in errors.items()))
        self.errors = errors


@dataclass
class Student:
    roll_no: str
    name: str
    department: str
    year: int
    section: str
    gender: str
    dob: str
    email: str
    phone: str
    city: str
    attendance: float
    marks: dict                       # subject -> mark out of 100
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # ------------------------------------------------------------ derived values (never stored)
    @property
    def subjects(self):
        return SUBJECTS[self.department]

    @property
    def total(self):
        return sum(self.marks.values())

    @property
    def percentage(self):
        return round(self.total / (len(self.marks) or 1), 2)

    @property
    def cgpa(self):
        """Credit-weighted grade point average on a 10-point scale."""
        credits = dict(self.subjects)
        num = sum(grade_for(m)[1] * credits.get(s, 3) for s, m in self.marks.items())
        den = sum(credits.get(s, 3) for s in self.marks)
        return round(num / den, 2) if den else 0.0

    @property
    def backlogs(self):
        return [s for s, m in self.marks.items() if m < PASS_MARK]

    @property
    def result(self):
        if self.attendance < MIN_ATTENDANCE:
            return "DETAINED"
        return "FAIL" if self.backlogs else "PASS"

    @property
    def grade(self):
        return grade_for(self.percentage)[0]

    def to_dict(self, full=True):
        d = asdict(self)
        if full:
            d.update(total=self.total, percentage=self.percentage, cgpa=self.cgpa, result=self.result,
                     grade=self.grade, backlogs=self.backlogs, department_name=DEPARTMENTS[self.department],
                     subject_grades={s: grade_for(m)[0] for s, m in self.marks.items()})
        return d

    @classmethod
    def from_dict(cls, d):
        keys = cls.__dataclass_fields__.keys()
        return cls(**{k: d[k] for k in keys if k in d})


def validate(data, existing_roll=None):
    """Cleans and checks a submitted record. Returns a dict ready for Student(**...)."""
    e = {}
    out = {}
    roll = str(data.get("roll_no", "")).strip().upper()
    if existing_roll:
        roll = existing_roll
    elif not ROLL_RE.match(roll):
        e["roll_no"] = "use the format 2023CSE001 (year, branch, 3 digits)"
    out["roll_no"] = roll

    name = " ".join(str(data.get("name", "")).split())
    if not NAME_RE.match(name):
        e["name"] = "2–60 letters, spaces, dots or hyphens"
    out["name"] = name.title()

    dept = str(data.get("department", "")).strip().upper()
    if dept not in DEPARTMENTS:
        e["department"] = "choose one of " + ", ".join(DEPARTMENTS)
    out["department"] = dept

    try:
        year = int(data.get("year", 0))
        if not 1 <= year <= 4:
            raise ValueError
    except (TypeError, ValueError):
        e["year"] = "must be 1 to 4"; year = 0
    out["year"] = year

    sec = str(data.get("section", "")).strip().upper()
    if sec not in ("A", "B", "C", "D"):
        e["section"] = "A, B, C or D"
    out["section"] = sec

    gender = str(data.get("gender", "")).strip().capitalize()
    if gender not in ("Male", "Female", "Other"):
        e["gender"] = "Male, Female or Other"
    out["gender"] = gender

    dob = str(data.get("dob", "")).strip()
    try:
        d = date.fromisoformat(dob)
        age = (date.today() - d).days / 365.25
        if not 15 <= age <= 40:
            e["dob"] = "age must be between 15 and 40"
    except ValueError:
        e["dob"] = "use YYYY-MM-DD"
    out["dob"] = dob

    email = str(data.get("email", "")).strip().lower()
    if not EMAIL_RE.match(email):
        e["email"] = "not a valid e-mail address"
    out["email"] = email

    phone = re.sub(r"[\s-]", "", str(data.get("phone", "")))
    if phone.startswith("+91"):
        phone = phone[3:]
    if not PHONE_RE.match(phone):
        e["phone"] = "10 digits starting with 6–9"
    out["phone"] = phone

    out["city"] = " ".join(str(data.get("city", "")).split()).title() or "Bengaluru"

    try:
        att = round(float(data.get("attendance", "")), 1)
        if not 0 <= att <= 100:
            raise ValueError
    except (TypeError, ValueError):
        e["attendance"] = "0 to 100"; att = 0.0
    out["attendance"] = att

    marks_in = data.get("marks") or {}
    marks = {}
    if dept in SUBJECTS:
        for subj, _ in SUBJECTS[dept]:
            raw = marks_in.get(subj, "")
            try:
                m = round(float(raw), 1)
                if not 0 <= m <= 100:
                    raise ValueError
                marks[subj] = int(m) if m == int(m) else m
            except (TypeError, ValueError):
                e[f"marks.{subj}"] = "0 to 100"
    out["marks"] = marks
    if e:
        raise ValidationError(e)
    return out
