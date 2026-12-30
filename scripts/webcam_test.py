"""Temporary one-person walkthrough. All templates stay in memory."""
from pathlib import Path
import sys
import tempfile
import time

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attendance.storage import AttendanceLog, Gallery
from attendance.vision import FaceEngine


def walkthrough(frames, display, folder, pause=None):
    engine = FaceEngine(ROOT / "models")
    gallery = Gallery(folder / "temporary.json")
    public = ROOT / "data/public_samples/orl/s1"
    gallery.enroll("reference", "Public sample", [
        engine.embedding(cv2.imread(str(public / f"{i}.pgm"))) for i in range(1, 6)
    ])
    log = folder / "temporary.csv"
    messages = [
        "Before enrollment: checking against a public sample",
        "Enrolling locally: look at the camera",
        "Check in: face the camera again",
        "Repeat check-in: testing duplicate prevention",
    ]
    milestones = [
        "Unknown face  |  No attendance recorded",
        "Enrolled in memory  |  No photos saved",
        "Recognized  |  1 attendance row",
        "Duplicate blocked  |  Still 1 attendance row",
    ]
    stage, streak, vectors = 0, 0, []
    for frame in frames:
        status = ""
        if stage == 1:
            try:
                vectors.append(engine.embedding(frame))
                streak = len(vectors)
            except ValueError:
                status = "Show one face in good light"
        else:
            result = engine.recognize(frame, gallery, 0.363)
            status = result["status"].replace("_", " ")
            valid = status == "unknown" if stage == 0 else result["student_id"] == "demo"
            streak = streak + 1 if valid else 0
        if not display(frame, messages[stage], f"{status}   {streak}/5"):
            return False
        if streak < 5:
            continue
        if stage == 0:
            print("Before enrollment: rejected as unknown on 5 frames.", flush=True)
        elif stage == 1:
            gallery.enroll("demo", "Demo", vectors)
            print("Enrolled in memory from 5 separate frames.", flush=True)
        else:
            added = AttendanceLog(log).record("demo", "Demo", "trial", result["score"])
            if added != (stage == 2) or len(AttendanceLog(log).rows()) != 1:
                raise RuntimeError("Unexpected attendance log state.")
            print("Recognized and logged." if added else "Duplicate blocked. Exactly one row.", flush=True)
        if pause and not pause(milestones[stage], stage == 3):
            return stage == 3
        stage += 1
        streak = 0
        if stage == len(messages):
            return True
    return False


def camera_test():
    title = "Attendance without a register  /  Live demo"
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY)
    try:
        if not camera.isOpened():
            raise RuntimeError("Cannot open the camera. Close other camera apps and check access.")
        def display(frame, message, detail):
            view = cv2.flip(frame, 1)
            view = cv2.resize(view, (800, round(800 * view.shape[0] / view.shape[1])))
            cv2.rectangle(view, (0, 0), (800, 86), (47, 36, 17), -1)
            for y, line in [(31, message), (64, detail + "    |    Esc to end")]:
                cv2.putText(view, line, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                            (232, 243, 242), 1, cv2.LINE_AA)
            cv2.imshow(title, view)
            key = cv2.waitKey(100)
            if key in (27, ord("q")) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                return False
            return "start" if key == 32 else True

        def pause(message, finished):
            hint = "SPACE to finish" if finished else "SPACE to continue"
            until = time.monotonic() + 90
            while time.monotonic() < until:
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Camera stopped during the demonstration.")
                key = display(frame, message, hint)
                if not key or key == "start":
                    return bool(key)
            return False

        def frames():
            started = False
            end = time.monotonic() + 450
            while time.monotonic() < end:
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("The camera opened but did not return a frame.")
                if not started:
                    choice = display(frame, "Only your face should be in view. No photos saved.",
                                     "SPACE to start the demonstration")
                    if not choice:
                        return
                    started = choice == "start"
                else:
                    yield frame

        with tempfile.TemporaryDirectory() as folder:
            return walkthrough(frames(), display, Path(folder), pause)
    finally:
        camera.release()
        cv2.destroyAllWindows()


def self_test():
    photos = ROOT / "data/public_samples/orl/s2"
    frames = [cv2.imread(str(photos / f"{i}.pgm")) for i in range(1, 11)]
    with tempfile.TemporaryDirectory() as folder:
        ok = walkthrough(frames[5:] + frames + frames[5:], lambda *_: True, Path(folder))
        if not ok or (Path(folder) / "temporary.json").exists():
            raise RuntimeError("Public image walkthrough failed.")
    print("Offline self-test passed. No camera opened.")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    elif camera_test():
        print("Camera test passed. Temporary log removed.")
    else:
        print("Stopped or timed out before all steps passed.")
        sys.exit(1)
