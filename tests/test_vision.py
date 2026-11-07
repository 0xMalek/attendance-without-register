"""Small real-model integration checks for decisions the webcam flow depends on.

The public demo script performs the complete held-out dataset evaluation. These
checks focus on enrollment and safe handling of absent or ambiguous faces.
"""

from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from attendance.storage import Gallery
from attendance.vision import FaceEngine


ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
PUBLIC = ROOT / "data/public_samples/orl"
ASSETS_READY = all(path.is_file() for path in (
    MODELS / FaceEngine.DETECTOR_FILENAME,
    MODELS / FaceEngine.RECOGNIZER_FILENAME,
    PUBLIC / "s1/1.pgm",
    PUBLIC / "s1/8.pgm",
    PUBLIC / "s2/1.pgm",
))


@unittest.skipUnless(ASSETS_READY, "Download the project models and public dataset first.")
class RealVisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = FaceEngine(MODELS)
        cls.face = cv2.imread(str(PUBLIC / "s1/1.pgm"))

    def test_blank_image_never_produces_an_identity(self):
        blank = np.zeros((320, 320, 3), dtype=np.uint8)
        result = self.engine.recognize(blank, {})
        self.assertEqual(result["status"], "no_face")
        self.assertIsNone(result["student_id"])
        self.assertIsNone(result["score"])
        with self.assertRaisesRegex(ValueError, "No face detected"):
            self.engine.embedding(blank)

    def test_enrollment_identifies_separate_public_image(self):
        with tempfile.TemporaryDirectory() as directory:
            gallery = Gallery(Path(directory) / "gallery.json")
            vectors = [self.engine.embedding(cv2.imread(str(PUBLIC / f"s1/{i}.pgm")))
                       for i in range(1, 6)]
            gallery.enroll("public_s01", "AT&T subject 01", vectors)
            gallery.save()
            result = self.engine.recognize(cv2.imread(str(PUBLIC / "s1/8.pgm")), Gallery(gallery.path))
        self.assertEqual(result["status"], "recognized")
        self.assertEqual(result["student_id"], "public_s01")
        self.assertGreaterEqual(result["score"], 0.363)
        self.assertEqual(vectors[0].shape, (128,))
        self.assertAlmostEqual(float(np.linalg.norm(vectors[0])), 1.0, places=5)

    def test_multiple_faces_do_not_produce_an_attendance_identity(self):
        composite = np.full((250, 350, 3), 128, dtype=np.uint8)
        composite[65:177, 35:127] = self.face
        composite[65:177, 220:312] = cv2.imread(str(PUBLIC / "s2/1.pgm"))
        self.assertEqual(len(self.engine.detect(composite)), 2)
        result = self.engine.recognize(composite, {})
        self.assertEqual(result["status"], "multiple_faces")
        self.assertIsNone(result["student_id"])
        with self.assertRaisesRegex(ValueError, "Multiple faces detected"):
            self.engine.embedding(composite)

    def test_valid_face_without_enrollment_is_unknown(self):
        result = self.engine.recognize(self.face, {})
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["student_id"])
        self.assertIsNone(result["score"])

    def test_missing_models_have_actionable_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "Missing or incomplete model"):
                FaceEngine(directory)

    def test_invalid_thresholds_are_rejected(self):
        for threshold in (float("nan"), float("inf"), -1.01, 1.01):
            with self.subTest(threshold=threshold):
                with self.assertRaisesRegex(ValueError, "Recognition threshold"):
                    self.engine.recognize(self.face, {}, threshold)
        with self.assertRaisesRegex(ValueError, "Detection threshold"):
            FaceEngine(MODELS, detection_threshold=float("nan"))


if __name__ == "__main__":
    unittest.main()
