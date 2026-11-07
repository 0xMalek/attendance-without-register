"""Meaningful storage regressions; no camera or model downloads required."""

import csv
import json
import math
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from attendance.storage import AttendanceLog, Gallery


class GalleryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "gallery.json"

    def test_enrollment_round_trip_and_normalized_mean(self):
        gallery = Gallery(self.path)
        gallery.enroll("00123", "Student One", [[2, 0], [0, 3]])
        gallery.save()
        loaded = Gallery(self.path)
        self.assertEqual(loaded.get("00123")["name"], "Student One")
        vector = loaded.get("00123")["embedding"]
        self.assertAlmostEqual(vector[0], 1 / math.sqrt(2))
        self.assertAlmostEqual(sum(x * x for x in vector), 1.0)

    def test_reenrollment_replaces_identity_instead_of_adding_duplicate(self):
        gallery = Gallery(self.path)
        gallery.enroll("123", "Old Name", [[1, 0]])
        gallery.enroll("123", "New Name", [[0, 1]])
        gallery.save()
        loaded = Gallery(self.path)
        self.assertEqual(len(loaded.entries), 1)
        self.assertEqual(loaded.get("123"), {"name": "New Name", "embedding": [0.0, 1.0]})

    def test_invalid_ids_names_and_embeddings_rejected_without_mutation(self):
        gallery = Gallery(self.path)
        bad_cases = [
            ("../123", "Student", [[1, 0]]),
            ("123", "", [[1, 0]]),
            ("123", "Student", []),
            ("123", "Student", [[0, 0]]),
            ("123", "Student", [[float("nan"), 0]]),
            ("123", "Student", [[1, 0], [1, 0, 0]]),
        ]
        for student_id, name, vectors in bad_cases:
            with self.subTest(student_id=student_id, name=name, vectors=vectors):
                with self.assertRaises(ValueError):
                    gallery.enroll(student_id, name, vectors)
        self.assertEqual(gallery.entries, {})

    def test_malformed_gallery_not_silently_overwritten(self):
        self.path.write_text('{"version":1,"students":{"1":{"name":"A","embedding":[0,0]}}}', encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            Gallery(self.path)
        self.assertEqual(before, self.path.read_bytes())


class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "attendance.csv"
        self.timestamp = datetime(2026, 11, 7, 10, 30, tzinfo=timezone(timedelta(hours=2)))

    def test_duplicate_rejected_after_restart_and_id_kept_as_text(self):
        first = AttendanceLog(self.path)
        self.assertTrue(first.record("00123", "Student One", "lecture_1", 0.9, self.timestamp))
        restarted = AttendanceLog(self.path)
        self.assertFalse(restarted.record("00123", "Student One", "lecture_1", 0.95, self.timestamp))
        rows = restarted.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["student_id"], "00123")
        self.assertTrue(rows[0]["check_in_time"].endswith("+02:00"))

    def test_new_session_and_different_student_can_record(self):
        log = AttendanceLog(self.path)
        log.record("1", "A", "lecture_1", 0.8, self.timestamp)
        self.assertTrue(log.record("1", "A", "lecture_2", 0.8, self.timestamp))
        self.assertTrue(log.record("2", "B", "lecture_1", 0.8, self.timestamp))
        self.assertEqual(len(log.rows()), 3)

    def test_malformed_csv_rejected_and_unchanged(self):
        self.path.write_text("student_id,name\n1,A\n", encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            AttendanceLog(self.path)
        self.assertEqual(before, self.path.read_bytes())

    def test_invalid_record_has_no_side_effects(self):
        log = AttendanceLog(self.path)
        for student_id, name, session_id, score in [
            ("../1", "A", "session", 0.8),
            ("1", "A\nB", "session", 0.8),
            ("1", "A", "bad/session", 0.8),
            ("1", "A", "session", float("nan")),
            ("1", "A", "session", 1.5),
        ]:
            with self.subTest(student_id=student_id, name=name, session_id=session_id, score=score):
                with self.assertRaises(ValueError):
                    log.record(student_id, name, session_id, score)
        self.assertFalse(self.path.exists())

    def test_existing_inconsistent_timestamp_rejected(self):
        with self.path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=AttendanceLog.FIELDS)
            writer.writeheader()
            writer.writerow(dict(student_id="1", name="A", date="2026-11-06", session_id="session",
                                 check_in_time=self.timestamp.isoformat(), score="0.9"))
        with self.assertRaisesRegex(ValueError, "Date and check-in timestamp disagree"):
            AttendanceLog(self.path)


if __name__ == "__main__":
    unittest.main()
