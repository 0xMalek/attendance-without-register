ATTENDANCE WITHOUT A REGISTER
Computer vision project by Yousuf Alqady, Areej Mohamed and Malek Osama Mohammed

This project uses a webcam, YuNet face detection, SFace face embeddings and
cosine similarity to identify an enrolled student and save attendance to CSV.
It supports one student at a time. Unknown faces are not marked present.
A student's ID is recorded only once for the same session, including after a
program restart. A different lecture should use a different session ID.

GET STARTED

Use Python 3.10, 3.11 or 3.12. Open a terminal in this project folder.

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python scripts/run_public_demo.py

On macOS or Linux, activate with: source .venv/bin/activate
On Windows, setup.bat creates the local environment and installs dependencies;
run_demo.bat uses that environment and will call setup if it is missing.

The delivered package includes model files, public sample data, copied upstream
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

    python -m attendance capture --id 241016809 --name "Malek Osama Mohammed" --count 15 --split enrollment

Press SPACE to save each image. Press q or Escape to quit. Only frames with one
usable face are saved. Change head angle and expression slightly between
captures, and keep the face well lit. Captured images remain under
data/private/<student ID>/<split> and are ignored by Git.

Capture validation and test images in separate sessions, rather than splitting
nearly identical consecutive webcam frames. Use --split validation or --split
test for those sessions. Add --camera 1 if the default camera is not correct.
Enrollment, validation and test images should remain separate.

BUILD OR UPDATE A PRIVATE GALLERY

    python -m attendance enroll --id 241016809 --name "Malek Osama Mohammed" --images data/private/241016809/enrollment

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
