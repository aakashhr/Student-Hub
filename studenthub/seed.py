"""Generates realistic sample students (same output every run: seed 2026)."""
import random
from datetime import date, timedelta

from .models import SUBJECTS, DEPARTMENTS

FIRST_M = ["Aarav", "Aditya", "Akash", "Arjun", "Bhuvan", "Chetan", "Darshan", "Dhruv", "Ganesh", "Harsha", "Ishaan",
           "Karthik", "Kiran", "Manoj", "Mohammed", "Naveen", "Nikhil", "Pranav", "Rahul", "Rohan", "Sachin",
           "Sai", "Sarvambh", "Shreyas", "Siddharth", "Suhas", "Tejas", "Varun", "Vikram", "Yash", "Abhishek",
           "Anand", "Deepak", "Gautham", "Lohith", "Prajwal", "Rakesh", "Sandeep", "Vinay", "Yuvaraj"]
FIRST_F = ["Aishwarya", "Ananya", "Bhavana", "Chaitra", "Deepika", "Divya", "Gayathri", "Harini", "Isha", "Keerthana",
           "Kavya", "Lakshmi", "Meghana", "Nandini", "Navya", "Pooja", "Prerana", "Priya", "Rachana", "Ramya",
           "Sahana", "Shreya", "Sindhu", "Sneha", "Spoorthi", "Swathi", "Tanvi", "Varsha", "Vidya", "Zoya"]
LAST = ["Rao", "Reddy", "Sharma", "Gowda", "Kumar", "Nair", "Iyer", "Shetty", "Hegde", "Patil", "Joshi", "Naidu",
        "Menon", "Kulkarni", "Bhat", "Pillai", "Verma", "Gupta", "Prasad", "Murthy", "Khan", "Das", "Singh", "Jain"]
CITIES = ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Chennai", "Hyderabad", "Kolar", "Tumakuru", "Chintamani",
          "Davangere", "Belagavi", "Shivamogga", "Hosur", "Tirupati"]
DEPT_SIZE = {"CSE": 42, "AIML": 30, "ECE": 26, "EEE": 18, "ME": 20, "CIVIL": 14}
ADMIT_YEAR = {1: 2026, 2: 2025, 3: 2024, 4: 2023}


def generate(seed=2026):
    rng = random.Random(seed)
    students, used_emails = [], set()
    for dept, size in DEPT_SIZE.items():
        counters = {}
        for _ in range(size):
            year = rng.choices([1, 2, 3, 4], weights=[3, 3, 3, 4])[0]
            admit = ADMIT_YEAR[year]
            counters[admit] = counters.get(admit, 0) + 1
            roll = f"{admit}{dept}{counters[admit]:03d}"
            gender = rng.choices(["Male", "Female"], weights=[55, 45])[0]
            first = rng.choice(FIRST_M if gender == "Male" else FIRST_F)
            last = rng.choice(LAST)
            name = f"{first} {last}"
            base = f"{first}.{last}".lower()
            email = f"{base}{admit % 100}@alliance.edu.in"
            k = 2
            while email in used_emails:
                email = f"{base}{k}{admit % 100}@alliance.edu.in"; k += 1
            used_emails.add(email)
            dob = date(admit - 18, 1, 1) + timedelta(days=rng.randint(0, 600))
            ability = rng.gauss(67, 10.5)                       # one hidden "ability" per student
            attendance = round(min(99.0, max(58.0, rng.gauss(86, 6.5) + (ability - 67) * 0.25)), 1)
            marks = {}
            for subj, _ in SUBJECTS[dept]:
                m = ability + rng.gauss(0, 8) + (attendance - 86) * 0.3
                marks[subj] = int(round(min(98, max(22, m))))
            students.append({
                "roll_no": roll, "name": name, "department": dept, "year": year,
                "section": rng.choice("ABC"), "gender": gender, "dob": dob.isoformat(),
                "email": email, "phone": str(rng.choice([6, 7, 8, 9])) + "".join(str(rng.randint(0, 9)) for _ in range(9)),
                "city": rng.choice(CITIES), "attendance": attendance, "marks": marks,
                "created_at": f"2026-11-{rng.randint(1, 28):02d}T{rng.randint(9, 17):02d}:{rng.randint(0, 59):02d}:00",
            })
            students[-1]["updated_at"] = students[-1]["created_at"]
    rng.shuffle(students)                                     # arrival order is not sorted
    return students
