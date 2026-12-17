from dataclasses import replace
from time import perf_counter, sleep

import serial

from floating_hand_gesture.joystick_preview import MAX_PWM, MotionPreview


SEND_INTERVAL = 0.075
MAX_FRAME_AGE = 0.180
ACK_TIMEOUT = 0.300


class RobotLink:
    def __init__(self, connection: serial.Serial, pwm_limit: int, pwm_min: int = 0) -> None:
        self._connection = connection
        self.pwm_limit = pwm_limit
        self._pwm_min = pwm_min
        self.armed = False
        self.reply = ""
        self._buffer = bytearray()
        self._pwm = (0, 0)
        self._last_write = float("-inf")
        self._last_ack = float("-inf")
        self._lock_detail = "Tekan A untuk aktifkan robot"

    @classmethod
    def connect(cls, port: str, pwm_limit: int, *, pwm_min: int = 0) -> "RobotLink":
        if not isinstance(pwm_limit, int) or not 1 <= pwm_limit <= MAX_PWM:
            raise ValueError("PWM_LIMIT harus antara 1 dan 255.")
        if not isinstance(pwm_min, int) or not 0 <= pwm_min <= pwm_limit:
            raise ValueError("PWM_MIN harus antara 0 dan PWM_LIMIT.")

        connection = serial.Serial(port=port, baudrate=115200, timeout=0, write_timeout=0.15)
        link = cls(connection, pwm_limit, pwm_min)
        try:
            deadline = perf_counter() + 4.0
            while perf_counter() < deadline:
                if perf_counter() - link._last_write >= 0.12:
                    link.stop()
                replies = link._read_replies()
                if "ERR PWM setup" in replies:
                    raise RuntimeError("ESP32 melaporkan ERR PWM setup.")
                if "OK STOP" in replies:
                    return link
                sleep(0.02)
            raise RuntimeError(f"{port} belum membalas OK STOP. Periksa sketch ESP32 dan baud 115200.")
        except BaseException:
            link.close()
            raise

    def _read_replies(self) -> list[str]:
        self._buffer.extend(self._connection.read(min(512, self._connection.in_waiting)))
        *lines, pending = self._buffer.split(b"\n")
        self._buffer = pending if len(pending) <= 512 else bytearray()
        replies = []
        for line in lines:
            reply = line.strip().decode("ascii", errors="replace")
            if reply in {"READY", "OK M", "OK STOP", "STOP timeout"} or reply.startswith("ERR "):
                replies.append(reply)
                self.reply = reply
                if reply in {"OK M", "OK STOP"}:
                    self._last_ack = perf_counter()
        return replies

    def _write(self, pwm: tuple[int, int]) -> None:
        payload = b"STOP\n" if pwm == (0, 0) else f"M {pwm[0]} {pwm[1]}\n".encode("ascii")
        if self._connection.write(payload) != len(payload):
            raise serial.SerialTimeoutException("Perintah serial tidak terkirim penuh.")
        self._pwm = pwm
        self._last_write = perf_counter()

    def stop(self) -> None:
        self._write((0, 0))

    def arm(self) -> None:
        self.stop()
        self._last_ack = perf_counter()
        self.armed = True

    def disarm(self, detail: str = "Tekan A untuk aktifkan robot") -> None:
        self.armed = False
        self._lock_detail = detail
        self.stop()

    def apply(self, motion: MotionPreview, captured_at: float) -> MotionPreview:
        replies = self._read_replies()
        now = perf_counter()
        firmware_stopped = any(
            reply in {"READY", "STOP timeout"} or reply.startswith("ERR ") for reply in replies
        )
        if self.armed and firmware_stopped:
            self.disarm("ESP32 berhenti. Tekan A untuk aktifkan.")
        elif self.armed and now - self._last_ack > ACK_TIMEOUT:
            self.disarm("Balasan serial habis waktu. Tekan A.")
        elif self.armed and now - captured_at > MAX_FRAME_AGE:
            self.disarm("Frame terlambat. Tekan A untuk aktifkan.")

        if not self.armed:
            return MotionPreview("TERKUNCI", self._lock_detail)

        peak = max(abs(motion.left_pwm), abs(motion.right_pwm))
        pwm = (0, 0)
        if peak:
            # Scale both sides together to preserve steering while compensating for motor stiction.
            output_peak = self._pwm_min + (self.pwm_limit - self._pwm_min) * peak / MAX_PWM
            gain = output_peak / peak
            pwm = (round(motion.left_pwm * gain), round(motion.right_pwm * gain))
        started_or_stopped = (pwm == (0, 0)) != (self._pwm == (0, 0))
        if started_or_stopped or now - self._last_write >= SEND_INTERVAL:
            self._write(pwm)
        return replace(motion, left_pwm=self._pwm[0], right_pwm=self._pwm[1])

    def close(self) -> None:
        self.armed = False
        try:
            self.stop()
        except serial.SerialException:
            # The sketch watchdog handles the stop if the USB link is gone.
            pass
        finally:
            self._connection.close()
