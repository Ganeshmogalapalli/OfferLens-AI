import math
import unittest
from pathlib import Path
import joblib
from engine import details, inspect_offer, samples, opportunity_summary
from streamlit.testing.v1 import AppTest


class ReviewTests(unittest.TestCase):
    def test_explanations(self):
        for filename in ["india.joblib"]:
            bundle = joblib.load(filename)
            for i, sample in enumerate(samples):
                score, notes, groups, base, other = inspect_offer(bundle, sample)
                total = base + other + sum(v for group in groups for _, v in group)
                self.assertAlmostEqual(score, 1 / (1 + math.exp(-total)), places=6)
                self.assertEqual(len(notes), 3 if i else 0)
            self.assertFalse(inspect_offer(bundle, "Do not pay a registration fee.")[1])

    def test_summary(self):
        summary = opportunity_summary(samples[0])
        self.assertIn("2027", summary["Who can apply"][0])
        self.assertIn("Python", summary["Skills and experience"][0])
        self.assertFalse(summary["Pay and benefits"])
        structured = opportunity_summary("Requirements:\n- SQL\n- Excel\nStipend: INR 10000\nDuration: 3 months")
        self.assertEqual(structured["Skills and experience"], ["SQL", "Excel"])
        self.assertEqual(structured["Pay and benefits"], ["Stipend: INR 10000"])

    def test_single_model(self):
        from unittest.mock import patch
        import streamlit as st
        st.cache_resource.clear()
        with patch("joblib.load", wraps=joblib.load) as loader:
            app = AppTest.from_file("app.py", default_timeout=60).run()
            loader.assert_not_called()
            self.assertFalse(app.selectbox)
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("Internship overview", [item.value for item in app.subheader])
            app.button[1].click().run()
            self.assertNotIn("Internship overview", [item.value for item in app.subheader])
            loader.assert_called_once()
            self.assertEqual(Path(loader.call_args.args[0]).name, "india.joblib")

    def test_details(self):
        fields = list(details("Remote internship. Contact hr@example.org. Pay INR 12000 per month."))
        self.assertEqual([row[0] for row in fields], ["Email", "Amounts", "Work setup", "Contract"])

    def test_review(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.button[1].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "3")
        self.assertCountEqual([tab.label for tab in app.tabs], ["Check offer", "Career match", "Compare", "Warnings", "Offer details", "Why this score?"])
        app.button[3].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.metric)
        self.assertFalse(app.text_area[0].value)
