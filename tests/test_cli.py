"""Camera-free integration checks for confirmation and attendance writes."""
import contextlib
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from attendance import __main__ as cli
from attendance.storage import AttendanceLog, Gallery


def recognized(student_id="123"):
    return {"student_id": student_id, "name": f"Student {student_id}",
            "score": 0.8, "status": "recognized"}


def rejected(status):
    return {"student_id": None, "name": "Unknown", "score": None,
            "status": status}


class LiveAttendanceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.gallery = self.root / "gallery.json"
        gallery = Gallery(self.gallery)
        gallery.enroll("123", "Student 123", [[1.0, 0.0]])
        gallery.enroll("456", "Student 456", [[0.0, 1.0]])
        gallery.save()

    def arguments(self, csv_name="attendance.csv"):
        return SimpleNamespace(
            gallery=self.gallery, models=self.root / "models", camera=0,
            csv=self.root / csv_name, session="lecture-01", threshold=0.363,
            confirm_frames=5,
        )

    def run_sequence(self, results, args):
        """Use actual gallery/log storage while replacing camera and model IO."""
        engine = SimpleNamespace(recognize=Mock(side_effect=results))
        engine_factory = Mock(return_value=engine)
        camera = Mock()
        camera.isOpened.return_value = True
        camera.read.side_effect = [(True, object()) for _ in results]
        cv = Mock()
        cv.VideoCapture.return_value = camera
        cv.waitKey.side_effect = [-1] * (len(results) - 1) + [ord("q")]
        writes = []

        def log_factory(path):
            log = AttendanceLog(path)
            original_record = log.record

            def record(*values):
                writes.append((engine.recognize.call_count, values[0]))
                return original_record(*values)

            log.record = record
            return log

        with contextlib.redirect_stdout(io.StringIO()):
            code = cli._run(args, cv, engine_factory, Gallery, log_factory)
        self.assertEqual(code, 0)
        camera.release.assert_called_once()
        cv.destroyAllWindows.assert_called_once()
        return writes

    def test_every_unrecognized_status_resets_consecutive_confirmation(self):
        for status in ("unknown", "no_face", "multiple_faces"):
            with self.subTest(status=status):
                args = self.arguments(f"{status}.csv")
                results = [recognized()] * 4 + [rejected(status)] + [recognized()] * 5
                writes = self.run_sequence(results, args)
                self.assertEqual(writes, [(10, "123")])
                rows = AttendanceLog(args.csv).rows()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["student_id"], "123")

    def test_changing_identity_restarts_confirmation_and_extended_view_writes_once(self):
        args = self.arguments()
        results = [recognized()] * 4 + [recognized("456")] * 4 + [recognized()] * 8
        self.assertEqual(self.run_sequence(results, args), [(13, "123")])
        self.assertEqual(len(AttendanceLog(args.csv).rows()), 1)

    def test_camera_is_released_when_camera_read_fails(self):
        args = self.arguments()
        camera = Mock()
        camera.isOpened.return_value = True
        camera.read.return_value = (False, None)
        cv = Mock()
        cv.VideoCapture.return_value = camera
        engine_factory = Mock()
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "stopped returning frames"):
                cli._run(args, cv, engine_factory, Gallery, AttendanceLog)
        engine_factory.return_value.recognize.assert_not_called()
        camera.release.assert_called_once()
        cv.destroyAllWindows.assert_called_once()
        self.assertFalse(args.csv.exists())

    def test_unknown_still_image_never_creates_an_attendance_log(self):
        args = self.arguments()
        args.input = self.root / "photo.jpg"
        engine_factory = Mock()
        engine_factory.return_value.recognize.return_value = rejected("unknown")
        log_factory = Mock()
        with patch.object(cli, "_read_image", return_value=object()):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    cli._image(args, Mock(), Mock(), engine_factory, Gallery, log_factory), 0
                )
        log_factory.assert_not_called()
        self.assertFalse(args.csv.exists())

    def test_invalid_session_is_rejected_before_camera_open(self):
        for command in ("run", "image"):
            with self.subTest(command=command):
                arguments = [command, "--session", "../bad-session"]
                if command == "image":
                    arguments += ["--input", "unused.jpg"]
                with patch.object(cli, "_camera") as camera:
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as caught:
                            cli.main(arguments)
                self.assertEqual(caught.exception.code, 2)
                camera.assert_not_called()


if __name__ == "__main__":
    unittest.main()
