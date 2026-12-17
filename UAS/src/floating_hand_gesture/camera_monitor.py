import argparse
from collections import deque
from dataclasses import replace
from math import isfinite
from pathlib import Path
from time import perf_counter

import cv2
import joblib
import numpy as np

from floating_hand_gesture.gesture_model import (
    GesturePrediction,
    create_recognizer,
    has_curled_fingers,
    landmark_features,
    predict_rgb,
)
from floating_hand_gesture.joystick_preview import MAX_PWM, JoystickPreview, MotionPreview
from floating_hand_gesture.monitor_ui import HEIGHT, WIDTH, WINDOW_NAME, MonitorReading, render_monitor
from floating_hand_gesture.robot_link import RobotLink


MODELS = Path(__file__).resolve().parents[2] / "models"
ROBOT_MIN_CONFIDENCE = 0.80
DEFAULT_ROBOT_PWM_MIN = 55
MIN_FIST_SCORE_WITH_CURLED_FINGERS = 0.25
MAX_TRACKING_GAP_MS = 250


def resolve_threshold(calibrated: float, override: float | None, *, robot: bool) -> float:
    if override is not None:
        return override
    return max(calibrated, ROBOT_MIN_CONFIDENCE) if robot else calibrated


def predict_frame(
    recognizer, classifier, frame: np.ndarray, timestamp_ms: int, *, threshold: float = ROBOT_MIN_CONFIDENCE
) -> GesturePrediction:
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    detection = predict_rgb(recognizer, rgb, timestamp_ms=timestamp_ms)
    if not detection.landmarks:
        return detection

    features = landmark_features(detection.landmarks, rgb.shape)
    if features is None:
        return replace(detection, gesture="INVALID_LANDMARKS", confidence=None)

    probabilities = classifier.predict_proba(features.reshape(1, -1))[0]
    index = int(np.argmax(probabilities))
    gesture = str(classifier.classes_[index])
    confidence = float(probabilities[index])
    grip_confirmed = False
    if gesture != "Closed_Fist" or confidence < threshold:
        fist_score = float(probabilities[list(classifier.classes_).index("Closed_Fist")])
        if fist_score >= MIN_FIST_SCORE_WITH_CURLED_FINGERS and has_curled_fingers(detection.world_landmarks):
            gesture, confidence = "Closed_Fist", fist_score
            grip_confirmed = True
    return replace(detection, gesture=gesture, confidence=confidence, grip_confirmed=grip_confirmed)


def _window_open() -> bool:
    try:
        return cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) >= 1
    except cv2.error:
        return False


def run_monitor(
    source: int | str,
    threshold_override: float | None,
    *,
    robot_port: str | None = None,
    pwm_limit: int = 90,
    pwm_min: int | None = None,
) -> None:
    camera = isinstance(source, int)
    if robot_port is not None and not camera:
        raise ValueError("Mode robot memerlukan kamera langsung. Gunakan simulasi untuk replay video.")
    if not camera and not Path(source).is_file():
        raise FileNotFoundError(f"Video tidak ditemukan: {source}")

    artifact = MODELS / "landmark_mlp.joblib"
    if not artifact.is_file():
        raise FileNotFoundError(f"Model tidak ditemukan di {artifact}. Jalankan model_train.ipynb.")

    model = joblib.load(artifact)
    threshold = resolve_threshold(float(model["threshold"]), threshold_override, robot=robot_port is not None)
    classifier = model["classifier"]
    model_path = MODELS / model["model_asset"]
    source_label = f"Kamera {source}" if camera else f"Replay: {Path(source).name[:65]}"
    display_limit = pwm_limit if robot_port is not None else MAX_PWM
    capture = cv2.VideoCapture(source)
    window_created = False
    robot = None

    try:
        if not capture.isOpened():
            raise RuntimeError(f"{source_label} tidak bisa dibuka. Periksa indeks kamera atau path video.")

        source_fps = capture.get(cv2.CAP_PROP_FPS)
        playback_ms = 1000 / source_fps if 0 < source_fps < 300 else 1000 / 30
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
        window_created = True
        cv2.resizeWindow(WINDOW_NAME, WIDTH, HEIGHT)
        loading_detail = "Memeriksa balasan ESP32" if robot_port else "Memuat model kamera"
        loading = MonitorReading(
            GesturePrediction("NO_HAND", None, ()), MotionPreview("BERHENTI", loading_detail),
            threshold, source_label, None, None, robot_port=robot_port, pwm_limit=display_limit,
        )
        cv2.imshow(WINDOW_NAME, render_monitor(None, loading))
        if (cv2.waitKey(1) & 0xFF) in (27, ord("q"), ord("Q")):
            return
        if robot_port is not None:
            start_pwm = min(DEFAULT_ROBOT_PWM_MIN, pwm_limit) if pwm_min is None else pwm_min
            robot = RobotLink.connect(robot_port, pwm_limit, pwm_min=start_pwm)

        preview = JoystickPreview()
        frame_times: deque[float] = deque(maxlen=16)
        frame_index = 0
        timestamp_ms = -1
        with create_recognizer(model_path, video=True) as recognizer:
            start = perf_counter()
            while _window_open():
                frame_started = perf_counter()
                ok, frame = capture.read()
                if not ok:
                    if camera or frame_index == 0:
                        raise RuntimeError(f"{source_label} terbuka, tetapi frame tidak bisa dibaca.")
                    break

                captured_at = perf_counter()
                nominal_ms = (captured_at - start) * 1000 if camera else frame_index * playback_ms
                next_ms = max(timestamp_ms + 1, round(nominal_ms))
                if timestamp_ms >= 0 and next_ms - timestamp_ms > MAX_TRACKING_GAP_MS:
                    preview.reset()
                timestamp_ms = next_ms
                frame_index += 1

                prediction = predict_frame(recognizer, classifier, frame, timestamp_ms, threshold=threshold)
                inference_ms = (perf_counter() - captured_at) * 1000
                if camera:
                    # Mirror the controls and display while keeping the MLP input unmirrored.
                    frame = cv2.flip(frame, 1)
                    points = tuple((1.0 - x, y, z) for x, y, z in prediction.landmarks)
                    prediction = replace(prediction, landmarks=points)

                motion = preview.update(prediction, frame.shape, threshold)
                if robot is not None:
                    motion = robot.apply(motion, captured_at)
                frame_times.append(perf_counter())
                elapsed = frame_times[-1] - frame_times[0]
                fps = (len(frame_times) - 1) / elapsed if elapsed > 0 else None
                reading = MonitorReading(
                    prediction, motion, threshold, source_label, fps, inference_ms,
                    robot_port=robot_port,
                    robot_reply=robot.reply if robot else "",
                    robot_armed=robot.armed if robot else False,
                    pwm_limit=display_limit,
                )
                cv2.imshow(WINDOW_NAME, render_monitor(frame, reading))

                delay = 1 if camera else max(1, round(playback_ms - (perf_counter() - frame_started) * 1000))
                key = cv2.waitKey(delay) & 0xFF
                if key in (27, ord("q"), ord("Q")):
                    break
                if key in (ord("r"), ord("R")):
                    preview.reset()
                    if robot is not None:
                        robot.stop()
                if robot is not None:
                    if key in (ord("a"), ord("A")) and not robot.armed:
                        preview.reset()
                        robot.arm()
                    elif key == ord(" "):
                        preview.reset()
                        robot.disarm()
    finally:
        try:
            if robot is not None:
                robot.close()
        finally:
            capture.release()
            if window_created:
                cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview skeleton kamera dan PWM simulasi robot.")
    parser.add_argument("--source", default="0", help="Indeks kamera atau path video, default 0.")
    parser.add_argument("--min-confidence", type=float, help="Ambang 0 sampai 1. Default dari model.")
    args = parser.parse_args()
    threshold = args.min_confidence
    if threshold is not None and (not isfinite(threshold) or not 0 <= threshold <= 1):
        parser.error("--min-confidence harus antara 0 dan 1.")

    source = int(args.source) if args.source.isdecimal() else args.source
    try:
        run_monitor(source, threshold)
    except (OSError, RuntimeError, cv2.error) as exc:
        parser.exit(1, f"Monitor: {exc}\n")
