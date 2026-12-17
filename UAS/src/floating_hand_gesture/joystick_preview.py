from dataclasses import dataclass
from math import hypot

from floating_hand_gesture.gesture_model import GesturePrediction


PALM_POINTS = (0, 5, 9, 13, 17)
DEAD_ZONE = 0.12
PALM_RADIUS_SCALE = 1.35
MAX_PWM = 255


@dataclass(frozen=True, slots=True)
class MotionPreview:
    status: str
    detail: str
    left_pwm: int = 0
    right_pwm: int = 0
    anchor: tuple[float, float] | None = None
    center: tuple[float, float] | None = None
    radius_px: float = 0.0

    @property
    def command(self) -> str:
        if self.left_pwm == 0 and self.right_pwm == 0:
            return "STOP"
        return f"M {self.left_pwm} {self.right_pwm}"


class JoystickPreview:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._anchor: tuple[float, float] | None = None
        self._radius_px = 0.0

    def update(
        self,
        prediction: GesturePrediction,
        frame_shape: tuple[int, ...],
        threshold: float,
    ) -> MotionPreview:
        if not prediction.landmarks:
            self.reset()
            return MotionPreview("BERHENTI", "Tangan tidak terdeteksi")
        if prediction.confidence is None:
            self.reset()
            return MotionPreview("BERHENTI", "Landmark tidak valid")
        confirmed_grip = prediction.gesture == "Closed_Fist" and prediction.grip_confirmed
        if prediction.confidence < threshold and not confirmed_grip:
            self.reset()
            return MotionPreview("BERHENTI", "Confidence di bawah ambang")
        if prediction.gesture != "Closed_Fist":
            self.reset()
            if prediction.gesture == "Open_Palm":
                return MotionPreview("BERHENTI", "Telapak terbuka. Joystick dilepas.")
            return MotionPreview("SIAP", "Genggam untuk mengaktifkan joystick")

        points = prediction.landmarks
        height, width = frame_shape[:2]
        center = (
            sum(points[i][0] for i in PALM_POINTS) / len(PALM_POINTS),
            sum(points[i][1] for i in PALM_POINTS) / len(PALM_POINTS),
        )
        if self._anchor is None:
            self._anchor = center
            palm_px = hypot((points[9][0] - points[0][0]) * width, (points[9][1] - points[0][1]) * height)
            self._radius_px = max(20.0, PALM_RADIUS_SCALE * palm_px)

        dx = (center[0] - self._anchor[0]) * width / self._radius_px
        dy = (center[1] - self._anchor[1]) * height / self._radius_px
        distance = hypot(dx, dy)
        left, right = 0, 0
        if distance > DEAD_ZONE:
            power = (min(distance, 1.0) - DEAD_ZONE) / (1.0 - DEAD_ZONE)
            throttle, steering = -dy / distance * power, dx / distance * power
            left_mix, right_mix = throttle + steering, throttle - steering
            limit = max(1.0, abs(left_mix), abs(right_mix))
            left, right = round(MAX_PWM * left_mix / limit), round(MAX_PWM * right_mix / limit)

        detail = "Geser keluar lingkaran kecil" if left == right == 0 else "Tangan melewati zona netral"
        return MotionPreview("AKTIF", detail, left, right, self._anchor, center, self._radius_px)
