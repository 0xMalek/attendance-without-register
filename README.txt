ATTENDANCE WITHOUT A REGISTER
Computer vision project by Yousuf Alqady, Areej Mohamed and Malek Osama Mohammed

This project uses a webcam, YuNet face detection, SFace face embeddings and
cosine similarity to identify an enrolled student and save attendance to CSV.
It supports one student at a time. Faces labeled Unknown do not create a row. False matches can still occur.
A student's ID is recorded only once for the same session, including after a
program restart. A different lecture should use a different session ID.

GOOGLE COLAB

The notebook contains the outputs of all 30 code cells from Google Colab.
All 20 checks passed. The matching results archive is
output/colab/Attendance_Class_Colab_Results.zip.
The original local CPU averaged 15.4 ms per image. Colab averaged 38.5 ms.

Open Attendance_Without_a_Register.ipynb in Colab and choose Runtime > Run all.
Section 5 demonstrates check-in and duplicate prevention with public photos.
The notebook downloads a pinned copy of the project and the public assets.
If Run all is unavailable, save a copy in Drive or use Shift+Enter per cell.
https://colab.research.google.com/drive/1xkvd_jYnZhg0HCoFt1dmtnMZSVOqxkaK
Section 6 runs LFW separately. See the external evaluation instructions below.

PYTHON VERSION OF THE NOTEBOOK

Use Python 3.12 in a virtual environment and run these commands in the project folder.

    python -m pip install -r requirements_class.txt
    python Attendance_Without_a_Register_Class.py

Close each plot to continue. The notebook and script both export
Attendance_Class_Results.zip. LFW downloads about 243 MB if missing.

LIVE WALKTHROUGH ON WINDOWS

Malek Osama Mohammed will run the demo on his laptop. The offline test
passed on that laptop with both models and all 400 ORL photos in place.

Extract the entire ZIP and double-click OPEN_DEMO.bat. This demonstration
uses public still images and the actual recognition models. It requires
Python 3.10 to 3.12 with Tk support and internet for the first dependency
installation. The webcam stays off. The source ZIP downloads the ORL samples
and both models. The full university ZIP already includes them.

Check in twice. Try Unknown visitor, then False acceptance. Start a new
lecture, check in the first face again and export the CSV. Each run has
a separate log under output/walkthrough/.

OPTIONAL CAMERA TEST

WEBCAM_TEST.bat opens a local preview. Make sure only you are visible.
Press Space to start or Esc to stop. The application checks that you are
unknown against one public reference, creates a temporary enrollment from
five frames, then checks recognition and duplicate blocking. No photos or
templates are saved. The temporary CSV is removed when the test ends.
Close other camera apps if the preview does not open. For an offline test,
run python scripts/webcam_test.py --self-test using public samples.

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

EXTERNAL EVALUATION WITH LABELED FACES IN THE WILD

    python scripts/evaluate_lfw.py

Use the gallery in the full ZIP or run scripts/run_public_demo.py first.
This step processes 13,233 photos and downloads about 243 MB if needed.
It tests 6,000 face pairs and checks 5,749 external photos against the original
30 ORL identities. No LFW photos enter enrollment or the attendance log.
Results, coverage and per-attempt decisions are in output/lfw/.

If a download fails, put both original files in data/lfw_cache/ and rerun.
The filenames and links are

    lfw-funneled.tgz  https://ndownloader.figshare.com/files/5976015
    pairs.txt         https://ndownloader.figshare.com/files/5976006

The application checks both SHA-256 hashes before use. The archive is
read in memory. No LFW embeddings are saved.

AUTOMATED CHECKS

To rerun the 20 automated checks without opening a physical camera:

    python scripts/run_checks.py

Machine-readable metrics, per-image predictions, the sample CSV and test logs
are in output/demo. The report is in report/ as PDF and editable plain text.

The code in vendor is copied third-party reference code. The attendance package
and demo script are this project's integration code. THIRD_PARTY_NOTICES.txt
and ASSET_SOURCES.json record the relevant origins and notices.

COLLECT YOUR OWN ENROLLMENT IMAGES

Capture images only from participants who have agreed to this project. No
private student photos were supplied or collected while preparing the package.
The following command opens a camera only when you run it:

    python -m attendance capture --id demo01 --name "Demo Student" --count 15 --split enrollment

Press SPACE to save each image. Press q or Escape to quit. Only frames with one
usable face are saved. Change head angle and expression slightly between
captures, and keep the face well lit. Captured images remain under
data/private/<student ID>/<split> and are ignored by Git.

Capture validation and test images in separate sessions, rather than splitting
nearly identical consecutive webcam frames. Use --split validation or --split
test for those sessions. Add --camera 1 if the default camera is not correct.
Enrollment, validation and test images should remain separate.

BUILD OR UPDATE A PRIVATE GALLERY

    python -m attendance enroll --id demo01 --name "Demo Student" --images data/private/demo01/enrollment

Repeat capture and enroll with each student's own name and ID. Enrollment saves
a normalized mean feature vector in data/private/gallery.json. Enrolling an
existing ID replaces that student's template. It does not enroll other people
who happen to appear in a photo: images with multiple faces are rejected.

RUN LIVE ATTENDANCE

    python -m attendance run --session CV-lecture-01

The default gallery is data/private/gallery.json and the default log is
output/attendance.csv. Recognition must be consistent for five consecutive
frames before a record is saved. Unknown faces and frames with zero or more
than one face reset confirmation. Press q or Escape to close the camera.

    python -m attendance run --session CV-lecture-02 --threshold 0.363 --confirm-frames 5

0.363 is the OpenCV example's baseline cosine threshold, not a threshold proven
for your own classroom. Choose a suitable threshold using separate validation
images, including matching and nonmatching identities, before final testing.
Any public-demo calibration applies to that demo only. Lighting, pose and
camera quality can change results. The project does not implement liveness or
photo-spoof detection.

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
The accompanying report distinguishes completed offline testing from the
future collection and testing of consented student data.
