"""Validated local enrollment storage and persistent duplicate-safe CSV logs."""

from __future__ import annotations

import csv
import json
import math
import re
from datetime import date, datetime
from pathlib import Path
from typing import Iterable


IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def validate_identifier(value: str, label: str = "Student ID") -> str:
    """Keep identifiers stable and safe to use in local filenames."""
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} must contain 1-64 letters, digits, '_' or '-'.")
    return value


def _name(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError("Name must be nonempty text of at most 200 characters.")
    if any(ord(character) < 32 for character in value):
        raise ValueError("Name must not contain control characters.")
    return value.strip()


def _normalized(values: Iterable[float]) -> list[float]:
    try:
        vector = [float(value) for value in values]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Embedding must be a sequence of finite numbers.") from exc
    if not vector or not all(math.isfinite(value) for value in vector):
        raise ValueError("Embedding must contain finite numbers and cannot be empty.")
    norm = math.sqrt(sum(value * value for value in vector))
    if not math.isfinite(norm) or norm <= 1e-12:
        raise ValueError("Embedding must have a nonzero finite norm.")
    return [value / norm for value in vector]


class Gallery:
    """A normalized mean face template for every enrolled identity.

    ``entries`` is ``{student_id: {"name": ..., "embedding": [...]}}``.
    ``enroll`` updates this in memory; call ``save`` to commit to disk.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.entries: dict[str, dict] = {}
        if self.path.exists():
            self._load()

    def _load(self) -> None:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeError) as exc:
            raise ValueError(f"Cannot read gallery {self.path}: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError("Gallery must be a JSON object with version 1.")
        students = payload.get("students")
        if not isinstance(students, dict):
            raise ValueError("Gallery students must be a JSON object.")
        expected_dimension = None
        for student_id, entry in students.items():
            validate_identifier(student_id)
            if not isinstance(entry, dict) or "embedding" not in entry:
                raise ValueError(f"Invalid gallery entry for {student_id}.")
            vector = _normalized(entry["embedding"])
            if expected_dimension is None:
                expected_dimension = len(vector)
            if len(vector) != expected_dimension:
                raise ValueError("All gallery embeddings must have the same dimension.")
            self.entries[student_id] = {"name": _name(entry.get("name")), "embedding": vector}

    def get(self, student_id: str) -> dict | None:
        return self.entries.get(student_id)

    def enroll(self, student_id: str, name: str, embeddings: Iterable[Iterable[float]]) -> dict:
        """Replace an identity with the normalized mean of its enrollment images."""
        validate_identifier(student_id)
        clean_name = _name(name)
        vectors = [_normalized(vector) for vector in embeddings]
        if not vectors:
            raise ValueError("Enrollment requires at least one valid face embedding.")
        dimension = len(vectors[0])
        if any(len(vector) != dimension for vector in vectors):
            raise ValueError("Enrollment embeddings must all have the same dimension.")
        if any(len(entry["embedding"]) != dimension for entry in self.entries.values()):
            raise ValueError("Enrollment embedding dimension does not match the gallery.")
        average = [sum(vector[i] for vector in vectors) / len(vectors) for i in range(dimension)]
        entry = {"name": clean_name, "embedding": _normalized(average)}
        self.entries[student_id] = entry
        return entry

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "students": self.entries}
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(self.path)


class AttendanceLog:
    """CSV attendance with persistent uniqueness by student and session.

    Each ``record`` call rereads the file, so restarting the application or
    creating a new object does not create another record in the same session.
    This prototype assumes one writer; it is not a multi-process database.
    """

    FIELDS = ["student_id", "name", "date", "session_id", "check_in_time", "score"]

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if self.path.exists():
            self.rows()  # Surface malformed files before a webcam loop starts.

    def rows(self) -> list[dict[str, str]]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", newline="", encoding="utf-8-sig") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != self.FIELDS:
                    raise ValueError(f"Attendance CSV must have columns: {', '.join(self.FIELDS)}")
                result = []
                seen = set()
                for line, row in enumerate(reader, start=2):
                    if None in row or any(value is None for value in row.values()):
                        raise ValueError(f"Malformed attendance CSV at line {line}.")
                    try:
                        validate_identifier(row["student_id"])
                        validate_identifier(row["session_id"], "Session ID")
                        _name(row["name"])
                        day = date.fromisoformat(row["date"])
                        timestamp = datetime.fromisoformat(row["check_in_time"])
                        score = float(row["score"])
                        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                            raise ValueError("Check-in time must include a timezone offset.")
                        if timestamp.date() != day:
                            raise ValueError("Date and check-in timestamp disagree.")
                        if not math.isfinite(score) or not -1 <= score <= 1:
                            raise ValueError("Cosine score must be finite and in [-1, 1].")
                        key = (row["student_id"], row["session_id"])
                        if key in seen:
                            raise ValueError("Duplicate student/session already exists.")
                        seen.add(key)
                    except (TypeError, ValueError, OverflowError) as exc:
                        raise ValueError(f"Invalid attendance CSV at line {line}: {exc}") from exc
                    result.append(row)
                return result
        except (OSError, UnicodeError, csv.Error) as exc:
            raise ValueError(f"Cannot read attendance CSV {self.path}: {exc}") from exc

    def record(self, student_id: str, name: str, session_id: str, score: float,
               timestamp: datetime | None = None) -> bool:
        """Append once and return True, or return False for an existing check-in."""
        validate_identifier(student_id)
        validate_identifier(session_id, "Session ID")
        clean_name = _name(name)
        try:
            score = float(score)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Cosine score must be finite and in [-1, 1].") from exc
        if not math.isfinite(score) or not -1 <= score <= 1:
            raise ValueError("Cosine score must be finite and in [-1, 1].")
        if any(row["student_id"] == student_id and row["session_id"] == session_id for row in self.rows()):
            return False
        if timestamp is None:
            timestamp = datetime.now().astimezone()
        elif not isinstance(timestamp, datetime):
            raise ValueError("Timestamp must be a datetime object.")
        elif timestamp.tzinfo is None:
            timestamp = timestamp.astimezone()
        row = {
            "student_id": student_id,
            "name": clean_name,
            "date": timestamp.date().isoformat(),
            "session_id": session_id,
            "check_in_time": timestamp.isoformat(timespec="seconds"),
            "score": f"{score:.6f}",
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.path.exists()
        with self.path.open("a", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.FIELDS)
            if write_header:
                writer.writeheader()
            writer.writerow(row)
        return True
