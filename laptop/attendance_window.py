"""Windows front end for the attendance package. Camera starts on demand."""
import os
import sys
import tempfile
import time
import tkinter as tk
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import cv2
from attendance.storage import AttendanceLog, Gallery, validate_identifier
from attendance.vision import FaceEngine
from dataset_window import PhotoPane
from upload_window import UploadPane

NAVY, TEAL, PALE = "#102838", "#007a73", "#d9f4eb"
PAPER, WHITE, INK, GREY = "#eef3f5", "#ffffff", "#173443", "#506b78"
AMBER, BG = "#9b5019", "#0b1c29"
THRESHOLD, FRAMES = 0.363, 5


def identity_fields(panel, label, name, code):
    row = tk.Frame(panel, bg=WHITE)
    row.pack(fill="x")
    fields = []
    for i, (title, var, width) in enumerate([("Name", name, 18), ("Local ID", code, 10)]):
        label(row, title, 9, GREY, True).grid(row=0, column=i, sticky="w")
        field = tk.Entry(row, textvariable=var, font=("Segoe UI", 11), width=width,
                         fg=INK, bg=PAPER, bd=0, relief="flat", highlightthickness=1,
                         highlightbackground="#d1e0e4", highlightcolor=TEAL)
        field.grid(row=1, column=i, sticky="ew", ipady=6, padx=(0 if not i else 8, 0))
        row.columnconfigure(i, weight=1)
        fields.append(field)
    return fields


def enrollment_details(name, code, gallery):
    person, sid = name.get().strip(), code.get().strip()
    validate_identifier(sid)
    if not person or len(person)>45 or person[0] in "=+-@" or any(ord(c)<32 for c in person):
        raise ValueError("Enter a name of 1 to 45 characters starting with a letter.")
    if gallery.get(sid):
        raise ValueError("That ID is already enrolled. Check in or enter another ID.")
    return person, sid


class Register:
    def __init__(self, log_path, scratch):
        self.engine = FaceEngine(PROJECT / "models")
        self.gallery = Gallery(scratch / "memory.json")  # Never call save for this gallery.
        self.log = AttendanceLog(log_path)
        self.day = date.today().strftime("%Y%m%d")
        self.number = 1
        self.reset()

    @property
    def lecture(self):
        return f"{self.day}_L{self.number:02d}"

    def reset(self):
        self.last_id = None
        self.count = 0
        self.added = None
        self.samples = []

    def check(self, frame):
        match = self.engine.recognize(frame, self.gallery, THRESHOLD)
        if match["status"] != "recognized":
            self.reset()
            return match, False
        if match["student_id"] != self.last_id:
            self.reset()
            self.last_id = match["student_id"]
        self.count += 1
        if self.count == FRAMES:
            self.added = self.log.record(self.last_id, match["name"], self.lecture, match["score"])
            return match, self.added
        return match, False


class Window:
    def __init__(self, root, register, initial="camera"):
        self.root, self.reg = root, register
        self.cam = self.task = self.photo = None
        self.mode = "off"
        self.source = "camera"
        root.title("Attendance without a register")
        root.configure(bg=PAPER)
        root.geometry("1020x732")
        root.minsize(895, 665)
        root.bind("<Escape>", lambda _: self.stop_camera() if self.source=="camera" else None)
        root.protocol("WM_DELETE_WINDOW", self.close)

        def label(parent, title, size=10, color=INK, bold=False, **kw):
            return tk.Label(parent, text=title, bg=parent["bg"], fg=color, anchor="w",
                            font=("Segoe UI", size, "bold" if bold else "normal"), **kw)

        def button(parent, title, action, bg=TEAL, fg=WHITE):
            return tk.Button(parent, text=title, command=action, bg=bg, fg=fg,
                             font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=15,
                             pady=7, cursor="hand2", activebackground="#145667",
                             activeforeground=WHITE, disabledforeground="#96aab1")

        header = tk.Frame(root, bg=NAVY, padx=22, pady=12)
        header.pack(fill="x")
        mark = tk.Canvas(header, width=36, height=36, bg=NAVY, highlightthickness=0)
        mark.pack(side="left", padx=(0, 12))
        mark.create_oval(2, 2, 34, 34, fill="#48d8ba", outline="")
        mark.create_line(10, 18, 16, 24, 27, 12, fill=NAVY, width=3)
        label(header, "Attendance without a register", 16, WHITE, True).pack(side="left")
        self.indicator = label(header, "CAMERA OFF", 9, "#b9ccd2", True)
        self.indicator.pack(side="right")

        nav = tk.Frame(root, bg=WHITE, padx=18, pady=7)
        nav.pack(fill="x")
        self.class_source = "camera"
        self.class_tab = button(nav, "Class attendance", lambda: self.switch(self.class_source))
        self.class_tab.pack(side="left")
        self.orl_tab = button(nav, "ORL photos", lambda: self.switch("orl"))
        self.orl_tab.pack(side="left", padx=4)
        self.inputs = tk.Frame(nav, bg=WHITE)
        label(self.inputs, "Input", 10, GREY, True).pack(side="left", padx=(0,10))
        self.sources = {}
        for key, title in (("camera","Live camera"), ("upload","Upload photos")):
            tab = button(self.inputs, title, lambda key=key: self.switch(key))
            tab.pack(side="left", padx=1)
            self.sources[key] = tab
        top = tk.Frame(root, bg=PAPER)
        top.pack(fill="x", padx=18, pady=(12, 10))
        self.panel = panel = tk.Frame(top, bg=WHITE, padx=18, pady=12)
        panel.pack(side="right", fill="y", padx=(12, 0))
        self.toggle = button(panel, "Start camera", self.toggle_camera, NAVY)
        self.toggle.pack(fill="x", pady=(0, 10))
        self.name, self.code = tk.StringVar(), tk.StringVar()
        self.fields = identity_fields(panel, label, self.name, self.code)
        self.enroll = button(panel, "Enroll face", self.start_enrollment, PALE, TEAL)
        self.enroll.pack(fill="x", pady=(9, 5))
        self.roster = label(panel, "No faces enrolled", 9, GREY)
        self.roster.pack(fill="x")
        self.start = button(panel, "Start attendance", self.toggle_attendance)
        self.start.pack(fill="x", pady=(10, 8))
        label(panel, "Face templates stay in memory until exit.\nNo photos or video are saved.", 9,
              GREY, justify="left").pack(fill="x")
        self.screen = tk.Canvas(top, height=314, width=450, bg=BG, highlightthickness=0)
        self.screen.pack(fill="both", expand=True)
        self.screen.bind("<Configure>", self.redraw)
        self.status = label(root, "", 13, TEAL, True)
        self.status.pack(fill="x", padx=20)
        self.detail = label(root, "", 10, GREY)
        self.detail.pack(fill="x", padx=20, pady=(0, 10))

        self.records = records = tk.Frame(root, bg=WHITE, padx=14, pady=9)
        records.pack(fill="both", expand=True, padx=18, pady=(0, 14))
        bar = tk.Frame(records, bg=WHITE)
        bar.pack(fill="x", pady=(0, 7))
        self.heading = label(bar, "", 11, INK, True)
        self.heading.pack(side="left")
        self.export = button(bar, "Export CSV", self.export_log, NAVY)
        self.export.pack(side="right")
        self.next = button(bar, "New lecture", self.next_lecture, PAPER, INK)
        self.next.pack(side="right", padx=8)
        grid = tk.Frame(records, bg=WHITE)
        grid.pack(expand=True, fill="both")
        columns = ["Time", "Local ID", "Name", "Lecture", "Similarity"]
        self.rows = ttk.Treeview(grid, show="headings", columns=columns, height=3, selectmode="browse")
        for title, width in zip(columns, (110, 115, 210, 140, 100)):
            self.rows.heading(title, text=title, anchor="w")
            self.rows.column(title, width=width, anchor="w")
        scroll = ttk.Scrollbar(grid, command=self.rows.yview)
        scroll.pack(side="right", fill="y")
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.pack(fill="both", expand=True)
        colors = (NAVY,TEAL,PALE,GREY,AMBER,WHITE,PAPER)
        self.dataset = PhotoPane(self,top,PROJECT,THRESHOLD,label,button,colors)
        self.upload = UploadPane(self,top,THRESHOLD,label,button,colors,identity_fields,enrollment_details)
        self.photo_panes = {"orl":self.dataset, "upload":self.upload}
        self.source = None
        self.switch(initial)

    @property
    def current(self):
        return self.dataset if self.source=="orl" else self.reg

    def switch(self, source):
        if source not in ("camera","upload","orl"):
            raise ValueError("Unknown attendance mode.")
        if self.source==source:
            return
        if self.source=="camera":
            self.stop_camera()
        elif self.source is not None:
            self.photo_panes[self.source].deactivate()
        self.panel.pack_forget()
        self.photo = None
        self.source = source
        public = source=="orl"
        for tab, active in ((self.class_tab, not public), (self.orl_tab, public)):
            tab.configure(bg=TEAL if active else WHITE, fg=WHITE if active else GREY)
        if public:
            self.inputs.pack_forget()
        else:
            self.class_source = source
            self.inputs.pack(side="right")
            for key, tab in self.sources.items():
                tab.configure(bg=NAVY if key==source else PAPER, fg=WHITE if key==source else INK)
        self.refresh()
        if source=="camera":
            self.panel.pack(side="right",before=self.screen,fill="y",padx=(12,0))
            self.idle_view()
            self.controls()
            if self.reg.gallery.entries:
                self.notice("Ready for attendance", "Select Start camera, then Start attendance. Enrolled faces are ready.")
            else:
                self.notice("Ready to enroll", "Start the camera or switch to Upload photos to enroll someone.")
        else:
            title = "ORL PHOTOS" if public else "LOCAL PHOTOS"
            self.indicator.configure(text=title,fg="#b9ccd2")
            self.photo_panes[source].activate(source)

    def redraw(self,event):
        if self.source in self.photo_panes:
            self.photo_panes[self.source].draw()
        elif self.cam is None:
            self.idle_view()

    def idle_view(self):
        c = self.screen
        c.delete("all")
        x, y = c.winfo_width() // 2, c.winfo_height() // 2
        for a in (-1, 1):
            for b in (-1, 1):
                c.create_line(x+a*90,y+b*44,x+a*90,y+b*64,x+a*70,y+b*64,
                              fill="#42737a", width=2)
        c.create_oval(x-19,y-46,x+19,y-8,outline="#59dabe",width=2)
        c.create_arc(x-34,y,x+34,y+38,start=0,extent=180,style="arc",outline="#59dabe",width=2)
        c.create_text(x,y+40,text="Camera off",font=("Segoe UI",11,"bold"),fill="white")

    def notice(self, title, hint, color=TEAL):
        self.status.configure(text=title, fg=color)
        self.detail.configure(text=hint)

    def controls(self):
        mode = self.mode
        self.toggle.configure(text="Start camera" if mode == "off" else "Stop camera")
        self.indicator.configure(text={"off":"CAMERA OFF","preview":"PREVIEW","enroll":"ENROLLING",
                                      "live":"LIVE ATTENDANCE"}[mode],
                                 fg="#b9ccd2" if mode == "off" else "#64e6c5")
        self.enroll.configure(state="normal" if mode in ("preview","enroll") else "disabled",
                              text="Cancel enrollment" if mode == "enroll" else "Enroll face")
        self.start.configure(text="Pause attendance" if mode == "live" else "Start attendance",
                             state="normal" if self.reg.gallery.entries and mode in ("preview","live") else "disabled")
        self.next.configure(state="disabled" if mode == "enroll" else "normal")
        for e in self.fields:
            e.configure(state="disabled" if mode in ("live","enroll") else "normal")
        people = len(self.reg.gallery.entries)
        self.roster.configure(text=f"{people} enrolled in class")

    def refresh(self):
        register=self.current
        self.rows.delete(*self.rows.get_children())
        rows = [r for r in register.log.rows() if r["session_id"] == register.lecture]
        label = "ORL register   /   Lecture" if self.source=="orl" else "Class register   /   Lecture"
        self.heading.configure(text=f"{label} {register.number:02d}     /     {len(rows)} present")
        self.export.configure(state="normal" if rows else "disabled")
        for row in reversed(rows):
            self.rows.insert("", "end", values=(row["check_in_time"][11:19],row["student_id"],
                row["name"],row["session_id"] if self.source!="orl" else f"Lecture {register.number:02d}",
                f"{float(row['score']):.3f}"))

    def toggle_camera(self):
        if self.cam is not None:
            self.stop_camera()
            return
        self.notice("Opening the camera", "Keep one person in view.")
        self.root.update_idletasks()
        try:
            self.cam = cv2.VideoCapture(0, cv2.CAP_DSHOW if sys.platform=="win32" else cv2.CAP_ANY)
            if not self.cam.isOpened():
                raise RuntimeError("Close other camera apps and check Windows camera permissions.")
            self.mode = "preview"
            self.controls()
            if self.reg.gallery.entries:
                self.notice("Camera ready", "Select Start attendance to recognize anyone in the class register.")
            else:
                self.notice("Camera ready", "Check the name and local ID, then select Enroll face.")
            self.tick()
        except (RuntimeError,cv2.error) as e:
            self.stop_camera()
            self.notice("Camera unavailable", str(e)[:105], AMBER)

    def stop_camera(self):
        if self.task is not None:
            self.root.after_cancel(self.task)
            self.task = None
        if self.cam is not None:
            self.cam.release()
        self.cam = self.photo = None
        self.mode = "off"
        self.reg.reset()
        self.idle_view()
        self.controls()
        self.notice("Camera off", "Face templates clear when you close the window. The attendance CSV stays on this laptop.")

    def start_enrollment(self):
        self.reg.reset()
        if self.mode == "enroll":
            self.mode = "preview"
            self.controls()
            self.notice("Enrollment cancelled", "No new template was added.")
            return
        try:
            self.person, self.sid = enrollment_details(self.name, self.code, self.reg.gallery)
        except ValueError as e:
            self.notice("Check the details",str(e),AMBER)
            return
        self.mode = "enroll"
        self.controls()
        self.sample_due = 0
        self.notice("Look at the camera", "Keep one face in view for five frames.")

    def toggle_attendance(self):
        self.reg.reset()
        self.mode = "preview" if self.mode=="live" else "live"
        self.controls()
        if self.mode=="preview":
            self.notice("Attendance paused", "The preview is still on. Press Esc to turn the camera off.")
        else:
            self.notice("Taking attendance", "Look at the camera for five consecutive matches.")

    def process(self, frame):
        if self.mode=="enroll" and time.monotonic()>=self.sample_due:
            self.sample_due = time.monotonic()+0.4
            try:
                vector = self.reg.engine.embedding(frame)
            except ValueError as e:
                self.reg.reset()
                self.notice("Waiting for a clear face", str(e),AMBER)
                return
            if self.reg.samples and float(self.reg.samples[0] @ vector) < THRESHOLD:
                self.reg.reset()
                self.notice("Face changed", "Keep the same face in view. Restarting enrollment.", AMBER)
                return
            self.reg.samples.append(vector)
            self.notice(f"Enrolling {self.person}    {len(self.reg.samples)} / {FRAMES}", "Keep looking at the camera.")
            if len(self.reg.samples)==FRAMES:
                self.reg.gallery.enroll(self.sid,self.person,self.reg.samples)
                self.name.set("")
                self.code.set("")
                self.reg.reset()
                self.mode = "preview"
                self.controls()
                self.notice(f"{self.person} enrolled", "Choose Start attendance. Only a confirmed match will add a row.")
        elif self.mode=="live":
            m, changed = self.reg.check(frame)
            if changed:
                self.refresh()
            if m["status"]=="recognized":
                state = (f"Confirming {self.reg.count}/5" if self.reg.added is None else
                         "Attendance recorded" if self.reg.added else "Already recorded")
                self.notice(f"{m['name']}   /   {state}",
                            f"Similarity {m['score']:.3f}     /     Threshold {THRESHOLD}     /     One record per person per lecture")
            else:
                message={"unknown":"Unknown face","no_face":"Waiting for a face",
                         "multiple_faces":"One person at a time"}[m["status"]]
                self.notice(message,"No new attendance record.",AMBER if m["status"]!="no_face" else GREY)

    @staticmethod
    def tk_photo(view):
        rgb = cv2.cvtColor(view,cv2.COLOR_BGR2RGB)
        data = f"P6\n{view.shape[1]} {view.shape[0]}\n255\n".encode()+rgb.tobytes()
        return tk.PhotoImage(data=data,format="PPM")

    def tick(self):
        self.task = None
        try:
            ok, frame = self.cam.read()
            if not ok:
                raise RuntimeError("No video frames received. Close other camera apps and restart the camera.")
            self.process(frame)
            h,w = frame.shape[:2]
            scale = min(max(1,self.screen.winfo_width())/w,max(1,self.screen.winfo_height())/h)
            view = cv2.resize(cv2.flip(frame,1),(max(1,int(w*scale)),max(1,int(h*scale))))
            self.photo = self.tk_photo(view)
            self.screen.delete("all")
            self.screen.create_image(self.screen.winfo_width()//2,self.screen.winfo_height()//2,image=self.photo)
            self.task = self.root.after(48,self.tick)
        except (ValueError,RuntimeError,OSError,cv2.error,tk.TclError) as e:
            self.stop_camera()
            self.notice("Session paused", str(e).splitlines()[0][:105], AMBER)

    def next_lecture(self):
        if self.mode=="live":
            self.toggle_attendance()
        self.current.number += 1
        self.refresh()
        self.notice(f"Lecture {self.current.number:02d}", "Earlier records are preserved.")

    def export_log(self):
        if self.mode=="live":
            self.toggle_attendance()
        register=self.current
        target = filedialog.asksaveasfilename(parent=self.root,title="Export this lecture",
            initialfile=f"Attendance_{register.lecture}.csv",defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if not target:
            return
        try:
            import csv
            path = Path(target)
            logs = (self.reg.log.path, self.dataset.log.path, self.reg.log.path.with_name("photo_check_ins.csv"))
            if path.resolve() in {log.resolve() for log in logs}:
                raise ValueError("Choose a different name from the main attendance log.")
            data = [r for r in register.log.rows() if r["session_id"]==register.lecture]
            with path.open("w",newline="",encoding="utf-8-sig") as f:
                writer=csv.DictWriter(f,fieldnames=AttendanceLog.FIELDS)
                writer.writeheader()
                writer.writerows(data)
            self.notice("Lecture exported",str(path)[-100:])
        except (ValueError,OSError) as e:
            self.notice("Export failed",str(e)[:105],AMBER)

    def close(self):
        self.dataset.close()
        self.upload.deactivate()
        self.stop_camera()
        self.reg.gallery.entries.clear()
        self.root.destroy()


def main(initial="camera"):
    window = tk.Tk()
    log_file = Path(os.environ.get("LOCALAPPDATA",Path.home())) / "Attendance Without a Register" / "attendance.csv"
    with tempfile.TemporaryDirectory() as temp:
        try:
            app = Window(window,Register(log_file,Path(temp)),initial)
            window.mainloop()
        except Exception as error:
            messagebox.showerror("Attendance could not start",str(error),parent=window)
            raise


if __name__ == "__main__":
    main("orl" if "--orl" in sys.argv else "camera")
