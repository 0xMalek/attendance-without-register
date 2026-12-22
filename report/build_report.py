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
COLAB_URL = 'https://colab.research.google.com/drive/1xkvd_jYnZhg0HCoFt1dmtnMZSVOqxkaK'
DATA_URL = 'https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip'
LFW = json.loads((PROJECT/'output/lfw/metrics.json').read_text())
V, G = LFW['verification'], LFW['external_probes']
LFW_URL = LFW['sources']['lfw-funneled.tgz']['url']
PAIRS_URL = LFW['sources']['pairs.txt']['url']
assert LFW['threshold']==0.363 and LFW['images']==13233 and LFW['identities']==5749
assert V['scored']+V['unavailable']==V['total']==6000
assert G['accepted']+G['rejected']==G['scored'] and G['scored']+G['unavailable']==5749
COLLECTION_DATES = ['Unscheduled', 'Unscheduled', 'Unscheduled']
M = json.loads((PROJECT / 'output/demo/metrics.json').read_text())
EXPERIMENT = json.loads((PROJECT / 'output/comparison/metrics.json').read_text())
TRIALS = [r for r in EXPERIMENT['results'] if r['split']=='test']
assert [r['shots'] for r in TRIALS] == [1,3,5]
assert all(r['threshold']==M['selected_threshold']==0.363 for r in TRIALS)
assert [(r['known_correct'], r['unknown_rejected']) for r in TRIALS] == [(90,50),(90,49),(90,45)]
assert all(r['known_correct']==60 and r['unknown_rejected']==50 for r in EXPERIMENT['results'] if r['split']=='validation')
assert M['test']['unknown_false_accepts']==5 and round(M['processing']['mean_ms'],1)==15.4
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
    text(LEFT+12,y+8,'Code submission',9.3,'Bold',TEAL)
    text(RIGHT-12,y+8,'Open in Google Colab',9.3,'Bold',TEAL,right=True)
    c.linkURL(COLAB_URL,(RIGHT-121,H-y-21,RIGHT-9,H-y-5),relative=0)
    plain.append(COLAB_URL)
    text(LEFT+12,y+26,'Public GitHub repository  '+REPO_URL,8.5,'Mono',INK)
    para(LEFT+12,y+43,WIDTH-24,'The full project ZIP is prepared separately. GitHub provides the source and setup scripts.',9.0,12.0,INK)
    if REPO_URL.startswith(('https://','http://')):
        c.linkURL(REPO_URL,(LEFT+12,H-y-40,RIGHT-12,H-y-25),relative=0)

# ---------------------------------------------------------------------
# 01 - Cover. Source portraits and detection landmarks are genuine.
# ---------------------------------------------------------------------
page()
rect(0,0,W,544,NAVY)
small_label(LEFT,42,'Computer vision / Project 03',BRIGHT)
text(RIGHT,43,'FINAL MODEL REPORT',8.1,'Mono',HexColor('#a9c5cf'),right=True)
text(LEFT,112,'Attendance',44,'Light',white)
text(LEFT,165,'without a',44,'Light',white)
text(LEFT,218,'register',44,'Light',white)
para(LEFT,295,267,'Face recognition for classroom attendance.<br/>Testing YuNet and SFace on AT&amp;T/ORL<br/>and Labeled Faces in the Wild.',11.1,16.5,HexColor('#c2d7dc'))
image(ASSET/'cover_faces.png',326,151,226,252)
text(LEFT,382,'IMPLEMENTATION / DATASET / EVIDENCE',7.8,'Bold',BRIGHT,tracking=.8)
for x, value, label in [(LEFT,'400','AT&T/ORL images'),(LEFT+180,'13,233','LFW images'),(LEFT+360,'20','automated checks passed')]:
    text(x,438,value,32,'Light',white)
    text(x,482,label,9,'Body',HexColor('#c2d7dc'))

small_label(LEFT,574,'The project team')
for x,name,role in [(LEFT,'Yousuf Alqady','Face detection'),(LEFT+175,'Areej Mohamed','Data and evaluation'),(LEFT+350,'Malek Osama Mohammed','Recognition and logs')]:
    para(x,600,160,escape(name),12.3,16,'#142c3d')
    text(x,640,role,9,'Mono',TEAL)
code_submission(674)
line(LEFT,751,RIGHT,751)
text(LEFT,768,'INSIDE',7.7,'Bold',TEAL,tracking=1)
text(LEFT+52,768,'Concept 02    Data 03    Algorithms 04    Results 05-06',8.0,'Body',INK)
text(LEFT+52,785,'Code 07    LFW results, classroom plan and references 08',8.0,'Body',INK)

# ---------------------------------------------------------------------
# 02 - Idea, user journey, team and functional scope.
# ---------------------------------------------------------------------
page('01 + 02 / THE IDEA AND THE TEAM','A practical attendance workflow',
     'The camera checks one student at a time. A confirmed match creates one attendance record for the lecture.',
     problem='Paper registers are slow to complete and take time away from teaching. They also allow proxy attendance when one student signs for another.')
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
y=table(374,['Team member','Primary contribution','Review deliverable'],[
    ['Yousuf Alqady','Webcam input, YuNet detection and face alignment.','Detection interface and camera behavior.'],
    ['Areej Mohamed','Data collection, labeling, evaluation and report preparation.','Dataset manifest and measured results.'],
    ['Malek Osama Mohammed','SFace matching, enrollment storage, CSV logging and integration.','End-to-end pipeline and attendance export.'],
],[137,190,WIDTH-327],9.25,8)
para(LEFT,y+12,WIDTH,'All three members review the code, debug the prototype and contribute to the final demonstration.',9.1,12.8,SLATE)

section(641,'What the prototype does',size=12.8)
para(LEFT,668,245,'<b>Recognition and logging</b><br/>The prototype accepts webcam frames or still images. It labels low-scoring faces Unknown and prevents duplicate CSV entries for the same student and session.',9.6,13.5)
para(LEFT+269,668,WIDTH-269,'<b>Operating conditions</b><br/>A laptop and webcam handle one face at a time. One process writes the local log. Session IDs distinguish lectures, and student IDs retain leading zeros.',9.6,13.5)
para(LEFT,762,WIDTH,'<b>A photograph could fool the system.</b> The prototype has no liveness detection or anti-spoofing checks.',8.9,12.2,SLATE)

# ---------------------------------------------------------------------
# 03 - Full, original dataset and disjoint evaluation protocol.
# ---------------------------------------------------------------------
page('03 / THE DATASETS','Two datasets, two different roles',
     'We use the AT&T Database of Faces (ORL) for enrollment and attendance tests [1]. Labeled Faces in the Wild (LFW) supplies a separate set of faces for verification and gallery searches [5].')
for x,value,label in [(LEFT,'400','images'),(LEFT+169,'40','anonymous subjects'),(LEFT+338,'92 x 112','pixels per image')]:
    text(x,185,value,27,'Light',TEAL)
    text(x,221,label,8.7,'Body',SLATE)
text(RIGHT,222,'Download ORL ZIP',8.4,'Bold',TEAL,right=True)
c.linkURL(DATA_URL,(RIGHT-94,H-236,RIGHT,H-218),relative=0)
plain.append(DATA_URL)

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
para(LEFT,notes_y,WIDTH,f'<b>External evaluation.</b> LFW contains 13,233 photos of 5,749 people. No LFW image enters the ORL gallery. See page 8 for results. <link href="{LFW_URL}" color="#087f80">Download LFW images</link>   /   <link href="{PAIRS_URL}" color="#087f80">Download 6,000 pairs</link>',9.0,12.4)
plain.extend([LFW_URL, PAIRS_URL])
para(LEFT,notes_y+36,WIDTH,'<b>Our class.</b> With written consent, we will collect <b>330 images</b> in three sessions. Ten students will each provide 15 enrollment, 5 validation and 10 test photos. Three unenrolled volunteers will each provide 10 test photos. We will store photos locally in data/private/, never publish them and delete them on request.',8.8,12.0,SLATE)

# ---------------------------------------------------------------------
# 04 - Native vector system architecture and precise matching logic.
# ---------------------------------------------------------------------
page('04 / THE ALGORITHMS','From pixels to attendance',
     'YuNet locates a face and five landmarks. SFace converts the aligned face into a vector that the application compares with enrolled students’ face templates [2-4].')
para(LEFT,164,WIDTH,'We chose YuNet (MIT) and SFace (Apache 2.0) because both are lightweight, pretrained, openly licensed and run on a CPU. Enrollment adds a template to the gallery. We perform no model training.',9.1,12.8,SLATE)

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
para(LEFT,506,WIDTH,'The highest cosine score selects the identity. If it falls below the threshold, the result is Unknown. We used the OpenCV SFace example’s default threshold of <b>0.363</b> [2]. We will tune it on our own validation set before the final classroom test.',10.0,14.0)
para(LEFT,560,WIDTH,'Frames with no face or multiple faces reset live confirmation. A change of identity also restarts the five-frame count. The CSV is checked before writing, so restarting the program does not create another entry for the same student and session.',9.5,13.4)

table(620,['Setting','Value','Meaning'],[
    ['Detector confidence','0.8','Accept a face detection, before identity matching.'],
    ['Recognition threshold','0.363','Minimum cosine score for a match in the public test.'],
    ['Live confirmation','5 frames','Consecutive recognition of the same identity.'],
    ['Duplicate key','student_id + session_id','At most one saved record per student per lecture.'],
],[142,110,WIDTH-252],8.85,6.8)

# ---------------------------------------------------------------------
# 05 - Measured performance, denominators and test coverage.
# ---------------------------------------------------------------------
page('04 / TEST RESULTS','Final model performance on ORL',
     'With five enrollment photos per person and a fixed threshold of 0.363, the system made 135 correct decisions in 140 tests (96.43%). All five errors were false accepts.')

def result_bar(y,title,value,total,label,remainder=0):
    text(LEFT,y,title,11.5,'Bold',INK)
    text(RIGHT,y-4,f'{value}/{total}',27,'Light',TEAL,right=True)
    rect(LEFT,y+37,WIDTH,13,MINT)
    rect(LEFT,y+37,WIDTH*value/total,13,TEAL)
    if remainder:
        rect(LEFT+WIDTH*value/total,y+37,WIDTH*remainder/total,13,AMBER)
    text(LEFT,y+61,label,9.2,'Body',SLATE)
result_bar(197,'Enrolled faces identified correctly',90,90,'100% identification rate. No enrolled face was rejected or assigned to another student.')
result_bar(302,'Unknown faces correctly rejected',45,50,'90% rejection rate. The system accepted 5 of 50 unknown images, a 10% false acceptance rate.',5)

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

para(LEFT,727,WIDTH,'<b>Inference averaged 15.4 ms per still image</b> across 250 validation and test queries on the reference CPU. This covers detection, alignment, embedding and matching. The original measurements and test logs are in output/demo/.',8.8,12.1,SLATE)

# ---------------------------------------------------------------------
# 06 - Three real decisions and a distribution built from the CSV.
# ---------------------------------------------------------------------
page('04 / EXPERIMENTS AND ERRORS','How many photos per person?',
     'We compared templates built from the first one, three or five photos per person. The networks, 30 identities, query images and 0.363 threshold stayed fixed. All three identified 60/60 known and rejected 50/50 unknown validation images.')
table(174,['Photos per person','Known correct','Unknown rejected','False accepts','Overall correct'],[
    [str(r['shots'])+('   /   final' if r['shots']==5 else ''), f"{r['known_correct']}/90",
     f"{r['unknown_rejected']}/50",f"{r['unknown_false_accepts']}/50",f"{r['overall_accuracy']:.2%}"]
    for r in TRIALS
],[109,96,108,91,WIDTH-404],9.1,5.6)
para(LEFT,284,WIDTH,'<b>One photo performed best on this test.</b> We kept the original five-photo design because validation tied and changing it after seeing the test results would bias the evaluation. Only five unknown people were tested. Three of the five errors involved the same person.',9.2,12.6)
section(337,'Decisions with five enrollment photos',size=12.7)
image(ASSET/'test_examples.png',LEFT,362,WIDTH,146)
para(LEFT,518,WIDTH,'The system assigned public_s37 to public_s28 at 0.372814, just above 0.363. Requiring five matching frames can still admit a persistent error. Blocking duplicate entries cannot correct a wrong identity.',9.2,12.5)
section(561,'Final-test similarity scores',size=12.7)
image(ASSET/'test_score_distribution.png',LEFT,584,WIDTH,168)
para(LEFT,761,WIDTH,'Images courtesy of AT&T Laboratories Cambridge. Per-image comparison results are in output/comparison/predictions.csv.',8.0,10.7,SLATE)

# ---------------------------------------------------------------------
# 07 - Code ownership, pinned assets and reproducible run instructions.
# ---------------------------------------------------------------------
page('05 / CODE AND REPRODUCIBILITY','The Python attendance package',
     'Our team wrote vision.py, storage.py and __main__.py in the attendance package, along with the project scripts. We vendored the OpenCV Zoo YuNet and SFace demos with their original licenses.')
code_submission(181)

table(259,['File or folder','Role in the project'],[
    ['attendance/vision.py','YuNet detection, face alignment, SFace embeddings and cosine matching.'],
    ['attendance/storage.py','Validated JSON gallery and persistent, duplicate-safe CSV records.'],
    ['attendance/__main__.py','Capture, enroll, image-check and live attendance commands.'],
    ['scripts/run_public_demo.py','Rebuild the public gallery and reproduce metrics and the CSV replay.'],
    ['scripts/compare_templates.py','Compare one, three and five enrollment photos on the same queries.'],
    ['scripts/evaluate_lfw.py','Verify LFW pairs and search the ORL gallery with external photos.'],
    ['scripts/run_checks.py','Run the 20 checks without accessing a physical camera.'],
],[182,WIDTH-182],8.9,5.4)

section(466,'Repository structure',size=12.8)
folder_tree=[
    'attendance-without-register/',
    '|-- attendance/          Python package',
    '|-- scripts/             Setup and evaluation',
    '|-- tests/               Automated checks',
    '|-- data/public_samples/ Public manifest',
    '|-- models/              Model instructions',
    '|-- output/demo/         Evaluation results',
    '|-- vendor/opencv_zoo/   Licensed demos',
    '+-- report/              Report source',
]
for i,entry in enumerate(folder_tree):
    text(LEFT,493+i*12.8,entry,7.8,'Mono',INK)
right_x=LEFT+270
section(466,'Pretrained models',x=right_x,size=12.8)
text(right_x,493,'face_detection_yunet_2023mar.onnx',7.5,'Mono',TEAL)
text(right_x,511,'face_recognition_sface_2021dec.onnx',7.5,'Mono',TEAL)
text(right_x,539,'Pinned OpenCV Zoo revision',8.5,'Bold',INK)
text(right_x,557,A['opencv_zoo_commit'],7.0,'Mono',SLATE)
para(right_x,583,WIDTH-270,'YuNet: MIT. SFace: Apache 2.0. ASSET_SOURCES.json preserves source URLs, sizes and SHA-256 hashes for 13 upstream assets.',8.4,11.7,SLATE)

section(634,'Run the notebook or the desktop application',size=12.8)
para(LEFT,659,WIDTH,'<b>Google Colab.</b> Choose Runtime > Run all on a CPU. If unavailable, run each cell with Shift+Enter. Section 5 demonstrates check-in and duplicate blocking. Section 6 downloads LFW separately (243 MB).',9.0,12.2)
para(LEFT,691,WIDTH,f'<link href="{COLAB_URL}" color="#087f80"><font name="Mono">{COLAB_URL}</font></link>',8.2,11.0)
end=command(715,'OPEN_DEMO.bat',width=WIDTH*.45)
command(715,'run_demo.bat',width=WIDTH*.45,x=LEFT+WIDTH*.55)
para(LEFT,751,WIDTH,'<b>Live demo.</b> Malek Osama Mohammed will run OPEN_DEMO.bat on his laptop. The app passed an offline test there with both models and all 400 ORL photos available locally. The demo uses public images.',8.6,11.5,SLATE)

# ---------------------------------------------------------------------
# 08 - LFW verification, planned classroom data and sources.
# ---------------------------------------------------------------------
page('03 + 04 / EXTERNAL EVALUATION AND CLASSROOM PLAN','Testing faces outside the gallery',
     'At 0.363, we tested 6,000 LFW pairs and searched the 30-person AT&T/ORL gallery with the first photo of each LFW identity. Every unscored attempt involved multiple detected faces.')
table(173,['LFW experiment','Attempts','Scored','No score','Result among scored cases'],[
    ['Pair verification','6,000',f"{V['scored']:,}",f"{V['unavailable']:,}",f"{V['true_matches']+V['true_nonmatches']:,} correct ({V['accuracy_scored']:.2%})"],
    ['Gallery search','5,749',f"{G['scored']:,}",f"{G['unavailable']:,}",f"{G['accepted']:,} accepted ({G['acceptance_scored']:.2%})"],
],[110,65,65,66,WIDTH-306],9.1,6.2)
para(LEFT,263,WIDTH,f"<b>Pair verification.</b> The system matched {V['false_matches']:,} pairs of different people and missed {V['false_nonmatches']:,} pairs of the same person. It scored {V['coverage']:.2%} of all pairs. Counting unscored pairs as failures gives {V['correct_fraction_all']:.2%} correct overall. We used the threshold OpenCV reports for LFW [2] across all ten folds.",9.0,12.5)
para(LEFT,309,WIDTH,f"<b>Gallery search.</b> Assuming all LFW people are unenrolled, {G['accepted']:,} of 5,749 attempts ({G['acceptance_per_attempt']:.2%}) produced potential false check-ins. The system rejected {G['rejected']:,} photos. Unscored images do not count as rejections. The two experiments reuse photos and measure different tasks.",9.0,12.5)

section(365,'Student data collection plan')
para(LEFT,390,WIDTH,'We will collect student photos for our class in three sessions. No volunteer session or live webcam test has taken place.',9.0,12.2,SLATE)
table(417,['Session','Collection target','Images','Schedule','Responsible'],[
    ['1 Enrollment','10 enrolled students × 15','150',COLLECTION_DATES[0],'Areej Mohamed'],
    ['2 Validation','10 enrolled students × 5','50',COLLECTION_DATES[1],'Areej Mohamed'],
    ['3 Final test','10 enrolled students × 10\n3 unknown volunteers × 10','100\n30',COLLECTION_DATES[2],'Areej Mohamed'],
],[67,195,44,77,WIDTH-383],8.5,6.0)
para(LEFT,540,WIDTH,'<b>330 images planned.</b> We will obtain written consent before capture and store student photos locally in <font name="Mono">data/private/</font>. Photos will remain private, unpublished and deletable on request.',9.2,13.0)
refs_y=588
section(refs_y,'References and attribution',size=12.5)
refs=[
    ('[1] AT&T Laboratories Cambridge. The Database of Faces.',A['dataset_source']),
    ('[2] OpenCV. DNN-based Face Detection and Recognition.','https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html'),
    ('[3] OpenCV Zoo. YuNet source, model and license.','https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet'),
    ('[4] OpenCV Zoo. SFace source, model and license.','https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface'),
    ('[5] Huang et al. Labeled Faces in the Wild. UMass Amherst. Pair protocol and data access via scikit-learn.','https://scikit-learn.org/stable/modules/generated/sklearn.datasets.fetch_lfw_pairs.html'),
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
for token in ['90/90','45/50','5/50','330','0.363','20 automated checks']:
    assert token in full,token
assert len(reader.outline)==7
if OUT != (PROJECT/'report'/REPORT_NAME).resolve():
    shutil.copyfile(OUT,PROJECT/'report'/REPORT_NAME)
(PROJECT/'report/Report.txt').write_text('\n\n'.join(plain)+'\n',encoding='utf-8')
print(json.dumps({'report':str(OUT),'pages':len(reader.pages),'words':len(full.split()),
                  'links':sum(len(p.get('/Annots',[])) for p in reader.pages)},indent=2))
