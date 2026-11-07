"""YuNet face detection and SFace embeddings with cosine gallery matching."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


class FaceEngine:
    """CPU inference using OpenCV's pretrained YuNet and SFace ONNX models."""

    DETECTOR_FILENAME = "face_detection_yunet_2023mar.onnx"
    RECOGNIZER_FILENAME = "face_recognition_sface_2021dec.onnx"

    def __init__(self, model_dir: str | Path, detection_threshold: float = 0.8):
        model_dir = Path(model_dir)
        if not 0 < detection_threshold <= 1:
            raise ValueError("Detection threshold must be in (0, 1].")
        detection_model = model_dir / self.DETECTOR_FILENAME
        recognition_model = model_dir / self.RECOGNIZER_FILENAME
        for model in (detection_model, recognition_model):
            if not model.is_file() or model.stat().st_size < 1024:
                raise FileNotFoundError(
                    f"Missing or incomplete model: {model}. Run the project setup/download script first."
                )
        if not hasattr(cv2, "FaceDetectorYN") or not hasattr(cv2, "FaceRecognizerSF"):
            raise RuntimeError("This OpenCV build lacks FaceDetectorYN/FaceRecognizerSF. Install requirements.txt.")
        try:
            self.detector = cv2.FaceDetectorYN.create(
                str(detection_model), "", (320, 320), float(detection_threshold), 0.3, 5000,
                cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU,
            )
            self.recognizer = cv2.FaceRecognizerSF.create(
                str(recognition_model), "", cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU,
            )
        except cv2.error as exc:
            raise RuntimeError(f"Cannot load face models; verify their downloads and OpenCV version: {exc}") from exc

    @staticmethod
    def _image(image: np.ndarray) -> np.ndarray:
        if not isinstance(image, np.ndarray) or image.size == 0:
            raise ValueError("Input image is empty or unreadable.")
        if image.dtype != np.uint8:
            raise ValueError("Input image must use uint8 pixel values.")
        if image.ndim == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        elif image.ndim == 3 and image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
        elif image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Input image must be grayscale, BGR, or BGRA.")
        return np.ascontiguousarray(image)

    def detect(self, image: np.ndarray) -> np.ndarray:
        """Return Nx15 face rows in original image coordinates.

        Large images are resized to a maximum side of 1280 pixels for inference;
        boxes and five landmark coordinates are mapped back before alignment.
        """
        image = self._image(image)
        height, width = image.shape[:2]
        scale = min(1.0, 1280.0 / max(width, height))
        resized = image if scale == 1 else cv2.resize(image, (round(width * scale), round(height * scale)))
        self.detector.setInputSize((resized.shape[1], resized.shape[0]))
        _, faces = self.detector.detect(resized)
        if faces is None:
            return np.empty((0, 15), dtype=np.float32)
        faces = faces.astype(np.float32, copy=True)
        if scale != 1:
            # Actual rounded dimensions avoid subpixel errors after resizing.
            sx, sy = width / resized.shape[1], height / resized.shape[0]
            faces[:, [0, 2, 4, 6, 8, 10, 12]] *= sx
            faces[:, [1, 3, 5, 7, 9, 11, 13]] *= sy
        return faces

    def _embedding_for_face(self, image: np.ndarray, face: np.ndarray) -> np.ndarray:
        aligned = self.recognizer.alignCrop(image, face)
        vector = self.recognizer.feature(aligned).reshape(-1).astype(np.float32, copy=True)
        norm = float(np.linalg.norm(vector))
        if not np.isfinite(vector).all() or not np.isfinite(norm) or norm <= 1e-12:
            raise ValueError("Face feature extraction produced an invalid embedding.")
        return vector / norm

    def embedding(self, image: np.ndarray, require_single: bool = True) -> np.ndarray:
        image = self._image(image)
        faces = self.detect(image)
        if len(faces) == 0:
            raise ValueError("No face detected. Use a clearer, closer, well-lit image.")
        if require_single and len(faces) != 1:
            raise ValueError("Multiple faces detected. Provide one face at a time.")
        # YuNet rows are confidence ordered; choose the highest score explicitly.
        face = faces[int(np.argmax(faces[:, 14]))]
        return self._embedding_for_face(image, face)

    def recognize(self, image: np.ndarray, gallery, threshold: float = 0.363) -> dict:
        """Match to normalized gallery means, rejecting missing or multiple faces."""
        if not np.isfinite(threshold) or not -1 <= threshold <= 1:
            raise ValueError("Recognition threshold must be finite and in [-1, 1].")
        entries = gallery.entries if hasattr(gallery, "entries") else gallery
        if not isinstance(entries, dict):
            raise ValueError("Gallery must be a dictionary of enrolled identities.")
        result = {"student_id": None, "name": "Unknown", "score": None, "status": "unknown"}
        image = self._image(image)
        faces = self.detect(image)
        if len(faces) != 1:
            result["status"] = "no_face" if len(faces) == 0 else "multiple_faces"
            return result
        vector = self._embedding_for_face(image, faces[0])
        best_student, best_name, best_score = None, "Unknown", -float("inf")
        for student_id, entry in entries.items():
            template = np.asarray(entry.get("embedding"), dtype=np.float32).reshape(-1)
            if template.shape != vector.shape or not np.isfinite(template).all():
                raise ValueError(f"Invalid gallery embedding for {student_id}; rebuild enrollment.")
            norm = float(np.linalg.norm(template))
            if not np.isfinite(norm) or norm <= 1e-12:
                raise ValueError(f"Invalid gallery embedding for {student_id}; rebuild enrollment.")
            score = float(np.clip(np.dot(vector, template / norm), -1, 1))
            if score > best_score:
                best_student, best_name, best_score = student_id, entry.get("name", student_id), score
        if best_student is not None:
            result["score"] = best_score
            if best_score >= threshold:
                result.update(student_id=best_student, name=best_name, status="recognized")
        return result
