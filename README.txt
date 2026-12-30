ATTENDANCE WITHOUT A REGISTER
Computer vision project by Yousuf Alqady, Areej Mohamed and Malek Osama Mohammed

This project uses a webcam, YuNet face detection, SFace face embeddings and
cosine similarity to identify an enrolled student and save attendance to CSV.
It supports one student at a time. Faces labeled Unknown do not create a row. False matches can still occur.
A student ID can appear only once per lecture. Use New lecture for a fresh
register. The ORL demo has its own register.

WINDOWS SETUP

Extract the source ZIP and open START_ATTENDANCE.bat. First setup needs
Python 3.10 through 3.12 and internet access to install dependencies and
download the models and ORL dataset. TEST_DATASET.bat opens the ORL demo.

GOOGLE COLAB

The notebook retains the original ORL outputs from the Google Colab run.
All 20 checks passed. The matching results archive is
output/colab/Attendance_Class_Colab_Results.zip.
The original local CPU averaged 15.4 ms per image. Colab averaged 38.5 ms.

Open Attendance_Without_a_Register.ipynb in Colab and choose Runtime > Run all.
Section 5 demonstrates check-in and duplicate prevention with public photos.
The notebook loads the required source files and public assets.
If Run all is unavailable, save a copy in Drive or use Shift+Enter per cell.
https://colab.research.google.com/drive/1xkvd_jYnZhg0HCoFt1dmtnMZSVOqxkaK
Section 6 checks the predictions against the desktop application.

PYTHON VERSION OF THE NOTEBOOK

Use Python 3.12 in a virtual environment and run these commands in the project folder.

    python -m pip install -r requirements_class.txt
    python Attendance_Without_a_Register_Class.py

Close each plot to continue. The notebook and script both export
Attendance_Class_Results.zip.

LIVE DEMONSTRATION ON WINDOWS

Open START_ATTENDANCE.bat. Under Class attendance, select Upload photos.
Choose one or more photos of one person, enter a name and local ID, and
select Enroll face. Repeat for each person. Switch to Live camera, then
choose Start camera and Start attendance. Five consecutive matches record
a check-in. Switching away from the camera turns it off.

You can also enroll with five camera frames and check in from a single
photo. Both inputs share one class roster, lecture and CSV. An ID can only
check in once per lecture. Export CSV saves the current lecture.

New lecture keeps the enrolled faces. Closing the app clears face templates
and retains local CSV logs. The app saves no copies of selected photos.
TEST_DATASET.bat opens ORL photos with its own separate register.

WEBCAM_TEST.bat is a separate guided test. OPEN_DEMO.bat runs the
standalone public photo demonstration.

GET STARTED

Use Python 3.10, 3.11 or 3.12. Open a terminal in this project folder.

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python scripts/download_assets.py
    python scripts/run_public_demo.py

On macOS or Linux, activate with: source .venv/bin/activate
On Windows, setup.bat creates the local environment and installs dependencies;
run_demo.bat uses that environment and will call setup if it is missing.

The full university ZIP includes model files, public sample data, copied upstream
examples and source details. scripts/download_assets.py can restore the public
assets if needed; consult its --help and ASSET_SOURCES.json. Public data is used
for an educational demonstration, not as evidence of classroom performance.

PUBLIC DATA DEMONSTRATION

    python scripts/run_public_demo.py

This is an offline image evaluation and does not open your camera. The demo
uses the 400-image AT&T/ORL face dataset, with 40 anonymous subjects and 10
original grayscale images per subject. Thirty subjects are enrolled; ten are
kept out of the gallery to check unknown-face rejection. The manifest allocates
150 enrollment images, 60 known validation images, 90 known test images,
50 unknown validation images and 50 unknown test images.

The demo builds an enrollment gallery, evaluates the separate images and saves
results under output/demo. Read the generated metrics for measured recognition
and unknown-rejection performance. The public subjects have their own
demo labels; they are not Yousuf, Areej, Malek or enrolled university students.
The dataset does not represent the team's classroom or webcam conditions.

The supplied run at the fixed OpenCV example threshold of 0.363 identified
90/90 enrolled test images correctly. It rejected 45/50 unknown test images and
falsely accepted the other 5. These small public-image results do not establish
classroom attendance accuracy. The report gives the full scope and limitations.

To compare 1, 3 and 5 enrollment images at the same threshold, run:

    python scripts/compare_templates.py

See output/comparison for the summary and all 750 query decisions. Both
networks are pretrained. Enrollment changes the gallery without training.

AUTOMATED CHECKS

To rerun the 20 automated checks without opening a physical camera:

    python scripts/run_checks.py

Machine-readable metrics, per-image predictions, the sample CSV and test logs
are in output/demo. The report is in report/ as PDF and editable plain text.

The code in vendor is copied third-party reference code. The attendance package
and demo script are this project's integration code. THIRD_PARTY_NOTICES.txt
and ASSET_SOURCES.json record the relevant origins and notices.

EVALUATION SCOPE

We used only public AT&T/ORL photos. We did not collect student photos.
The live demo uses a temporary template. No classroom accuracy is claimed.
The threshold is 0.363 throughout. There is no liveness detection, so a
photo can fool the system.

CHECK A SINGLE IMAGE WITHOUT A CAMERA

    python -m attendance image --input path/to/photo.jpg --session image-check

This prints JSON and does not write attendance unless --csv is supplied:

    python -m attendance image --input path/to/photo.jpg --session CV-lecture-01 --csv output/attendance.csv

Add --gallery <file> to use another gallery or --models <folder> to use another
folder containing the two documented model files. Use --help after any command
for its options. The image command is a still-image check and does not perform
the live command's consecutive-frame confirmation.

PROJECT LAYOUT

attendance/                  Original application package and CLI
scripts/                     Public-asset downloader and reproducible demo
models/                      Pretrained YuNet and SFace ONNX model files
vendor/                      Copied official GitHub examples and licenses
data/public_samples/         Public face images and split manifest
data/private/                Your local enrollment images and gallery
output/                      Generated demo metrics and attendance CSV files
tests/                       Automated checks for storage and logging behavior
report/                      Final PDF report and editable report text
ASSET_SOURCES.json           Source URLs, revisions and asset checksums
THIRD_PARTY_NOTICES.txt       Third-party attribution and dataset notes

Keep private images, templates and real attendance logs out of a public
repository. Use the instructor's agreed retention period for project data.
