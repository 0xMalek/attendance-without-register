# Attendance without a register

University Computer Vision Project 03: a local face-recognition attendance prototype using **YuNet**, **SFace**, and Python. The team developed the attendance package and project scripts. Official OpenCV Zoo demo files are vendored with their licenses.

[Read the eight-page project report](report/Attendance_Without_a_Register_Project_Report.pdf) · [Detailed commands](README.txt) · [Editable report source](report/build_report.py)

## Team

| Member | Student ID | Role |
| --- | --- | --- |
| Malek Osama Mohammed | 241016809 | Face recognition, enrollment storage, CSV logging and integration |
| Yousuf Alqady | 241017109 | Webcam input, face detection and alignment |
| Areej Mohamed | 241014050 | Dataset collection and labeling, evaluation and documentation |


## Run the public demonstration

Use Python **3.10, 3.11 or 3.12**. From the project folder on Windows:

```console
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/download_assets.py
python scripts/run_public_demo.py
python scripts/run_checks.py
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`.

The GitHub source checkout uses `download_assets.py` to obtain the two pretrained ONNX models and the complete 400-image AT&T/ORL dataset. Their original source URLs, pinned OpenCV Zoo revision and SHA-256 hashes are recorded in [ASSET_SOURCES.json](ASSET_SOURCES.json). Large model files and individual photographs are not required in Git history. The [full project ZIP on the releases page](https://github.com/0xMalek/attendance-without-register/releases) also contains these downloaded assets.

The public demonstration runs offline after setup and **does not open a camera**. It builds a gallery for 30 enrolled public subjects, evaluates separate images and writes results to `output/demo/`. Public subjects have anonymous demonstration IDs; they are not the project team or university students.

## Measured results

These are the existing results from the supplied small public-image evaluation, not a classroom validation.

| Measure | Result |
| --- | --- |
| Enrolled test images identified correctly | **90/90** |
| Unknown test images correctly rejected | **45/50** |
| Unknown test images falsely accepted | **5/50** |
| Fixed cosine-similarity threshold | **0.363** |
| Mean CPU processing time per still image | **15.4 ms**, across 250 images |
| Automated checks | **20 passed** |

Evidence: [metrics](output/demo/metrics.json), [per-image predictions](output/demo/predictions.csv), and [test log](output/demo/test_results.txt). Processing time is not live webcam FPS. Simulated camera behavior was checked; a physical camera trial has not been conducted.

## Collect student images and run attendance

```console
python -m attendance capture --id 241016809 --name "Malek Osama Mohammed" --count 15
python -m attendance enroll --id 241016809 --name "Malek Osama Mohammed" --images data/private/241016809/enrollment
python -m attendance run --session CV-lecture-01
```

Capture opens the camera only when explicitly run. Press **SPACE** to save an image and **q** to quit. Use each participant's own name and ID. Live mode requires five consecutive recognized frames and saves one record per student and session, including after restart.

The team will collect **330 consented student images in three separate sessions**. That dataset has not yet been collected. Images and enrollment templates remain under `data/private/`, are excluded by Git, are not published, and can be deleted on request. The OpenCV example threshold will be assessed on the team's validation set before the final classroom test. No liveness or anti-spoofing component is implemented, so a photograph could fool the prototype.

## Project structure

```text
attendance/             Team application package and command-line interface
scripts/                Asset download, public evaluation and checks
tests/                  Storage, real-model and simulated-camera checks
data/public_samples/    Public-data description and evaluation manifest
models/                 Downloaded pretrained ONNX models
vendor/opencv_zoo/      Licensed official demo files and helper modules
report/                 PDF, editable text, layout source and figures
```

See [report editing instructions](report/EDITING.txt) to update the report's repository URL or collection dates and rebuild its PDF.

## Attribution

The AT&T Database of Faces, formerly ORL, is credited to **AT&T Laboratories Cambridge** and **Olivetti Research Laboratory**. Its photographs are not licensed under the OpenCV software licenses. YuNet files retain their **MIT** license; SFace files retain their **Apache 2.0** license. Original notices are retained in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) and the vendored directories.
