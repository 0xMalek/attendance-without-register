"""Number the local public images once. Do not consult saved predictions."""
from pathlib import Path

import cv2

from attendance.storage import Gallery
from scripts.run_public_demo import read_manifest


def orl_photos(project):
    data = project / "data/public_samples"
    rows = read_manifest(data)
    enrolled = {r["student_id"] for r in rows if r["split"] == "enrollment"}
    photos = []
    for split, count in (("test", 90), ("unknown_test", 50)):
        selected = [r for r in rows if r["split"] == split]
        if len(selected) != count or any((r["student_id"] in enrolled) != (split == "test")
                                         for r in selected):
            raise ValueError("Check the local ORL enrollment and test split.")
        photos.extend(sorted((data / r["path"] for r in selected),
                             key=lambda p: (int(p.parent.name[1:]), int(p.stem))))
    return photos


def public_gallery(project, engine):
    gallery = Gallery(project / "output/demo/gallery.json")
    if not gallery.entries:
        data = project / "data/public_samples"
        groups = {}
        for row in read_manifest(data):
            if row["split"] == "enrollment":
                photo = cv2.imread(str(data / row["path"]))
                key = row["student_id"], row["name"]
                groups.setdefault(key, []).append(engine.embedding(photo))
        for (key, name), vectors in groups.items():
            gallery.enroll(key, name, vectors)
    if set(gallery.entries) != {f"public_s{i:02d}" for i in range(1, 31)}:
        raise ValueError("The public gallery must contain the 30 ORL identities.")
    return gallery
