import unittest
from career import contacts, match, graduation_check
from engine import inspect_offer
import joblib


class CareerTests(unittest.TestCase):
    def test_skills(self):
        self.assertEqual(match("Java, JavaScript, Python, C++", "JS and C++"),
                         (["C++", "JavaScript"], ["Java", "Python"]))
        self.assertEqual(match("No recognised terms", "Java"), ([], []))
        self.assertEqual(match("Python 3, PostgreSQL. Docker is not required.",
                               "Python3 and Postgres. No experience with Docker."),
                         (["PostgreSQL", "Python"], []))
        self.assertEqual(match("Docker and SQL", "No experience with Docker. I use SQL."),
                         (["SQL"], ["Docker"]))

    def test_graduation(self):
        self.assertIn("No matching year", graduation_check("2027 batch", "Graduation: 2028"))
        self.assertFalse(graduation_check("Deadline May 2027", "Graduation: 2028"))

    def test_domains(self):
        results = list(contacts("hr@careers.example.com https://example.com.bad.test/ http://bit.ly/abc", "example.com"))
        self.assertIn("Matches supplied domain", results[0][2])
        self.assertIn("Different from supplied domain", results[1][2])
        self.assertIn("Shortened link hides destination", results[2][2])

    def test_regional(self):
        model = joblib.load("india.joblib")
        for text in ("पंजीकरण शुल्क जमा करें", "డబ్బు పంపండి"):
            score, notes, *_ = inspect_offer(model, text)
            self.assertIsNone(score)
            self.assertEqual(notes[0][0], "Payment request")
