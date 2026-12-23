# Attendance without a register

A classroom attendance prototype built for Computer Vision Project 03. YuNet detects a face, SFace matches it against enrolled templates, and the application writes one CSV row per student and lecture.

[Open in Colab](https://colab.research.google.com/drive/1xkvd_jYnZhg0HCoFt1dmtnMZSVOqxkaK) · [Notebook](Attendance_Without_a_Register.ipynb) · [Python version](Attendance_Without_a_Register_Class.py) · [Eight-page report](report/Attendance_Without_a_Register_Project_Report.pdf) · [Download source ZIP](https://github.com/0xMalek/attendance-without-register/archive/refs/heads/main.zip) · [Command reference](README.txt)

## Executed notebook

All 30 code cells ran on a Google Colab CPU. All 20 checks passed, and the notebook and desktop application agreed on all 140 ORL test images. [Download the Colab results](output/colab/Attendance_Class_Colab_Results.zip) for the predictions, attendance log, comparison table, LFW decisions and test output.

The report records 15.4 ms per image on the original local CPU. The Colab run averaged 38.5 ms over the same 250 validation and test images.

## Run in Colab

Choose **Runtime → Run all** on a CPU. If Colab disables batch execution in the shared view, use **File → Save a copy in Drive** and run the copy, or step through each cell with **Shift+Enter**. The notebook shows the detection and matching steps directly. It downloads a [fixed version of the project](https://github.com/0xMalek/attendance-without-register/tree/073822baa3b8e3de2f8427d9d711e2a8651cb6eb) for the data split, CSV log and tests. Section 5 demonstrates check-in, duplicate prevention and mistakes. Section 6 runs the larger LFW evaluation. Section 7 runs the 20 checks and exports `Attendance_Class_Results.zip`.

## Run the same steps in Python

Use Python 3.12 in a virtual environment. From the project folder, run

```console
python -m pip install -r requirements_class.txt
python Attendance_Without_a_Register_Class.py
```

Close each plot to continue. The script reuses any bundled assets and downloads missing files. LFW adds about 243 MB when uncached. The interactive desktop demo below runs without LFW.

## Public datasets

- **AT&T/ORL** · [Dataset description](https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html) · [400 images](https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip) · [Evaluation split](data/public_samples/manifest.csv)
- **Labeled Faces in the Wild** · [Verification protocol](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.fetch_lfw_pairs.html) · [13,233 images](https://ndownloader.figshare.com/files/5976015) · [6,000 pairs](https://ndownloader.figshare.com/files/5976006)

## Team

| Member | Responsibility |
| --- | --- |
| Malek Osama Mohammed | Recognition, enrollment storage, CSV logging and integration |
| Yousuf Alqady | Webcam input, detection and face alignment |
| Areej Mohamed | Dataset collection and labeling, evaluation and documentation |

The team wrote the attendance package (`vision.py`, `storage.py` and `__main__.py`) and the project scripts. The OpenCV Zoo demo files under `vendor/` retain their original licenses.

## Run the public demonstration

**Malek Osama Mohammed** will present the application on his laptop. The offline test on that machine covered recognition, rejection, duplicate blocking, a false acceptance, a new lecture and CSV export. Both models and all 400 ORL photos are available locally.

On Windows, extract the ZIP and double-click **OPEN_DEMO.bat**. Use Python 3.10–3.12 with Tk support. The first launch installs dependencies. The GitHub source ZIP downloads the pretrained models and ORL samples during setup. The full university ZIP includes both. This demonstration uses still images and leaves the camera off.

**Before presenting**, run the demo once on the presentation laptop while online. Keep the extracted folder and its Python environment together. The walkthrough works offline after setup and needs no LFW download.

1. Click **Check in** twice for an enrolled face. Only the first attempt adds a row.
2. Select **Unknown visitor** and click **Check in**. The CSV stays unchanged.
3. Select **False acceptance** to see how a score just above the threshold creates an incorrect record.
4. Choose **New lecture**, return to the first face and check in again. **Export CSV** saves the demo log.

Each launch uses a new log in `output/walkthrough/`. The original evaluation evidence stays untouched.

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

Evidence: [metrics](output/demo/metrics.json), [per-image predictions](output/demo/predictions.csv), and [test log](output/demo/test_results.txt). Processing time is not live webcam FPS. Simulated camera behavior was checked; a physical camera trial has not been conducted.

## Enrollment experiment

Both networks are pretrained. We varied only the number of enrollment photos per identity. All three configurations identified 60/60 and rejected 50/50 on validation.

| Photos per person | Known correct | Unknown rejected | False accepts | Test accuracy |
|---:|---:|---:|---:|---:|
| 1 | 90/90 | 50/50 | 0/50 | 100.00% |
| 3 | 90/90 | 49/50 | 1/50 | 99.29% |
| 5 (original final setting) | 90/90 | 45/50 | 5/50 | 96.43% |

One photo performed best on these five unknown test people. We kept the original five-photo configuration to avoid selecting a model on the test set. See the [comparison table](output/comparison/metrics.csv) and [per-image decisions](output/comparison/predictions.csv).

## External evaluation with LFW

Run `python scripts/evaluate_lfw.py` from the project root after setting up the environment. It uses the public gallery in `output/demo/gallery.json` from the ZIP or a previous public demo run. It reuses verified files in `data/lfw_cache/` or downloads the 243 MB funneled archive and the pair list. The Windows walkthrough and the ORL evaluation still work without LFW.

- **Verification** compares two photos at a time. We pool the ten folds of the standard pair list with the same 0.363 threshold throughout. The OpenCV example already reports this threshold on LFW, so this is a reproduction at a fixed threshold. No fold is used to tune the system.
- **Gallery search** takes photo 0001 from each of 5,749 LFW identities. We assume these identities are outside the anonymous ORL gallery and search its 30 templates. No LFW face is enrolled. An accepted query is a potential false check-in under this assumption.
- **Coverage** counts the attempts with a score. We report missing and multiple faces separately. No unscored case counts as a correct rejection. The experiments reuse photos and their results should stay separate.

| LFW check | Attempts | Scored | Multiple faces | Result |
|---|---:|---:|---:|---|
| Verification | 6,000 | 4,633 | 1,367 | 4,595 correct among scored pairs (99.18%) |
| Search against ORL | 5,749 | 5,032 | 717 | 5,015 rejected and 17 accepted (0.34% of scored photos) |

Verification produced three false matches and 35 false non-matches. Counting unscored pairs as failures gives 76.58% correct overall. The external search accepted 0.30% of all attempts. It did not write attendance records.

See [metrics and hashes](output/lfw/metrics.json), [fold results](output/lfw/fold_metrics.csv), [pair decisions](output/lfw/pair_decisions.csv) and [gallery decisions](output/lfw/probe_decisions.csv). Pair numbers follow the source order. Probe numbers follow sorted LFW paths ending in _0001.jpg. The LFW outputs contain no names, photos or face vectors.

## Optional webcam walkthrough

**WEBCAM_TEST.bat** opens a local preview. With only yourself in view, press **Space** to begin or **Esc** to stop. The test checks for rejection against one public reference, enrolls five frames in memory, and checks for a match and a blocked duplicate. It saves no images or templates. It deletes the temporary CSV on exit. To rehearse with ORL images and no camera, run `python scripts/webcam_test.py --self-test`.

## Collect student images and run attendance

```console
python -m attendance capture --id demo01 --name "Demo Student" --count 15
python -m attendance enroll --id demo01 --name "Demo Student" --images data/private/demo01/enrollment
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

See the [report editing instructions](report/EDITING.txt) to update the collection dates and rebuild the PDF from the [editable source](report/build_report.py).

## Attribution

The AT&T Database of Faces, formerly ORL, is credited to **AT&T Laboratories Cambridge** and **Olivetti Research Laboratory**. Its photographs are not licensed under the OpenCV software licenses. YuNet files retain their **MIT** license; SFace files retain their **Apache 2.0** license. Original notices are retained in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) and the vendored directories.
