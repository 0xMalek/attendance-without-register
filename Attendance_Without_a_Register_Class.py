# Import the libraries

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import cv2

import sys, json, shutil, tempfile, subprocess
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256

version = "073822baa3b8e3de2f8427d9d711e2a8651cb6eb"
url = "https://github.com/0xMalek/attendance-without-register/archive/"
source = Path("Attendance_Source_073822b.zip")
work = Path(tempfile.mkdtemp())

if not source.exists():
    source = work / source
    urlretrieve(url + version + ".zip", source)

with ZipFile(source) as files:
    names = sorted(i.filename for i in files.infolist() if not i.is_dir())
    data = b"".join(name.encode() + files.read(name) for name in names)
    if sha256(data).hexdigest() != "ac1f0307c6864226306248cd983df2e99521a79cec95981ab6809e0a7d2c0889":
        raise ValueError("The project files have changed")
    files.extractall(work, members=[n for n in names if "/output/" not in n])

project = work / ("attendance-without-register-" + version)
sys.path.insert(0, str(project))

# Load the dataset

from scripts import download_assets
from attendance.storage import AttendanceLog

download_assets.ROOT = project
assets = json.loads((project / "ASSET_SOURCES.json").read_text())["assets"]
for file in assets:
    path = Path(file["path"])
    if path.suffix in [".onnx", ".zip"]:
        if path.exists():
            shutil.copyfile(path, project / path)
        download_assets.download(file, file, force=False)

download_assets.prepare_dataset()
folder = project / "data/public_samples"
df = pd.read_csv(folder / "manifest.csv")

print("Images:", len(df))
print("People:", df.student_id.nunique())
print(df["split"].value_counts())

def read_image(path):
    image = cv2.imread(str(folder / path))
    if image is None:
        raise ValueError("Can't open " + path)
    return image

fig, axes = plt.subplots(1, 5, figsize=(8, 2))
for ax, path in zip(axes, df.path[:5]):
    ax.imshow(read_image(path)[:,:,0], cmap="gray")
    ax.axis("off")
plt.suptitle("Five enrollment photos of the same person")
plt.show()

# Recognize a face

models = project / "models"
detector = cv2.FaceDetectorYN.create(
    str(models / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8
)
model = cv2.FaceRecognizerSF.create(
    str(models / "face_recognition_sface_2021dec.onnx"), ""
)

def get_features(image):
    h, w = image.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(image)

    if faces is None or len(faces) != 1:
        raise ValueError("Use a photo with one face")

    face = model.alignCrop(image, faces[0])
    x = model.feature(face).flatten()
    return x / np.linalg.norm(x)

X = np.array([get_features(read_image(path)) for path in df.path])
y = df.student_id.to_numpy()

print("Features shape:", X.shape)
print("Labels shape:", y.shape)

enroll = df.split == "enrollment"
val = df.split.isin(["validation", "unknown_validation"])
test = df.split.isin(["test", "unknown_test"])

X_enroll, y_enroll = X[enroll], y[enroll]
labels = np.where(df.enrolled, y, "Unknown")
X_val, y_val = X[val], labels[val]
X_test, y_test = X[test], labels[test]

print("Enrollment:", X_enroll.shape)
print("Validation:", X_val.shape)
print("Test:", X_test.shape)

students = np.unique(y_enroll)

def enroll_faces(n):
    gallery = []
    for student in students:
        photos = X_enroll[y_enroll == student][:n]
        avg = photos.mean(axis=0)
        gallery.append(avg / np.linalg.norm(avg))
    return np.array(gallery)

gallery = enroll_faces(5)
print("Gallery shape:", gallery.shape)

threshold = 0.363

def predict(X, gallery):
    scores = X @ gallery.T
    best = scores.argmax(axis=1)
    similarity = scores.max(axis=1)
    predicted = np.where(similarity >= threshold, students[best], "Unknown")
    return predicted, similarity

y_pred, scores = predict(X_test, gallery)
known = y_test != "Unknown"
correct = y_test == y_pred

print("Known faces recognized:", correct[known].sum(), "out of", known.sum())
print("Unknown faces rejected:", correct[~known].sum(), "out of", (~known).sum())
print("False accepts:", ((~known) & (y_pred != "Unknown")).sum())
print("Test accuracy:", round(correct.mean() * 100, 2), "%")

# Compare 1, 3 and 5 enrollment photos

def evaluate(X, y, gallery):
    pred, _ = predict(X, gallery)
    known = y != "Unknown"
    correct = pred == y
    recognized = correct[known].sum()
    rejected = correct[~known].sum()
    false_accepts = (~known).sum() - rejected
    accuracy = round(correct.mean() * 100, 2)
    return [recognized, rejected, false_accepts, accuracy]

results = []
for n in [1, 3, 5]:
    g = enroll_faces(n)
    results.append([n, "Validation"] + evaluate(X_val, y_val, g))
    results.append([n, "Test"] + evaluate(X_test, y_test, g))

columns = ["Photos", "Set", "Recognized", "Rejected", "False accepts", "Accuracy %"]
results = pd.DataFrame(results, columns=columns)
print(results.to_string(index=False))

comparison = results[results.Set == "Test"]
plt.figure(figsize=(5, 3))
plt.bar(comparison.Photos.astype(str), comparison["False accepts"], color="teal")
plt.xlabel("Enrollment photos per person")
plt.ylabel("False accepts out of 50")
plt.yticks(range(6))
plt.show()

# Mark attendance

examples = {
    "Enrolled": "orl/s1/8.pgm",
    "Another student": "orl/s2/9.pgm",
    "Unknown": "orl/s39/7.pgm",
    "False match": "orl/s37/5.pgm"
}
log = AttendanceLog(work / "attendance.csv")

def check_in(student, lecture, score):
    if student == "Unknown":
        print("No attendance recorded")
        return

    name = df.loc[df.student_id == student, "name"].iloc[0]
    if log.record(str(student), name, lecture, float(score)):
        print("Attendance saved")
    else:
        print("Already marked for this lecture")

example = "Enrolled"
lecture = "Lecture_01"

image = read_image(examples[example])
new_face = get_features(image)
prediction, score = predict(new_face.reshape(1, -1), gallery)

plt.figure(figsize=(2, 2))
plt.imshow(image[:,:,0], cmap="gray")
plt.title(example)
plt.axis("off")
plt.show()

print("Predicted ID:", prediction[0])
print("Similarity:", round(float(score[0]), 4))
check_in(prediction[0], lecture, score[0])
check_in(prediction[0], lecture, score[0])

attendance = pd.DataFrame(log.rows())
print(attendance.to_string(index=False))

predictions = pd.DataFrame({
    "Photo": df.path[test].to_numpy(),
    "Expected": y_test,
    "Predicted": y_pred,
    "Similarity": scores.round(4)
})
print(predictions[~correct].to_string(index=False))

# Test on Labeled Faces in the Wild

def run_script(script, *args):
    command = [sys.executable, "scripts/" + script] + list(args)
    result = subprocess.run(command, cwd=project, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout

output = project / "output"
run_script("run_public_demo.py")
app = pd.read_csv(output / "demo/predictions.csv")
app = app.set_index("path").loc[predictions.Photo]

assert np.array_equal(app.predicted_id, y_pred)
print("Matching predictions:", len(app), "out of", len(y_pred))

cache = Path("data/lfw_cache").resolve()
print("Processing the LFW photos...")
run_script("evaluate_lfw.py", "--cache", str(cache))
lfw = json.loads((output / "lfw/metrics.json").read_text())

pairs = lfw["verification"]
probes = lfw["external_probes"]

print("Pairs scored:", pairs["scored"], "out of", pairs["total"])
print("Accuracy on scored pairs:", round(pairs["accuracy_scored"] * 100, 2), "%")
print("Correct out of all pairs:", round(pairs["correct_fraction_all"] * 100, 2), "%")
print("False matches:", pairs["false_matches"])
print("False non-matches:", pairs["false_nonmatches"])

print("External photos:", probes["total"])
print("Rejected:", probes["rejected"])
print("Accepted:", probes["accepted"])
print("No score:", probes["unavailable"])
print("Accepted among scored:", round(probes["acceptance_scored"] * 100, 2), "%")
print("Accepted among all:", round(probes["acceptance_per_attempt"] * 100, 2), "%")

# Check the application and save the results

run_script("run_checks.py")
checks = json.loads((output / "demo/test_summary.json").read_text())

print("Tests:", checks["tests_run"])
print("Failed:", checks["failures"] + checks["errors"])
print("Skipped:", checks["skipped"])
assert checks["success"] and checks["tests_run"] == 20 and checks["skipped"] == 0

results.to_csv(work / "comparison.csv", index=False)
predictions.to_csv(work / "test.csv", index=False)

with ZipFile("Attendance_Class_Results.zip", "w", compression=ZIP_DEFLATED) as file:
    for path in work.glob("*.csv"):
        file.write(path, path.name)
    file.write(folder / "manifest.csv", "manifest.csv")
    for group in ["demo", "lfw"]:
        for path in (output / group).iterdir():
            if path.suffix in [".csv", ".json", ".txt"] and path.name != "gallery.json":
                file.write(path, group + "/" + path.name)

print("Saved Attendance_Class_Results.zip")

# What we found
