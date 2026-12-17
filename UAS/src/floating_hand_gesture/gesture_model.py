from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np


GESTURE_BY_CLASS = {
    "rock": "Closed_Fist",
    "paper": "Open_Palm",
    "scissors": "Victory",
}


@dataclass(frozen=True)
class GesturePrediction:
    gesture: str
    confidence: float | None
    landmarks: tuple[tuple[float, float, float], ...]
    world_landmarks: tuple[tuple[float, float, float], ...] = ()
    grip_confirmed: bool = False


def create_recognizer(
    model_path: Path, *, video: bool = False
) -> mp.tasks.vision.GestureRecognizer:
    if not model_path.is_file():
        raise FileNotFoundError(model_path)

    vision = mp.tasks.vision
    options = vision.GestureRecognizerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE,
        num_hands=1,
    )
    return vision.GestureRecognizer.create_from_options(options)


def load_rgb(path: Path) -> np.ndarray | None:
    encoded = np.fromfile(path, dtype=np.uint8)
    if encoded.size == 0:
        return None

    bgr = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    return None if bgr is None else cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def predict_rgb(
    recognizer: mp.tasks.vision.GestureRecognizer, rgb: np.ndarray, *, timestamp_ms: int | None = None
) -> GesturePrediction:
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    if timestamp_ms is None:
        result = recognizer.recognize(image)
    else:
        result = recognizer.recognize_for_video(image, timestamp_ms)
    if not result.hand_landmarks:
        return GesturePrediction("NO_HAND", None, ())

    landmarks = tuple((point.x, point.y, point.z) for point in result.hand_landmarks[0])
    world_landmarks = ()
    if result.hand_world_landmarks:
        world_landmarks = tuple((point.x, point.y, point.z) for point in result.hand_world_landmarks[0])
    if not result.gestures or not result.gestures[0]:
        return GesturePrediction("NO_GESTURE", None, landmarks, world_landmarks)

    top = max(result.gestures[0], key=lambda category: category.score)
    gesture = "NO_GESTURE" if top.category_name in (None, "None") else top.category_name
    return GesturePrediction(gesture, top.score, landmarks, world_landmarks)


def has_curled_fingers(world_landmarks: tuple[tuple[float, float, float], ...]) -> bool:
    points = np.asarray(world_landmarks, dtype=np.float64)
    if points.shape != (21, 3) or not np.isfinite(points).all():
        return False

    # Finger lengths and joint angles in 3D are independent of camera-facing orientation.
    fingers = points[5:].reshape(4, 4, 3)
    bones = np.diff(fingers, axis=1)
    lengths = np.linalg.norm(bones, axis=2)
    if np.any(lengths <= 1e-6):
        return False

    reach = np.linalg.norm(fingers[:, -1] - fingers[:, 0], axis=1) / lengths.sum(axis=1)
    pip_cosine = np.sum(bones[:, 0] * bones[:, 1], axis=1) / (lengths[:, 0] * lengths[:, 1])
    curled = (reach <= 0.80) & (pip_cosine <= 0.65)
    return bool(curled.sum() >= 3 and np.all(reach < 0.90))


def landmark_features(
    landmarks: tuple[tuple[float, float, float], ...], image_shape: tuple[int, ...]
) -> np.ndarray | None:
    points = np.asarray(landmarks, dtype=np.float64)
    if points.shape != (21, 3) or not np.isfinite(points).all():
        return None

    height, width = image_shape[:2]
    points[:, 1] *= height / width
    points -= points[0].copy()

    # Align the image-plane axes with the wrist-to-middle-finger vector.
    towards_fingers = points[9, :2]
    palm_length = np.linalg.norm(towards_fingers)
    if palm_length < 1e-6:
        return None

    forward = towards_fingers / palm_length
    lateral = np.array([forward[1], -forward[0]])
    points[:, :2] = points[:, :2] @ np.column_stack((lateral, forward))
    return (points / palm_length).ravel()
