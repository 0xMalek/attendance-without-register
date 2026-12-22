"""Interactive public-photo demonstration. No webcam or private data is used."""
from pathlib import Path
import sys
from datetime import datetime
import base64
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attendance.vision import FaceEngine
from attendance.storage import Gallery, AttendanceLog
from scripts.run_public_demo import read_manifest

CASES = [
    ("Enrolled face", "s1/8.pgm", "public_s01"),
    ("Another student", "s2/9.pgm", "public_s02"),
    ("Unknown visitor", "s39/7.pgm", None),
    ("False acceptance", "s37/5.pgm", None),
]
BG, NAVY, TEAL, MUTED, WHITE, RUST = "#eef4f3", "#112536", "#087f80", "#526b79", "#ffffff", "#ac4527"
THRESHOLD = 0.363


class Session:
    def __init__(self, folder):
        self.engine = FaceEngine(ROOT / "models")
        self.gallery = Gallery(ROOT / "output/demo/gallery.json")
        if not self.gallery.entries:
            dataset = ROOT / "data/public_samples"
            samples = {}
            for row in read_manifest(dataset):
                if row["split"] == "enrollment":
                    photo = cv2.imread(str(dataset / row["path"]))
                    key = row["student_id"], row["name"]
                    samples.setdefault(key, []).append(self.engine.embedding(photo))
            for (student, name), vectors in samples.items():
                self.gallery.enroll(student, name, vectors)
        if len(self.gallery.entries) != 30:
            raise RuntimeError("Rebuild the public gallery with run_demo.bat first.")
        self.path = folder / "check_ins.csv"
        self.number = 1

    @property
    def lecture(self):
        return f"Lecture_{self.number:02d}"

    def read(self, index):
        image = cv2.imread(str(ROOT / "data/public_samples/orl" / CASES[index][1]))
        if image is None:
            raise RuntimeError("Missing public image. Extract the complete project ZIP first.")
        return image

    def check(self, index):
        result = self.engine.recognize(self.read(index), self.gallery, THRESHOLD)
        if result["student_id"]:
            added = AttendanceLog(self.path).record(result["student_id"], result["name"],
                                                     self.lecture, result["score"])
            status = "Check-in saved" if added else "Duplicate blocked"
        else:
            status = "No check-in"
        return result, status


class App:
    def __init__(self, root, folder):
        self.root, self.session = root, Session(folder)
        root.title("Attendance without a register   /   Public demonstration")
        root.configure(bg=BG)
        root.minsize(825, 560)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        def label(parent, text, size=10, color=NAVY, bold=False, bg=WHITE, **kwargs):
            return tk.Label(parent, text=text, font=("Segoe UI", size, "bold" if bold else "normal"),
                            fg=color, bg=bg, anchor="w", **kwargs)

        def button(parent, title, command, dark=False):
            return tk.Button(parent, text=title, command=command, bg=TEAL if dark else BG,
                             fg=WHITE if dark else NAVY, activebackground=NAVY, activeforeground=WHITE,
                             cursor="hand2", relief="flat", bd=0, padx=15, pady=8, font=("Segoe UI", 10, "bold"))

        header = tk.Frame(root, bg=NAVY, padx=25, pady=16)
        header.grid(row=0, column=0, sticky="ew")
        label(header, "Attendance without a register", 19, WHITE, True, NAVY).pack(side="left")
        label(header, "AT&T / ORL     •     PUBLIC PHOTOS", 9, "#77deca", True, NAVY).pack(side="right")
        top = tk.Frame(root, bg=WHITE, padx=20, pady=18)
        top.grid(row=1, column=0, sticky="nsew", padx=22, pady=(17, 0))
        top.columnconfigure(1, weight=1)
        self.picture = tk.Label(top, bg=NAVY, bd=0)
        self.picture.grid(row=0, column=0, rowspan=6, padx=(0, 24))
        label(top, "TEST IMAGE", 9, TEAL, True).grid(row=0, column=1, sticky="w")
        self.choice = ttk.Combobox(top, state="readonly", font=("Segoe UI", 11),
                                   values=[f"{i+1}   /   {c[0]}" for i,c in enumerate(CASES)])
        self.choice.grid(row=1, column=1, sticky="ew", padx=(0, 14))
        self.choice.current(0)
        self.choice.bind("<<ComboboxSelected>>", self.preview)
        button(top, "Check in", self.check, True).grid(row=1, column=2, sticky="ew")
        self.truth = label(top, "", 10, MUTED)
        self.truth.grid(row=2, column=1, columnspan=2, sticky="w", pady=(5, 9))
        self.status = label(top, "", 16, TEAL, True)
        self.status.grid(row=3, column=1, columnspan=2, sticky="w")
        self.detail = label(top, "", 10, NAVY)
        self.detail.grid(row=4, column=1, columnspan=2, sticky="w")
        self.note = label(top, "", 10, MUTED, wraplength=510, justify="left")
        self.note.grid(row=5, column=1, columnspan=2, sticky="w", pady=(5, 0))
        lower = tk.Frame(root, bg=WHITE, padx=20, pady=14)
        lower.grid(row=2, column=0, sticky="nsew", padx=22, pady=(14, 0))
        lower.rowconfigure(1, weight=1)
        lower.columnconfigure(0, weight=1)
        self.heading = label(lower, "", 13, NAVY, True)
        self.heading.grid(row=0, column=0, sticky="w")
        button(lower, "New lecture", self.next_lecture).grid(row=0, column=1, padx=(6, 0))
        button(lower, "Export CSV", self.export).grid(row=0, column=2, padx=(6, 0))
        style = ttk.Style(root)
        style.configure("Log.Treeview", rowheight=26, font=("Segoe UI", 10), foreground=NAVY)
        self.grid = ttk.Treeview(lower, columns=("time", "id", "session", "score"), show="headings",
                                 height=4, style="Log.Treeview")
        for col, title, w in zip(self.grid["columns"], ["Check-in time", "Public ID", "Lecture", "Cosine score"],
                                 [130, 170, 155, 118]):
            self.grid.heading(col, text=title, anchor="w")
            self.grid.column(col, width=w, anchor="w")
        self.grid.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(10, 0))
        scroll = ttk.Scrollbar(lower, orient="vertical", command=self.grid.yview)
        scroll.grid(row=1, column=3, sticky="ns", pady=(10,0))
        self.grid.configure(yscrollcommand=scroll.set)
        label(root, "YuNet + SFace    /    30 enrolled identities    /    Single-image mode    /    No webcam or liveness check",
              9, MUTED, False, BG).grid(row=3, column=0, sticky="w", padx=22, pady=10)
        self.preview()
        self.refresh()

    def preview(self, event=None):
        i = self.choice.current()
        im = self.session.read(i)
        faces = self.session.engine.detect(im)
        enlarged = cv2.resize(im, (184, 224), interpolation=cv2.INTER_CUBIC)
        if len(faces) == 1:
            for x, y in faces[0, 4:14].reshape(5, 2):
                cv2.circle(enlarged, (round(2*x), round(2*y)), 3, (166, 221, 49), -1, cv2.LINE_AA)
        self.photo = tk.PhotoImage(data=base64.b64encode(cv2.imencode(".png", enlarged)[1]).decode())
        self.picture.configure(image=self.photo)
        self.truth.configure(text=f"Public image   {CASES[i][1]}      /      Expected   {CASES[i][2] or 'Unknown'}")
        self.status.configure(text="Ready to check", fg=NAVY)
        self.detail.configure(text="Match threshold    0.363")
        self.note.configure(text="Check the same face twice to demonstrate duplicate prevention.", fg=MUTED)

    def refresh(self):
        rows = AttendanceLog(self.session.path).rows()
        self.heading.configure(text=f"Lecture {self.session.number:02d}    /    {len(rows)} records in this demo")
        for item in self.grid.get_children():
            self.grid.delete(item)
        for row in reversed(rows):
            self.grid.insert("", "end", values=(row["check_in_time"][11:19], row["student_id"],
                                                 row["session_id"], row["score"]))

    def check(self):
        i = self.choice.current()
        result, message = self.session.check(i)
        wrong = result["student_id"] != CASES[i][2]
        score = result["score"]
        score_text = f"{score:.4f}" if score is not None else "unavailable"
        self.status.configure(text=f"{result['student_id'] or 'Unknown'}   /   {message}", fg=RUST if wrong else TEAL)
        self.detail.configure(text=f"Cosine score    {score_text}       /       Threshold    {THRESHOLD}")
        note = "A repeated ID is allowed in a new lecture."
        if result["student_id"] is None:
            note = "No enrolled template reached the threshold. The CSV stays unchanged."
        if wrong:
            note = "False acceptance. An unenrolled face matched an enrolled ID. This record needs review."
        self.note.configure(text=note, fg=RUST if wrong else MUTED)
        self.refresh()

    def next_lecture(self):
        self.session.number += 1
        self.preview()
        self.refresh()

    def export(self):
        if not self.session.path.exists():
            messagebox.showinfo("Export CSV", "Save a check-in first.")
            return
        target = filedialog.asksaveasfilename(title="Export public sample log", defaultextension=".csv",
                                              initialfile="Public_check_ins.csv", filetypes=[("CSV", "*.csv")])
        if target:
            Path(target).write_bytes(self.session.path.read_bytes())


def test():
    with tempfile.TemporaryDirectory() as d:
        root = tk.Tk()
        root.withdraw()
        app = App(root, Path(d))
        for index, expected, count in [(0, "Check-in saved", 1), (0, "Duplicate blocked", 1),
                                       (2, "No check-in", 1), (3, "public_s28", 2), (1, "public_s02", 3)]:
            app.choice.current(index)
            app.preview()
            app.check()
            assert expected in app.status.cget("text")
            assert len(app.grid.get_children()) == count
        app.next_lecture()
        app.check()
        assert len(app.grid.get_children()) == 4
        assert len(AttendanceLog(app.session.path).rows()) == 4
        root.update_idletasks()
        print("Interactive demo passed. Requested size", root.winfo_reqwidth(), root.winfo_reqheight())
        root.destroy()


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        test()
    else:
        window = tk.Tk()
        folder = ROOT / "output/walkthrough" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        try:
            App(window, folder)
            window.mainloop()
        except Exception as error:
            messagebox.showerror("Attendance demo", str(error))
            raise
