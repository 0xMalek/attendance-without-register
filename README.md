# Attendance without a register

A classroom attendance prototype built for Computer Vision Project 03. YuNet detects a face, SFace matches it against enrolled templates, and the application writes one CSV row per student and lecture.

[Open in Colab](https://colab.research.google.com/drive/1xkvd_jYnZhg0HCoFt1dmtnMZSVOqxkaK) · [Notebook](Attendance_Without_a_Register.ipynb) · [Python version](Attendance_Without_a_Register_Class.py) · [Eight-page report](report/Attendance_Without_a_Register_Project_Report.pdf) · [Download source ZIP](https://github.com/0xMalek/attendance-without-register/archive/refs/heads/main.zip) · [Command reference](README.txt)

## Windows application

Extract the source ZIP, then open **START_ATTENDANCE.bat**. First setup needs Python 3.10–3.12 and an internet connection to install dependencies and download both models and all 400 AT&T/ORL photos.

**Class attendance** shares one register between the live camera and uploaded photos. **TEST_DATASET.bat** opens the separate ORL demo. [Project mind map](report/Project%20Mind%20Map.pdf)

## Executed notebook

The notebook retains the original ORL results from Colab. We ran all 27 code cells of the revised notebook locally. All 20 checks passed, and the notebook and desktop application agreed on all 140 ORL test images. [Download the Colab results](output/colab/Attendance_Class_Colab_Results.zip) for the predictions, attendance log, comparison table and test output.

The report records 15.4 ms per image on the original local CPU. The Colab run averaged 38.5 ms over the same 250 validation and test images.

## Run in Colab

Choose **Runtime → Run all** on a CPU. If Colab disables batch execution in the shared view, use **File → Save a copy in Drive** and run the copy, or step through each cell with **Shift+Enter**. The notebook shows the detection and matching steps directly. It verifies the source files for the data split, CSV log and tests before use. Section 5 demonstrates check-in, duplicate prevention and mistakes. Section 6 compares all 140 test predictions with the application. Section 7 runs the 20 checks and exports `Attendance_Class_Results.zip`.

## Run the same steps in Python

Use Python 3.12 in a virtual environment. From the project folder, run

```console
python -m pip install -r requirements_class.txt
python Attendance_Without_a_Register_Class.py
```

Close each plot to continue. The script reuses any bundled assets and downloads missing files.

## Public dataset

- **AT&T/ORL** · [Dataset description](https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html) · [400 images](https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip) · [Evaluation split](data/public_samples/manifest.csv)

## Team

| Member | Responsibility |
| --- | --- |
| Malek Osama Mohammed | Recognition, enrollment storage, CSV logging and integration |
| Yousuf Alqady | Webcam input, detection and face alignment |
| Areej Mohamed | Public dataset preparation and labeling, evaluation and documentation |

The team wrote the attendance package (`vision.py`, `storage.py` and `__main__.py`) and the project scripts. The OpenCV Zoo demo files under `vendor/` retain their original licenses.

## Live demonstration on Windows

Open **START_ATTENDANCE.bat** and select **Class attendance**. Both inputs use the same enrolled faces, lecture and CSV. Choose **New lecture** to start a fresh register with the same people.

1. Select **Upload photos** and click **Choose photos**. Use one or more pictures of one person. Enter their name and local ID, then click **Enroll face**. Repeat for each person.
2. Switch to **Live camera**. Click **Start camera**, then **Start attendance**. Five consecutive matches record one check-in. Switching away turns the camera off.
3. To check in from a file, choose a single new photo under **Upload photos** and click **Check in**. You can also enroll from five live frames and check in by photo. Each ID can appear only once per lecture across both inputs.
4. **Export CSV** saves the combined class register for this lecture.

**TEST_DATASET.bat** opens **ORL photos**, which has a separate roster and register. Photos 1 through 90 show enrolled people. Photos 91 through 140 show visitors.

The app reads selected files locally. It saves no photo copies and clears camera and upload templates on exit. The logs stay on the laptop. The separate WEBCAM_TEST.bat and OPEN_DEMO.bat launchers run the guided webcam test and standalone photo demo.

## Reproduce the experiments

Use Python **3.10, 3.11 or 3.12**. From the project folder on Windows:

```console
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/download_assets.py
python scripts/run_public_demo.py
python scripts/compare_templates.py
python scripts/run_checks.py
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`.

The GitHub checkout needs `download_assets.py` to retrieve both pretrained ONNX models and the 400 AT&T/ORL images. The full project ZIP already includes those files, so that step is optional for the ZIP. [ASSET_SOURCES.json](ASSET_SOURCES.json) records the source URLs, pinned OpenCV Zoo revision and SHA-256 hashes.

The public demonstration runs offline after setup and **does not open a camera**. It builds a gallery for 30 enrolled public subjects, evaluates separate images and writes results to `output/demo/`. Public subjects have anonymous demonstration IDs; they are not the project team or university students.

## Measured results

The five-photo configuration handled **135 of 140** held-out ORL images correctly (96.43%). Classroom performance remains untested.

| Measure | Result |
| --- | --- |
| Enrolled test images identified correctly | **90/90** |
| Unknown test images correctly rejected | **45/50** |
| Unknown test images falsely accepted | **5/50** |
| Fixed cosine-similarity threshold | **0.363** |
| Mean CPU processing time per still image | **15.4 ms**, across 250 images |
| Automated checks | **20 passed** |

Evidence: [metrics](output/demo/metrics.json), [per-image predictions](output/demo/predictions.csv), and [test log](output/demo/test_results.txt). Processing time is not live webcam FPS. The automated camera checks use simulated frames.

## Enrollment experiment

Both networks are pretrained. We varied only the number of enrollment photos per identity. All three configurations identified 60/60 and rejected 50/50 on validation.

| Photos per person | Known correct | Unknown rejected | False accepts | Test accuracy |
|---:|---:|---:|---:|---:|
| 1 | 90/90 | 50/50 | 0/50 | 100.00% |
| 3 | 90/90 | 49/50 | 1/50 | 99.29% |
| 5 (original final setting) | 90/90 | 45/50 | 5/50 | 96.43% |

One photo performed best on these five unknown test people. We kept the original five-photo configuration to avoid selecting a model on the test set. See the [comparison table](output/comparison/metrics.csv) and [per-image decisions](output/comparison/predictions.csv).

## Evaluation scope

All experiments use the public AT&T/ORL dataset. We collected no student photos. The application uses the OpenCV example threshold of 0.363. The camera demo is separate from the measured results. There is no liveness detection, so a photograph could fool the system.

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

See the [report editing instructions](report/EDITING.txt) to rebuild the PDF from the [editable source](report/build_report.py).

## Attribution

The AT&T Database of Faces, formerly ORL, is credited to **AT&T Laboratories Cambridge** and **Olivetti Research Laboratory**. Its photographs are not licensed under the OpenCV software licenses. YuNet files retain their **MIT** license; SFace files retain their **Apache 2.0** license. Original notices are retained in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) and the vendored directories.
