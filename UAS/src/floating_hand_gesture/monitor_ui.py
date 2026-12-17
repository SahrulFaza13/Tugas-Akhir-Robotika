from dataclasses import dataclass

import cv2
import mediapipe as mp
import numpy as np

from floating_hand_gesture.gesture_model import GesturePrediction
from floating_hand_gesture.joystick_preview import DEAD_ZONE, MAX_PWM, MotionPreview


WINDOW_NAME = "Floating Hand Joystick"
WIDTH, HEIGHT = 1240, 744
CAMERA_X, CAMERA_Y, CAMERA_W, CAMERA_H = 26, 135, 760, 539
PANEL_X, PANEL_RIGHT = 810, 1214

# OpenCV expects BGR colors.
PAPER = (236, 241, 245)
WHITE = (251, 253, 255)
INK = (39, 32, 21)
MUTED = (87, 82, 67)
LINE = (211, 216, 216)
TEAL = (79, 101, 12)
TEAL_LIGHT = (226, 239, 222)
AMBER = (24, 62, 112)
AMBER_LIGHT = (221, 236, 250)
VIDEO_BG = (47, 38, 28)
BONE = (196, 249, 196)
ORIGIN = (87, 211, 255)

LABELS = {
    "Closed_Fist": "Genggam",
    "Open_Palm": "Telapak terbuka",
    "Victory": "Dua jari",
    "NO_HAND": "Tangan tidak terdeteksi",
    "INVALID_LANDMARKS": "Landmark tidak valid",
}
CONNECTIONS = mp.tasks.vision.HandLandmarksConnections.HAND_CONNECTIONS


@dataclass(frozen=True, slots=True)
class MonitorReading:
    prediction: GesturePrediction
    motion: MotionPreview
    threshold: float
    source: str
    fps: float | None
    inference_ms: float | None
    robot_port: str | None = None
    robot_reply: str = ""
    robot_armed: bool = False
    pwm_limit: int = MAX_PWM


def _text(image, value, x, y, *, size=0.55, color=INK, weight=1, right=False):
    font = cv2.FONT_HERSHEY_SIMPLEX
    if right:
        (width, _), _ = cv2.getTextSize(value, font, size, weight)
        x -= width
    cv2.putText(image, value, (x, y), font, size, color, weight, cv2.LINE_AA)


def _camera_view(canvas, frame, reading):
    view = canvas[CAMERA_Y:CAMERA_Y + CAMERA_H, CAMERA_X:CAMERA_X + CAMERA_W]
    view[:] = VIDEO_BG
    if frame is None:
        _text(view, reading.motion.detail, 28, 56, size=0.75, color=WHITE, weight=2)
        return

    height, width = frame.shape[:2]
    scale = min(CAMERA_W / width, CAMERA_H / height)
    new_w, new_h = max(1, round(width * scale)), max(1, round(height * scale))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    preview = cv2.resize(frame, (new_w, new_h), interpolation=interpolation)

    def pixel(point):
        return round(point[0] * (new_w - 1)), round(point[1] * (new_h - 1))

    motion = reading.motion
    if motion.anchor is not None and motion.center is not None:
        anchor, center = pixel(motion.anchor), pixel(motion.center)
        radius = max(1, round(motion.radius_px * scale))
        cv2.circle(preview, anchor, radius, INK, 4, cv2.LINE_AA)
        cv2.circle(preview, anchor, radius, ORIGIN, 2, cv2.LINE_AA)
        cv2.circle(preview, anchor, max(1, round(radius * DEAD_ZONE)), ORIGIN, 1, cv2.LINE_AA)
        cv2.line(preview, anchor, center, ORIGIN, 2, cv2.LINE_AA)
        cv2.circle(preview, anchor, 4, ORIGIN, -1, cv2.LINE_AA)

    landmarks = reading.prediction.landmarks
    if len(landmarks) == 21 and np.isfinite(landmarks).all():
        points = [pixel(point) for point in landmarks]
        for edge in CONNECTIONS:
            start, end = points[edge.start], points[edge.end]
            cv2.line(preview, start, end, VIDEO_BG, 5, cv2.LINE_AA)
            cv2.line(preview, start, end, BONE, 2, cv2.LINE_AA)
        for point in points:
            cv2.circle(preview, point, 5, VIDEO_BG, -1, cv2.LINE_AA)
            cv2.circle(preview, point, 3, WHITE, -1, cv2.LINE_AA)

    x, y = (CAMERA_W - new_w) // 2, (CAMERA_H - new_h) // 2
    view[y:y + new_h, x:x + new_w] = preview


def _wheel(canvas, label, value, limit, y):
    x, end = PANEL_X + 24, PANEL_RIGHT - 24
    center = (x + end) // 2
    edge = center + round((end - center) * value / limit)
    _text(canvas, label, x, y)
    _text(canvas, f"{value:+d}" if value else "0", end, y, right=True, weight=2)
    cv2.rectangle(canvas, (x, y + 10), (end, y + 20), LINE, -1)
    if edge != center:
        cv2.rectangle(canvas, (min(edge, center), y + 10), (max(edge, center), y + 20), TEAL, -1)
    cv2.line(canvas, (center, y + 6), (center, y + 24), INK, 1, cv2.LINE_AA)


def render_monitor(frame: np.ndarray | None, reading: MonitorReading) -> np.ndarray:
    canvas = np.full((HEIGHT, WIDTH, 3), PAPER, dtype=np.uint8)
    _text(canvas, WINDOW_NAME, 26, 54, size=1.22, weight=2)
    _text(canvas, reading.source, 27, 84, size=0.56, color=MUTED)
    simulating = reading.robot_port is None
    locked = not simulating and not reading.robot_armed
    badge = "SIMULASI ROBOT"
    if not simulating:
        badge = "ROBOT TERKUNCI" if locked else "ROBOT SIAP"
    cv2.rectangle(canvas, (1014, 28), (PANEL_RIGHT, 62), AMBER_LIGHT if locked else TEAL_LIGHT, -1)
    _text(canvas, badge, PANEL_RIGHT - 14, 51, size=0.53, weight=2, color=AMBER if locked else TEAL, right=True)

    _text(canvas, "Preview kamera", CAMERA_X, 120, size=0.62, weight=2)
    landmark_count = len(reading.prediction.landmarks)
    _text(canvas, f"Landmark  {landmark_count}/21", CAMERA_X + CAMERA_W, 120, color=MUTED, right=True)
    _camera_view(canvas, frame, reading)

    cv2.rectangle(canvas, (PANEL_X, 106), (PANEL_RIGHT, 674), WHITE, -1)
    cv2.rectangle(canvas, (PANEL_X, 106), (PANEL_RIGHT, 674), LINE, 1)
    x, end = PANEL_X + 24, PANEL_RIGHT - 24
    _text(canvas, "Monitoring robot", x, 146, size=0.74, weight=2)

    motion = reading.motion
    active = motion.status == "AKTIF"
    background, foreground = (TEAL_LIGHT, TEAL) if active else (AMBER_LIGHT, AMBER)
    cv2.rectangle(canvas, (x, 167), (end, 234), background, -1)
    _text(canvas, motion.status, x + 13, 194, weight=2, color=foreground)
    _text(canvas, motion.detail, x + 13, 218, size=0.50, color=INK)

    _text(canvas, "Gestur", x, 269, color=MUTED)
    _text(canvas, "Confidence", end, 269, color=MUTED, right=True)
    prediction = reading.prediction
    gesture = LABELS.get(prediction.gesture, prediction.gesture)
    _text(canvas, gesture, x, 299, size=0.64, weight=2)
    confidence = "-" if prediction.confidence is None else f"{prediction.confidence:.0%}"
    _text(canvas, confidence, end, 299, size=0.64, weight=2, right=True)
    if prediction.grip_confirmed:
        _text(canvas, "Dikonfirmasi bentuk jari", x, 324, size=0.48, color=TEAL)
    _text(canvas, f"Ambang {reading.threshold:.0%}", end, 324, size=0.48, right=True, color=MUTED)
    cv2.line(canvas, (x, 346), (end, 346), LINE, 1)

    _text(canvas, "PWM simulasi" if simulating else "PWM dikirim", x, 375, weight=2)
    limit = reading.pwm_limit
    _text(canvas, f"-{limit} s/d +{limit}", end, 375, size=0.47, color=MUTED, right=True)
    _wheel(canvas, "Motor kiri", motion.left_pwm, limit, 405)
    _wheel(canvas, "Motor kanan", motion.right_pwm, limit, 454)

    cv2.rectangle(canvas, (x, 499), (end, 543), PAPER, -1)
    _text(canvas, "Perintah", x + 12, 527, color=MUTED)
    _text(canvas, motion.command, end - 12, 527, size=0.6, weight=2, right=True)

    fps = "-" if reading.fps is None else f"{reading.fps:.1f} fps"
    latency = "-" if reading.inference_ms is None else f"{reading.inference_ms:.1f} ms"
    _text(canvas, "Kecepatan preview", x, 582, color=MUTED)
    _text(canvas, "Inferensi", end, 582, color=MUTED, right=True)
    _text(canvas, fps, x, 613, size=0.68, weight=2)
    _text(canvas, latency, end, 613, size=0.68, weight=2, right=True)

    cv2.line(canvas, (26, 699), (PANEL_RIGHT, 699), LINE, 1)
    _text(canvas, "Esc / Q   Keluar", 26, 727, color=MUTED)
    _text(canvas, "R   Reset titik pusat", 196, 727, color=MUTED)
    if simulating:
        serial_status = "ESP32 belum terhubung"
    else:
        _text(canvas, "A   Aktifkan", 400, 727, color=MUTED)
        _text(canvas, "Spasi   Kunci robot", 535, 727, color=MUTED)
        serial_status = f"{reading.robot_port} / {reading.robot_reply or 'Menunggu balasan'}"
    _text(canvas, serial_status, PANEL_RIGHT, 727, color=MUTED, right=True)
    return canvas
