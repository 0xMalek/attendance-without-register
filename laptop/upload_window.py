"""Enroll and check in from photos on this computer."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import cv2
import numpy as np

from dataset_window import StillPane


def read_photo(path):
    # OpenCV on Windows can miss non-ASCII filenames.
    try:
        frame = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    except (OSError, cv2.error) as exc:
        raise ValueError("Cannot open this photo. Choose a different file.") from exc
    if frame is None:
        raise ValueError("Cannot read this image. Try a JPEG or PNG.")
    return frame


class UploadPane(StillPane):
    def __init__(self, host, parent, threshold, label, button, colors, fields, details):
        self.host, self.engine = host, host.reg.engine
        self.threshold, self.details = threshold, details
        self.gallery = host.reg.gallery
        self.mode = self.pending = None
        self.paths, self.photos, self.samples = [], [], []
        self.index = 0

        navy, teal, pale, self.grey, self.amber, white, paper = colors
        self.panel = p = tk.Frame(parent, bg=white, padx=18, pady=12)
        tools = tk.Frame(p, bg=white)
        tools.pack(fill="x")
        self.choose = button(tools, "Choose photos", self.select, navy)
        self.choose.pack(side="left", fill="x", expand=True)
        self.back = button(tools, "<", lambda: self.preview(self.index-1), paper, navy)
        self.forward = button(tools, ">", lambda: self.preview(self.index+1), paper, navy)
        self.file = label(p, "", 9, self.grey, width=1)
        self.file.pack(fill="x", pady=(4,8))
        self.name, self.code = host.name, host.code
        self.fields = fields(p, label, self.name, self.code)
        self.enroll = button(p, "Enroll face", self.enroll_face, pale, teal)
        self.enroll.pack(fill="x", pady=(9,4))
        self.roster = label(p, "", 9, self.grey)
        self.roster.pack(fill="x")
        self.action = button(p, "Check in", self.check)
        self.action.pack(fill="x", pady=(9,6))
        label(p, "Photos stay on this device.\nFace templates clear on exit.", 9,
              self.grey, justify="left").pack(fill="x")

    def activate(self, mode):
        self.mode = mode
        self.panel.pack(side="right", before=self.host.screen, fill="y", padx=(12,0))
        self.clear()
        self.host.notice("Choose a photo", "Use one or more photos to enroll a person, or one photo to check in.")

    def deactivate(self):
        self.mode = None
        self.clear()
        self.panel.pack_forget()

    def clear(self):
        if self.pending is not None:
            self.host.root.after_cancel(self.pending)
            self.pending = None
        self.paths, self.photos, self.samples = [], [], []
        self.index = 0
        self.host.photo = None
        self.file.configure(text="No photo selected")
        self.controls()
        if self.mode:
            self.draw()

    def controls(self):
        busy = self.pending is not None
        self.choose.configure(state="disabled" if busy else "normal")
        for widget in self.fields:
            widget.configure(state="disabled" if busy else "normal")
        for arrow in (self.back, self.forward):
            if len(self.paths)>1:
                arrow.pack(side="left", padx=(5,0))
                arrow.configure(state="disabled" if busy else "normal")
            else:
                arrow.pack_forget()
        self.enroll.configure(text="Cancel enrollment" if busy else "Enroll face",
                              state="normal" if busy or self.photos else "disabled")
        self.action.configure(state="normal" if self.ready() else "disabled")
        self.roster.configure(text=f"{len(self.gallery.entries)} enrolled in class")

    def ready(self):
        return bool(self.photos and len(self.paths)==1 and self.gallery.entries and self.pending is None)

    def select(self):
        paths = filedialog.askopenfilenames(parent=self.host.root, title="Choose photos of one person",
            filetypes=[("Photos","*.jpg *.jpeg *.png *.webp *.bmp *.pgm *.tif *.tiff"),("All files","*.*")])
        if paths:
            self.paths = [Path(p) for p in paths]
            self.preview(0)

    def preview(self, index):
        self.index = index % len(self.paths)
        path = self.paths[self.index]
        count = len(self.paths)
        self.file.configure(text=f"{self.index+1} / {count}    {path.name}")
        self.photos = []
        self.host.photo = None
        try:
            self.photos = [read_photo(path)]
            if count>1:
                self.host.notice(f"{count} photos selected", "Use photos of the same person for enrollment. Choose one photo to check in.")
            elif self.gallery.entries:
                self.host.notice("Photo ready", "Select Check in to identify this person, or enter a new name and ID to enroll.")
            else:
                self.host.notice("Ready to enroll", "Enter a name and local ID, then select Enroll face.")
        except ValueError as exc:
            self.host.notice("Photo unavailable", str(exc), self.amber)
        self.draw()
        self.controls()

    def draw(self):
        super().draw()
        if self.photos:
            return
        screen = self.host.screen
        x, y = screen.winfo_width()//2, screen.winfo_height()//2
        screen.create_rectangle(x-35,y-55,x+35,y-4,outline="#65d7c3",width=2)
        screen.create_oval(x+11,y-46,x+21,y-36,fill="#65d7c3",outline="")
        screen.create_line(x-34,y-10,x-12,y-35,x+4,y-17,x+13,y-26,x+34,y-5,fill="#65d7c3",width=2)
        screen.create_text(x,y+28,text="Choose photos to preview",fill="white",font=("Segoe UI",12,"bold"))

    def enroll_face(self):
        if self.pending is not None:
            self.clear()
            self.host.notice("Enrollment cancelled", "No new template was added.")
            return
        if not self.photos:
            return
        try:
            self.person, self.sid = self.details(self.name, self.code, self.gallery)
        except ValueError as exc:
            self.host.notice("Check the details", str(exc), self.amber)
            return
        self.samples = []
        self.pending = self.host.root.after(1, self.add_sample)
        self.controls()

    def add_sample(self):
        self.pending = None
        i = len(self.samples)
        try:
            frame = self.photos[0] if self.index==i else read_photo(self.paths[i])
            vector = self.engine.embedding(frame)
            if self.samples and float(self.samples[0] @ vector) < self.threshold:
                raise ValueError("The face does not match the first photo. Select photos of one person.")
            self.samples.append(vector)
            if len(self.samples)<len(self.paths):
                self.host.notice(f"Enrolling {self.person}", f"{len(self.samples)} of {len(self.paths)} photos processed")
                self.pending = self.host.root.after(1, self.add_sample)
                return
            self.gallery.enroll(self.sid, self.person, self.samples)
        except (ValueError, cv2.error) as exc:
            self.samples = []
            self.preview(i)
            self.host.notice(f"Enrollment stopped at photo {i+1}", str(exc).splitlines()[0][:110], self.amber)
            return
        self.name.set("")
        self.code.set("")
        self.clear()
        self.host.notice(f"{self.person} enrolled", "Switch to Live camera for attendance, choose a check-in photo or enroll another person.")
