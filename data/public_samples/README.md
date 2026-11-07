# Public sample dataset

This folder contains the complete **AT&T Database of Faces**, formerly the ORL
Database of Faces. Credit: **AT&T Laboratories Cambridge** and **Olivetti
Research Laboratory** (as named in the original archive README). The original source
page is https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html and the
original download is
https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip .
The downloaded source page, original archive and archive README are retained.

There are 400 distinct source images: 10 photographs for each of 40 subjects.
Each image is a 92 by 112 pixel grayscale PGM. The images date from 1992-1994.
The original source describes variation in lighting, expression and glasses,
with predominantly frontal faces against a dark background. These photographs
are public benchmark samples, not photographs of the project team or enrolled
classmates. Names such as `AT&T subject 01` are anonymous dataset labels.

## Included files

- `orl/s1/1.pgm` through `orl/s40/10.pgm`: original images extracted without editing.
- `att_faces.zip`: original downloaded archive.
- `ORIGINAL_README.txt`: original archive README.
- `DATASET_SOURCE.html`: saved source description and attribution request.
- `manifest.csv`: identity labels and the project-defined evaluation splits.

## Reproducible split

The following deterministic split was chosen for this project. It is not an
official AT&T benchmark protocol and it does not establish webcam attendance
performance. No augmented copies are counted as independent photographs.

| Subjects | Image numbers | Split | Images |
| --- | --- | --- | ---: |
| s1-s30 | 1-5 | enrollment | 150 |
| s1-s30 | 6-7 | validation | 60 |
| s1-s30 | 8-10 | test | 90 |
| s31-s35 | 1-10 | unknown_validation | 50 |
| s36-s40 | 1-10 | unknown_test | 50 |
| Total | | | 400 |

Only the 30 enrolled identities belong in the gallery. Subjects 31-40 must
remain unknown to the attendance matcher. The unknown validation identities
and unknown final-test identities are disjoint. Threshold selection must use
validation and unknown_validation only; reserve test and unknown_test for the
final evaluation. Different image numbers are disjoint images, but the archive
does not provide capture-session metadata, so this split cannot claim to be
session-independent.

The CSV columns are `path,student_id,name,split,enrolled`. Paths are relative to
this folder. True source identities are retained in unknown rows to audit the
split; those identities must not be added to the gallery. Example identifier:
`public_s01`. These are demonstration identifiers, not university student IDs.

## Source terms and rebuilding

The original source page requests credit to AT&T Laboratories Cambridge when
using the images. Its source description is preserved here. The dataset has
not been relabeled as MIT, Apache or Creative Commons; the OpenCV software
licenses do not cover these photographs. This copy is supplied for the
requested local educational project.

From the project folder, `python scripts/download_assets.py` checks the recorded
SHA-256 hashes, retrieves missing assets and recreates the manifest. The source
URLs, byte sizes and checksums are recorded in `ASSET_SOURCES.json`.

Use the webcam enrollment command to collect separate, consented images for the
actual classroom demonstration. The public sample results should be reported
separately from any later webcam results.
