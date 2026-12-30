"""Public photo controls inside the attendance window."""
import random
import tkinter as tk
from datetime import datetime

import cv2

if __name__ == "__main__":
    from attendance_window import main
    main("orl")
    raise SystemExit

from attendance.storage import AttendanceLog
from photo_library import orl_photos, public_gallery


class StillPane:
    def draw(self):
        screen=self.host.screen
        w,h=screen.winfo_width(),screen.winfo_height()
        if w<8 or h<8:
            return
        screen.delete("all")
        if not self.photos:
            return
        frame=self.photos[0]
        height,width=frame.shape[:2]
        scale=min((w-18)/width,(h-20)/height)
        view=cv2.resize(frame,(max(1,int(width*scale)),max(1,int(height*scale))),
                        interpolation=cv2.INTER_CUBIC)
        self.host.photo=self.host.tk_photo(view)
        screen.create_image(w//2,h//2,image=self.host.photo)

    def check(self):
        if not self.photos or not self.mode:
            return
        try:
            if not self.ready():
                return
            result=self.engine.recognize(self.photos[0],self.gallery,self.threshold)
            status=result["status"]
            if status in ("no_face","multiple_faces"):
                self.host.notice("No face detected" if status=="no_face" else "Multiple faces detected",
                                 "Choose a photo with one clear face. No attendance recorded.",self.amber)
                return
            detail=f"Similarity {result['score']:.4f}     /     Threshold {self.threshold}"
            if status!="recognized":
                self.host.notice("Unknown face",detail+"     /     No check-in",self.grey)
                return
            register = self.host.current
            added = register.log.record(result["student_id"],result["name"],register.lecture,result["score"])
            self.host.refresh()
            message="Attendance recorded" if added else "Already recorded"
            identity = result["student_id"] if self.mode=="orl" else result["name"]
            self.host.notice(f"{identity}   /   {message}",detail)
        except ValueError as exc:
            self.host.notice("Unable to check in",
                             str(exc)[:115],self.amber)
        except (OSError,cv2.error) as exc:
            self.host.notice("Check unavailable",str(exc)[:115],self.amber)


class PhotoPane(StillPane):
    TOTAL = {"orl": 140}

    @property
    def lecture(self):
        return f"{self.run}_L{self.number:02d}"

    def __init__(self, host, parent, project, threshold, label, button, colors):
        self.host, self.project, self.threshold = host, project, threshold
        self.engine = host.reg.engine
        self.gallery = self.paths = self.pending = None
        self.index = {key: 1 for key in self.TOTAL}
        self.photos = []
        self.mode = None
        self.log = AttendanceLog(host.reg.log.path.with_name("public_check_ins.csv"))
        self.run = datetime.now().strftime("ORL_%Y%m%d_%H%M%S_%f")
        self.number = 1
        self.navy, self.teal, pale, self.grey, self.amber, white, paper = colors
        self.panel = p = tk.Frame(parent, bg=white, padx=18, pady=14, width=318, height=316)
        p.pack_propagate(False)
        self.title = label(p, "", 13, self.navy, True)
        self.title.pack(fill="x")
        self.caption = label(p, "", 9, self.grey)
        self.caption.pack(fill="x", pady=(1,12))
        line = tk.Frame(p, bg=white)
        line.pack(fill="x")
        self.back = button(line, "<", lambda: self.step(-1), paper, self.navy)
        self.back.pack(side="left")
        self.forward = button(line, ">", lambda: self.step(1), paper, self.navy)
        self.forward.pack(side="right")
        self.input = tk.StringVar()
        self.field = tk.Entry(line, textvariable=self.input, font=("Segoe UI",14,"bold"),
                              fg=self.navy, bg=white, relief="flat", bd=0, width=7, justify="center",
                              highlightthickness=1, highlightbackground="#bdced5",highlightcolor=self.teal)
        self.field.pack(side="left", fill="both", expand=True, padx=7)
        self.input.trace_add("write",self.edit)
        self.field.bind("<Return>",self.enter)
        self.field.bind("<FocusIn>",lambda _: self.field.after_idle(self.select_text))
        self.random = button(p, "Random photo", self.shuffle, pale, self.teal)
        self.random.pack(fill="x",pady=(10,7))
        self.action = button(p,"Check in",self.check)
        self.action.pack(fill="x")
        self.hint = label(p, "", 9, self.grey, wraplength=273, justify="left")
        self.hint.pack(fill="x",pady=(10,0))

    def select_text(self):
        if self.mode and self.field.focus_get()==self.field:
            self.field.selection_range(0,"end")

    def enter(self,event):
        self.preview()
        self.select_text()
        return "break"

    def activate(self,mode):
        self.mode = mode
        self.title.configure(text="AT&T / ORL")
        self.caption.configure(text=f"Photo number    /    1 to {self.TOTAL[mode]:,}")
        self.hint.configure(text="Enter a number or pick a random photo. Check in searches the 30-person register.")
        self.panel.pack(side="right",before=self.host.screen,fill="y",padx=(12,0))
        self.input.set(str(self.index[mode]))
        self.preview()

    def cancel(self):
        if self.pending is not None:
            self.host.root.after_cancel(self.pending)
            self.pending=None

    def deactivate(self):
        self.cancel()
        self.mode=None
        self.photos=[]
        self.panel.pack_forget()

    def close(self):
        self.deactivate()

    def step(self,amount):
        self.input.set(str((self.index[self.mode]-1+amount)%self.TOTAL[self.mode]+1))
        self.preview()

    def shuffle(self):
        self.step(random.randrange(1,self.TOTAL[self.mode]))

    def edit(self,*_):
        self.cancel()
        self.photos=[]
        self.action.configure(state="disabled")
        self.host.photo=None
        self.host.screen.delete("all")
        if self.mode:
            self.host.notice("Select a number", f"Choose from 1 to {self.TOTAL[self.mode]:,}.")
            self.pending=self.host.root.after(180,self.preview)

    def preview(self):
        self.cancel()
        if not self.mode:
            return
        value=self.input.get().strip()
        limit=self.TOTAL[self.mode]
        if not (value.isascii() and value.isdigit() and len(value)<=5 and 1<=int(value)<=limit):
            self.host.notice("Enter a valid number",f"Choose from 1 to {limit:,}.",self.amber)
            return
        n=int(value)
        self.index[self.mode]=n
        try:
            if self.paths is None:
                self.paths=orl_photos(self.project)
            im=cv2.imread(str(self.paths[n-1]))
            if im is None:
                raise ValueError("Restore the ORL photos from the full ZIP.")
            self.photos=[im]
            self.draw()
            self.action.configure(state="normal")
            self.host.notice(f"Photo {n:,} of {limit:,}", "Select Check in to recognize this face.")
        except (OSError,ValueError,cv2.error) as exc:
            self.photos=[]
            self.action.configure(state="disabled")
            self.host.notice("Photo unavailable",str(exc)[:115],self.amber)

    def ready(self):
        if self.gallery is None:
            self.gallery=public_gallery(self.project,self.engine)
        return True
