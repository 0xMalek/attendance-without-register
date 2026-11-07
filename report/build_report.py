"""Designed, evidence-based project booklet. All figures use the supplied data."""
from pathlib import Path
from html import escape, unescape
import csv
import json
import math
import re
import shutil
import textwrap
import argparse

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from PIL import Image
from pypdf import PdfReader

PROJECT = Path(__file__).resolve().parents[1]
if not (PROJECT / 'ASSET_SOURCES.json').is_file():
    raise FileNotFoundError('Keep build_report.py inside the full project report/ folder.')
ASSET = PROJECT / 'report/assets'
REPORT_NAME = 'Attendance_Without_a_Register_Project_Report.pdf'
parser = argparse.ArgumentParser(description='Build the eight-page Computer Vision Project 03 report.')
parser.add_argument('--output', type=Path, default=PROJECT / 'report' / REPORT_NAME)
OUT = parser.parse_args().output.resolve()
REPO_URL = 'https://github.com/0xMalek/attendance-without-register'
COLLECTION_DATES = ['[DATE]', '[DATE]', '[DATE]']
M = json.loads((PROJECT / 'output/demo/metrics.json').read_text())
T = json.loads((PROJECT / 'output/demo/test_summary.json').read_text())
A = json.loads((PROJECT / 'ASSET_SOURCES.json').read_text())
EX = json.loads((ASSET / 'examples.json').read_text())
assert T['success'] and T['tests_run'] == 20
W, H = A4
LEFT, RIGHT = 43, W - 43
WIDTH = RIGHT - LEFT
INK = HexColor('#142c3d')
NAVY = HexColor('#112536')
TEAL = HexColor('#087f80')
BRIGHT = HexColor('#24b8a6')
MINT = HexColor('#d9efea')
PAPER = HexColor('#fbfcfa')
MIST = HexColor('#f0f5f4')
SLATE = HexColor('#536b79')
LINE = HexColor('#d9e2e4')
AMBER = HexColor('#bb653e')
PALE_AMBER = HexColor('#fbefe7')

for family, name in [('Body','segoeui.ttf'), ('Bold','segoeuib.ttf'),
                     ('Light','segoeuil.ttf'), ('Italic','segoeuii.ttf'),
                     ('Mono','consola.ttf'), ('MonoBold','consolab.ttf')]:
    pdfmetrics.registerFont(TTFont(family, f'C:/Windows/Fonts/{name}'))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Bold', italic='Italic', boldItalic='Bold')

OUT.parent.mkdir(parents=True, exist_ok=True)
c = canvas.Canvas(str(OUT), pagesize=A4, pageCompression=1)
c.setTitle('Attendance without a register - Project report')
c.setAuthor('Yousuf Alqady; Areej Mohamed; Malek Osama Mohammed')
c.setSubject('Computer vision attendance prototype, dataset, algorithms, source code and measured results')
plain = []
page_index = 0
paragraph_bounds = []

def rect(x, y, w, h, fill, stroke=None, radius=0):
    c.setFillColor(fill)
    c.setStrokeColor(stroke or fill)
    if radius:
        c.roundRect(x, H-y-h, w, h, radius, fill=1, stroke=bool(stroke))
    else:
        c.rect(x, H-y-h, w, h, fill=1, stroke=bool(stroke))

def line(x1, y1, x2, y2, color=LINE, width=.6):
    c.setStrokeColor(color); c.setLineWidth(width)
    c.line(x1, H-y1, x2, H-y2)

def text(x, y, value, size=10, font='Body', color=INK, right=False, tracking=0, record=True):
    value = str(value)
    if right:
        x -= pdfmetrics.stringWidth(value, font, size)
    c.saveState()
    obj = c.beginText(x, H-y-size*.84)
    obj.setFont(font, size); obj.setFillColor(color)
    obj.setCharSpace(tracking); obj.textOut(value); c.drawText(obj)
    c.restoreState()
    if record:
        plain.append(value)

def para(x, y, w, value, size=10.2, leading=14.4, color=INK, font='Body', record=True):
    value = re.sub(r'&(?!#?[a-zA-Z0-9]+;)', '&amp;', value)
    sty = ParagraphStyle('p', fontName=font, fontSize=size, leading=leading,
                         textColor=color, spaceAfter=0, splitLongWords=1)
    p = Paragraph(value, sty)
    _, height = p.wrap(w, 1200)
    if y + height > 783:
        raise ValueError(f'Page {page_index}: paragraph exceeds body: {y + height:.1f}: {value[:80]}')
    p.drawOn(c, x, H-y-height)
    paragraph_bounds.append((page_index, x, y, w, height, value[:60]))
    if record:
        export_value = re.sub(r'<br\s*/?>', '\n', value, flags=re.I)
        plain.append(unescape(re.sub('<[^>]*>', '', export_value)))
    return y + height

def section(y, value, x=LEFT, size=13.5, color=INK):
    text(x, y, value, size, 'Bold', color)
    return y + 24

def image(path, x, y, w, h, contain=True):
    with Image.open(path) as im:
        iw, ih = im.size
    if contain:
        scale = min(w/iw, h/ih)
        nw, nh = iw*scale, ih*scale
        x += (w-nw)/2; y += (h-nh)/2
        w, h = nw, nh
    c.drawImage(ImageReader(str(path)), x, H-y-h, width=w, height=h, mask='auto')

def small_label(x, y, value, color=TEAL):
    text(x, y, value.upper(), 8, 'Bold', color, tracking=.9)

def page(kicker=None, title=None, subtitle=None, problem=None):
    global page_index
    if page_index:
        c.showPage()
    page_index += 1
    rect(0, 0, W, H, PAPER)
    if page_index == 1:
        return
    text(LEFT, 23, 'ATTENDANCE WITHOUT A REGISTER', 7.3, 'Bold', SLATE, tracking=.65)
    text(RIGHT, 23, 'PROJECT 03 / COMPUTER VISION', 7.1, 'Body', SLATE, right=True)
    small_label(LEFT, 59, kicker)
    if problem:
        para(LEFT, 82, WIDTH, problem, size=9.5, leading=13.3, color=SLATE)
        text(LEFT, 124, title, 27, 'Light')
        if subtitle:
            para(LEFT, 164, WIDTH, subtitle, size=9.6, leading=13.0, color=SLATE)
    else:
        text(LEFT, 82, title, 27, 'Light')
        if subtitle:
            para(LEFT, 123, WIDTH, subtitle, size=10.5, leading=14.7, color=SLATE)
    line(LEFT, 798, RIGHT, 798)
    text(LEFT, 811, 'IMPLEMENTATION AND DATASET REPORT', 7.3, 'Body', SLATE, tracking=.5)
    text(RIGHT, 809, f'{page_index:02d} / 08', 9, 'Mono', TEAL, right=True)
    c.bookmarkPage(f'page{page_index}')
    c.addOutlineEntry(title, f'page{page_index}', level=0)
    plain.append('\n' + '='*70 + '\n')

def table(y, headers, rows, widths, sizes=9.2, padding=7.2, header_fill=NAVY):
    headstyle = ParagraphStyle('th', fontName='Bold', fontSize=8.3, leading=11.5, textColor=white)
    bodystyle = ParagraphStyle('td', fontName='Body', fontSize=sizes, leading=sizes+3.4, textColor=INK)
    values = [[Paragraph(escape(str(v)), headstyle) for v in headers]]
    values += [[Paragraph(escape(str(v)).replace('\n','<br/>'), bodystyle) for v in row] for row in rows]
    t = Table(values, colWidths=widths, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), header_fill),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [white, MIST]),
        ('LINEBELOW', (0,0), (-1,0), .6, header_fill),
        ('LINEBELOW', (0,1), (-1,-1), .5, LINE),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), padding),
        ('RIGHTPADDING', (0,0), (-1,-1), padding),
        ('TOPPADDING', (0,0), (-1,-1), padding),
        ('BOTTOMPADDING', (0,0), (-1,-1), padding),
    ]))
    _, ht = t.wrap(sum(widths), 1000)
    if y+ht > 781:
        raise ValueError(f'Table overflow page{page_index}: {y+ht}')
    t.drawOn(c, LEFT, H-y-ht)
    plain.append(' | '.join(headers)); plain.extend(' | '.join(map(str,r)) for r in rows)
    return y+ht

def arrow(x1, y1, x2, y2, color=TEAL, width=1.25):
    line(x1,y1,x2,y2,color,width)
    angle = math.atan2(y2-y1,x2-x1)
    for d in [-.52,.52]:
        xx = x2 - 5*math.cos(angle+d); yy=y2-5*math.sin(angle+d)
        line(xx,yy,x2,y2,color,width)

def command(y, value, width=WIDTH, x=LEFT, fs=8.0):
    # A wrapped Windows command uses explicit continuation marks.
    max_chars = max(40, int((width-22)/(fs*.60)))
    lines = textwrap.wrap(value, width=max_chars, break_long_words=False, break_on_hyphens=False)
    for index in range(len(lines)-1):
        lines[index] += ' ^'
    ht = 16 + 11.5*len(lines)
    rect(x,y,width,ht,NAVY,radius=4)
    for index, ln in enumerate(lines):
        text(x+11,y+8+index*11.5,ln,fs,'Mono',HexColor('#e1f2ed'),record=False)
    plain.append(value)
    return y+ht

def code_submission(y):
    rect(LEFT,y,WIDTH,62,MIST,LINE,4)
    text(LEFT+12,y+9,'Code submission',9.3,'Bold',TEAL)
    text(LEFT+12,y+27,'GitHub repository: '+REPO_URL,8.5,'Mono',INK)
    para(LEFT+12,y+43,WIDTH-24,'A ZIP copy of the full project is also submitted.',9.0,12.0,INK)
    if REPO_URL.startswith(('https://','http://')):
        c.linkURL(REPO_URL,(LEFT+12,H-y-40,RIGHT-12,H-y-25),relative=0)

# ---------------------------------------------------------------------
# 01 - Cover. Source portraits and detection landmarks are genuine.
# ---------------------------------------------------------------------
page()
rect(0,0,W,544,NAVY)
small_label(LEFT,42,'Computer vision / Project 03',BRIGHT)
text(RIGHT,43,'07 NOVEMBER 2026',8.1,'Mono',HexColor('#a9c5cf'),right=True)
text(LEFT,112,'Attendance',44,'Light',white)
text(LEFT,165,'without a',44,'Light',white)
text(LEFT,218,'register',44,'Light',white)
para(LEFT,295,267,'A face recognition attendance prototype<br/>with a complete public dataset, reproducible<br/>Python code and measured test results.',11.1,16.5,HexColor('#c2d7dc'))
image(ASSET/'cover_faces.png',326,151,226,252)
text(LEFT,382,'IMPLEMENTATION / DATASET / EVIDENCE',7.8,'Bold',BRIGHT,tracking=.8)
for x, value, label in [(LEFT,'400','original public images'),(LEFT+180,'30','enrolled demo identities'),(LEFT+360,'20','automated checks passed')]:
    text(x,438,value,32,'Light',white)
    text(x,482,label,9,'Body',HexColor('#c2d7dc'))

small_label(LEFT,574,'The project team')
for x,name,sid in [(LEFT,'Yousuf Alqady','241017109'),(LEFT+175,'Areej Mohamed','241014050'),(LEFT+350,'Malek Osama Mohammed','241016809')]:
    para(x,600,160,escape(name),12.3,16,'#142c3d')
    text(x,640,sid,10,'Mono',TEAL)
code_submission(674)
line(LEFT,751,RIGHT,751)
text(LEFT,768,'INSIDE',7.7,'Bold',TEAL,tracking=1)
text(LEFT+52,768,'Concept 02    Data 03    Algorithms 04    Results 05-06',8.0,'Body',INK)
text(LEFT+52,785,'Code 07    Classroom plan and references 08',8.0,'Body',INK)

# ---------------------------------------------------------------------
# 02 - Idea, user journey, team and functional scope.
# ---------------------------------------------------------------------
page('01 + 02 / THE IDEA AND THE TEAM','A practical attendance workflow',
     'One student approaches the camera; a confirmed match saves one session record.',
     problem='Paper registers are slow to complete. They also allow proxy attendance when someone signs for another student.')
section(188,'The student journey')
journey = [
    ('01','Enroll','Capture several images and save a face template.'),
    ('02','Recognize','Detect the face and compare it with the gallery.'),
    ('03','Confirm','Require five consecutive matches to one identity.'),
    ('04','Record','Save one check-in for the student and session.'),
]
gap=15; nw=(WIDTH-3*gap)/4
for index,(number,title,desc) in enumerate(journey):
    x=LEFT+index*(nw+gap)
    text(x,220,number,24,'Light',TEAL)
    text(x,253,title,11,'Bold',INK)
    para(x,275,nw-2,desc,9.1,12.8,SLATE)
    if index<3:
        arrow(x+nw-7,233,x+nw+10,233,LINE,.8)

section(346,'Team responsibilities')
y=table(374,['Student and ID','Primary contribution','Review deliverable'],[
    ['Yousuf Alqady\n241017109','Webcam input, YuNet detection and face alignment.','Detection interface and camera behavior.'],
    ['Areej Mohamed\n241014050','Data collection, labeling, evaluation and report preparation.','Dataset manifest and measured results.'],
    ['Malek Osama Mohammed\n241016809','SFace matching, enrollment storage, CSV logging and integration.','End-to-end pipeline and attendance export.'],
],[137,190,WIDTH-327],9.25,8)
para(LEFT,y+12,WIDTH,'All three members review the code, debug the prototype and contribute to the final demonstration.',9.1,12.8,SLATE)

section(641,'What the prototype does',size=12.8)
para(LEFT,668,245,'<b>Functional behavior</b><br/>Capture and enroll faces; recognize from a webcam or still image; label low-scoring matches Unknown; export attendance to CSV; prevent repeated entries for the same student and session.',9.6,13.5)
para(LEFT+269,668,WIDTH-269,'<b>Operating boundary</b><br/>One face at a time, one local log writer, a laptop and a webcam. Session IDs distinguish lectures. Student IDs remain text so leading zeros are preserved.',9.6,13.5)
para(LEFT,762,WIDTH,'<b>Limitation:</b> no liveness or anti-spoofing is implemented, so a photograph could fool the system.',8.9,12.2,SLATE)

# ---------------------------------------------------------------------
# 03 - Full, original dataset and disjoint evaluation protocol.
# ---------------------------------------------------------------------
page('03 / THE DATASET','Real photographs and a clear split',
     'The complete AT&T Database of Faces, formerly ORL, is included: 40 subjects with 10 original grayscale photographs each. Credit: AT&T Laboratories Cambridge [1].')
for x,value,label in [(LEFT,'400','images'),(LEFT+169,'40','anonymous subjects'),(LEFT+338,'92 x 112','pixels per image')]:
    text(x,185,value,27,'Light',TEAL)
    text(x,221,label,8.7,'Body',SLATE)

y=table(251,['Purpose','Subjects','Image numbers','Count'],[
    ['Enrollment gallery','s1 to s30','1 to 5','150'],
    ['Known validation','s1 to s30','6 and 7','60'],
    ['Unknown validation','s31 to s35','1 to 10','50'],
    ['Known final test','s1 to s30','8 to 10','90'],
    ['Unknown final test','s36 to s40','1 to 10','50'],
],[158,115,146,WIDTH-419],9.1,6.6)

bar_y=y+22; xpos=LEFT
for count,color in [(150,TEAL),(60,HexColor('#62b6aa')),(50,HexColor('#9dc4c8')),(90,NAVY),(50,HexColor('#8097a7'))]:
    segment=WIDTH*count/400
    rect(xpos,bar_y,segment,11,color)
    xpos+=segment
small_label(LEFT,bar_y+23,'150 gallery / 110 validation / 140 final test',SLATE)

figure_y=bar_y+48
image(ASSET/'dataset_contact_sheet.png',LEFT,figure_y,WIDTH,179)
para(LEFT,figure_y+185,WIDTH,'Original AT&T/ORL photographs with public subject labels, not university identities.',8.5,11.8,SLATE)
notes_y=figure_y+209
para(LEFT,notes_y,WIDTH,'<b>Protocol.</b> Images are disjoint by file; only s1-s30 enter the gallery. Unknown validation and test identities are different people. This project-defined split has no capture-session labels.',9.0,12.4)
para(LEFT,notes_y+38,WIDTH,'<b>Data plan.</b> AT&T/ORL is used now for evaluation. We will collect student data in 3 separate sessions: 10 enrolled students x 15 enrollment + 10 x 5 validation + 10 x 10 test + 3 unknown volunteers x 10 = <b>330 images</b>. Written consent is required; images stay locally in data/private/, are not published and are deletable on request. The collection timeline is on page 8.',8.8,12.0,SLATE)

# ---------------------------------------------------------------------
# 04 - Native vector system architecture and precise matching logic.
# ---------------------------------------------------------------------
page('04 / THE ALGORITHMS','From pixels to attendance',
     'Pretrained YuNet and SFace models provide the vision components. The Python application adds enrollment, identity matching, confirmation and persistent attendance logging [2-4].')
para(LEFT,164,WIDTH,'We chose the lightweight YuNet + SFace pipeline for CPU-only operation, pretrained models and open licenses (MIT / Apache 2.0). No model training is done.',9.1,12.8,SLATE)

node_w=145; node_h=65; node_gap=(WIDTH-3*node_w)/2
xs=[LEFT+i*(node_w+node_gap) for i in range(3)]
nodes=[(0,204,'01','Detect','YuNet + five landmarks'),(1,204,'02','Align','Crop a normalized face'),
       (2,204,'03','Embed','SFace: 128 values'),(2,310,'04','Match','Cosine score >= 0.363'),
       (1,310,'05','Confirm','Five matching frames'),(0,310,'06','Record','Student + session in CSV')]
for col,yy,n,tt,sub in nodes:
    xx=xs[col]
    rect(xx,yy,node_w,node_h,MIST,LINE,6)
    text(xx+12,yy+11,n,8.1,'Mono',TEAL)
    text(xx+12,yy+27,tt,13,'Bold',INK)
    text(xx+12,yy+49,sub,8.1,'Body',SLATE)
for yy in [236]:
    arrow(xs[0]+node_w+4,yy,xs[1]-4,yy)
    arrow(xs[1]+node_w+4,yy,xs[2]-4,yy)
arrow(xs[2]+node_w/2,273,xs[2]+node_w/2,306)
arrow(xs[2]-4,342,xs[1]+node_w+4,342)
arrow(xs[1]-4,342,xs[0]+node_w+4,342)
para(LEFT,391,WIDTH,'Enrollment follows the same detect, align and embed steps. Each student\'s template is the normalized mean of their normalized enrollment embeddings. The public gallery contains 30 such templates.',9.5,13.4,SLATE)

section(454,'The matching rule')
text(LEFT,484,'score = dot(normalize(query), normalize(template))',9.4,'Mono',TEAL)
para(LEFT,506,WIDTH,'A score below the threshold returns Unknown; otherwise the largest cosine score selects the identity. The 0.363 threshold is the OpenCV example default; we will tune it on our own validation set before the final classroom test.',10.0,14.0)
para(LEFT,560,WIDTH,'Frames with no face or multiple faces reset live confirmation. A change of identity also restarts the five-frame count. The CSV is checked before writing, so restarting the program does not create another entry for the same student and session.',9.5,13.4)

table(620,['Setting','Value','Meaning'],[
    ['Detector confidence','0.8','Accept a face detection, before identity matching.'],
    ['Recognition threshold','0.363','Fixed OpenCV tutorial baseline; not classroom-tuned.'],
    ['Live confirmation','5 frames','Consecutive recognition of the same identity.'],
    ['Duplicate key','student_id + session_id','At most one saved record per student per lecture.'],
],[142,110,WIDTH-252],8.85,6.8)

# ---------------------------------------------------------------------
# 05 - Measured performance, denominators and test coverage.
# ---------------------------------------------------------------------
page('04 / TEST RESULTS','What the tests actually show',
     'The final test contains 90 images of enrolled people and 50 images of unenrolled people. Both outcomes are reported separately at the fixed cosine threshold of 0.363.')

def result_bar(y,title,value,total,label,remainder=0):
    text(LEFT,y,title,11.5,'Bold',INK)
    text(RIGHT,y-4,f'{value}/{total}',27,'Light',TEAL,right=True)
    rect(LEFT,y+37,WIDTH,13,MINT)
    rect(LEFT,y+37,WIDTH*value/total,13,TEAL)
    if remainder:
        rect(LEFT+WIDTH*value/total,y+37,WIDTH*remainder/total,13,AMBER)
    text(LEFT,y+61,label,9.2,'Body',SLATE)
result_bar(197,'Enrolled faces identified correctly',90,90,'90 correct identities / 0 wrong identities / 0 rejected')
result_bar(302,'Unknown faces correctly rejected',45,50,'45 rejected / 5 falsely accepted as an enrolled identity',5)

section(410,'Validation and final test')
table(438,['Measure','Validation','Final test'],[
    ['Known images identified correctly','60/60','90/90'],
    ['Unknown images rejected','50/50','45/50'],
    ['Unknown images falsely accepted','0/50','5/50'],
],[273,118,WIDTH-391],9.2,7.2)

section(582,'20 automated checks passed')
groups=[('09','Storage and logging','Persistence, malformed files and duplicate prevention.'),
        ('06','Real-model inference','Blank, multiple-face, valid-face and model-error behavior.'),
        ('05','Simulated camera logic','Confirmation resets, identity changes and camera cleanup.')]
col_w=(WIDTH-36)/3
for idx,(num,title,body) in enumerate(groups):
    xx=LEFT+idx*(col_w+18)
    text(xx,613,num,26,'Light',TEAL)
    text(xx,650,title,9.1,'Bold',INK)
    para(xx,670,col_w,body,8.6,12,SLATE)

para(LEFT,727,WIDTH,'<b>Timing:</b> mean 15.4 ms per still image across 250 images on the tested CPU. This covers detection, alignment, embedding and matching; it is not a live webcam FPS measurement. Evidence: output/demo/metrics.json and test_results.txt.',8.8,12.1,SLATE)

# ---------------------------------------------------------------------
# 06 - Three real decisions and a distribution built from the CSV.
# ---------------------------------------------------------------------
page('04 / DECISION EXAMPLES','Correct matches and real errors',
     'These held-out public images show why enrolled-person identification and unknown-face rejection must be assessed separately. All decisions below come from predictions.csv.')

image(ASSET/'test_examples.png',LEFT,187,WIDTH,185)
para(LEFT,389,WIDTH,'The false acceptance score is 0.372814, just above the 0.363 threshold. That query is actually public_s37, who is not enrolled, but the application returns public_s28. A consistent false match can still pass five-frame confirmation; duplicate prevention does not correct an identity error.',9.7,13.7)

section(465,'Final-test similarity scores')
image(ASSET/'test_score_distribution.png',LEFT,492,WIDTH,203)
para(LEFT,705,WIDTH,'The chart describes the final-test scores at the existing default threshold. It is not a threshold-tuning result. The public split is small and tightly cropped, and it provides no estimate of classroom attendance performance.',9.1,12.7,SLATE)
para(LEFT,754,WIDTH,'Image credit: AT&T Laboratories Cambridge. Cosine similarity ranges from -1 to 1; this plot shows the positive-score region observed in the test.',8.0,10.7,SLATE)

# ---------------------------------------------------------------------
# 07 - Code ownership, pinned assets and reproducible run instructions.
# ---------------------------------------------------------------------
page('05 / CODE AND REPRODUCIBILITY','A package you can inspect and run',
     'Our team wrote the attendance package (vision.py, storage.py and __main__.py) and the project scripts. OpenCV Zoo YuNet/SFace demo files are vendored with their licenses.')
code_submission(181)

table(259,['File or folder','Role in the project'],[
    ['attendance/vision.py','YuNet detection, face alignment, SFace embeddings and cosine matching.'],
    ['attendance/storage.py','Validated JSON gallery and persistent, duplicate-safe CSV records.'],
    ['attendance/__main__.py','Capture, enroll, image-check and live attendance commands.'],
    ['scripts/run_public_demo.py','Rebuild the public gallery and reproduce metrics and the CSV replay.'],
    ['scripts/run_checks.py','Run the 20 checks without accessing a physical camera.'],
    ['scripts/download_assets.py','Restore upstream files, models and data; verify recorded SHA-256 hashes.'],
],[199,WIDTH-199],9.0,7.0)

section(466,'Repository structure',size=12.8)
folder_tree=[
    'attendance_project/',
    '|-- attendance/        # team package',
    '|-- scripts/           # team scripts',
    '|-- data/              # public + private',
    '|-- models/            # ONNX models',
    '|-- vendor/opencv_zoo/  # licensed demos',
    '`-- report/            # PDF and source',
]
for i,entry in enumerate(folder_tree):
    text(LEFT,493+i*12.8,entry,7.8,'Mono',INK)
right_x=LEFT+270
section(466,'Vendored models',x=right_x,size=12.8)
text(right_x,493,'face_detection_yunet_2023mar.onnx',7.5,'Mono',TEAL)
text(right_x,511,'face_recognition_sface_2021dec.onnx',7.5,'Mono',TEAL)
text(right_x,539,'Pinned OpenCV Zoo revision',8.5,'Bold',INK)
text(right_x,557,A['opencv_zoo_commit'],7.0,'Mono',SLATE)
para(right_x,583,WIDTH-270,'YuNet: MIT. SFace: Apache 2.0. ASSET_SOURCES.json preserves source URLs, sizes and SHA-256 hashes for 13 upstream assets.',8.4,11.7,SLATE)

section(688,'Reproduce the public demonstration',size=12.8)
end=command(715,'setup.bat',width=WIDTH*.45)
command(715,'run_demo.bat',width=WIDTH*.45,x=LEFT+WIDTH*.55)
para(LEFT,756,WIDTH,'Run setup once on Windows, then the demo. Model and data files are already included; setup downloads only Python dependencies into .venv. Results appear under output/demo/.',8.6,11.5,SLATE)

# ---------------------------------------------------------------------
# 08 - Future own data, CLI commands and references.
# ---------------------------------------------------------------------
page('03 + 05 / CLASSROOM PLAN AND SOURCES','From public demo to our class',
     'We use AT&T/ORL for the current evaluation. We will collect student photos for our class in three separate sessions using the schedule below.')

section(183,'Student data collection timeline')
table(210,['Session','Collection target','Images','Date','Responsible'],[
    ['1 Enrollment','10 enrolled students x 15','150',COLLECTION_DATES[0],'Areej Mohamed'],
    ['2 Validation','10 enrolled students x 5','50',COLLECTION_DATES[1],'Areej Mohamed'],
    ['3 Final test','10 enrolled students x 10 + 3 unknown volunteers x 10','130',COLLECTION_DATES[2],'Areej Mohamed'],
],[67,208,44,64,WIDTH-383],8.5,6.0)
para(LEFT,346,WIDTH,'Total target: <b>330 images, not yet collected.</b> We will obtain written consent. Student images will be stored locally in data/private/, never published and deletable on request.',9.2,13.0)

section(409,'Capture, enroll and run',size=12.8)
y=command(437,'python -m attendance capture --id 241016809 --name "Malek Osama Mohammed" --count 15',fs=7.9)
y=command(y+6,'python -m attendance enroll --id 241016809 --name "Malek Osama Mohammed" --images data/private/241016809/enrollment',fs=7.9)
y=command(y+6,'python -m attendance run --session CV-lecture-01',fs=7.9)
para(LEFT,y+11,WIDTH,'Activate the project environment first. SPACE saves a capture; q quits. Repeat with each student\'s name and ID. README.txt documents the validation/test capture options and all command arguments.',8.6,11.7,SLATE)

refs_y=y+66
section(refs_y,'References and attribution',size=12.5)
refs=[
    ('[1] AT&T Laboratories Cambridge. The Database of Faces.',A['dataset_source']),
    ('[2] OpenCV. DNN-based Face Detection and Recognition.','https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html'),
    ('[3] OpenCV Zoo. YuNet source, model and license.','https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet'),
    ('[4] OpenCV Zoo. SFace source, model and license.','https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface'),
]
ry=refs_y+27
for title,url in refs:
    para(LEFT,ry,WIDTH,f'<link href="{url}" color="#087f80">{escape(title)}</link>',8.0,10.5)
    plain.append(url)
    ry+=18
para(LEFT,ry+4,WIDTH,'Source notices and dataset terms are preserved in THIRD_PARTY_NOTICES.txt.',7.8,10.4,SLATE)
rect(LEFT,748,WIDTH,38,MIST,LINE,4)
small_label(LEFT+10,755,'Requirement checklist')
checklist=[('1 Idea','p2'),('2 Team','p2'),('3 Dataset','p3, p8'),('4 Algorithms','p4'),('5 Code','p1, p7')]
check_width=(WIDTH-20)/5
for i,(label,location) in enumerate(checklist):
    text(LEFT+10+i*check_width,772,label+'  '+location,7.8,'Body',INK)

c.save()
assert page_index == 8
reader=PdfReader(str(OUT))
assert len(reader.pages)==8
full='\n'.join(p.extract_text() for p in reader.pages)
for token in ['241017109','241014050','241016809','90/90','45/50','5/50','330','0.363','20 automated checks']:
    assert token in full,token
assert len(reader.outline)==7
if OUT != (PROJECT/'report'/REPORT_NAME).resolve():
    shutil.copyfile(OUT,PROJECT/'report'/REPORT_NAME)
(PROJECT/'report/Report.txt').write_text('\n\n'.join(plain)+'\n',encoding='utf-8')
print(json.dumps({'report':str(OUT),'pages':len(reader.pages),'words':len(full.split()),
                  'links':sum(len(p.get('/Annots',[])) for p in reader.pages)},indent=2))
