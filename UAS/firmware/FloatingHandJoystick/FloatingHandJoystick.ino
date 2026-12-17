#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

constexpr uint32_t kBaudRate = 115200;
constexpr uint32_t kPwmFrequency = 30000;
constexpr uint8_t kPwmResolution = 8;
constexpr int kMaxPwm = (1 << kPwmResolution) - 1;
constexpr uint32_t kCommandTimeoutMs = 400;
constexpr uint8_t kBytesPerLoop = 32;

struct Motor {
  uint8_t forwardPin;
  uint8_t reversePin;
  uint8_t enablePin;
  int pwm = 0;

  bool begin() const {
    pinMode(enablePin, OUTPUT);
    digitalWrite(enablePin, LOW);
    pinMode(forwardPin, OUTPUT);
    pinMode(reversePin, OUTPUT);
    digitalWrite(forwardPin, LOW);
    digitalWrite(reversePin, LOW);
    return ledcAttach(enablePin, kPwmFrequency, kPwmResolution);
  }

  void write(int nextPwm) {
    if (nextPwm == pwm) {
      return;
    }

    const bool reversing = pwm * nextPwm < 0;
    if (nextPwm == 0 || reversing) {
      ledcWrite(enablePin, 0);
    }
    if (reversing) {
      // Allow the zero duty to take effect before changing direction.
      delayMicroseconds(100);
    }

    digitalWrite(forwardPin, nextPwm > 0 ? HIGH : LOW);
    digitalWrite(reversePin, nextPwm < 0 ? HIGH : LOW);
    if (nextPwm != 0) {
      ledcWrite(enablePin, abs(nextPwm));
    }
    pwm = nextPwm;
  }
};

// Pin order is IN1, IN2, EN. Matches the previous ESP32 robot wiring.
Motor leftMotor{22, 23, 21};
Motor rightMotor{17, 18, 16};

bool motorsReady = false;
uint32_t lastDriveAt = 0;
uint32_t lineStartedAt = 0;
char line[24];
size_t lineLength = 0;
bool discardLine = false;

void stopMotors() {
  leftMotor.write(0);
  rightMotor.write(0);
}

bool readPwm(const char *&cursor, int &pwm) {
  const char firstDigit = cursor[*cursor == '-' ? 1 : 0];
  if (firstDigit < '0' || firstDigit > '9') {
    return false;
  }

  char *end;
  const long value = strtol(cursor, &end, 10);
  if (value < -kMaxPwm || value > kMaxPwm) {
    return false;
  }
  cursor = end;
  pwm = static_cast<int>(value);
  return true;
}

void rejectLine(const char *message) {
  stopMotors();
  Serial.println(message);
}

// USB serial at 115200, LF or CRLF. Send M <left> <right> every 50–100 ms
// while driving. Signed PWM is -255..255. Send STOP for immediate zero PWM.
void handleLine() {
  if (strcmp(line, "STOP") == 0) {
    stopMotors();
    Serial.println("OK STOP");
    return;
  }

  if (strncmp(line, "M ", 2) != 0) {
    rejectLine("ERR command");
    return;
  }

  const char *cursor = line + 2;
  int leftPwm;
  int rightPwm;
  if (!readPwm(cursor, leftPwm) || *cursor != ' ' ||
      !readPwm(++cursor, rightPwm) || *cursor != '\0') {
    rejectLine("ERR PWM");
    return;
  }
  if (!motorsReady) {
    rejectLine("ERR PWM setup");
    return;
  }

  leftMotor.write(leftPwm);
  rightMotor.write(rightPwm);
  lastDriveAt = millis();
  Serial.println("OK M");
}

void readSerialByte(char byte) {
  if (byte == '\n') {
    if (!discardLine && lineLength > 0) {
      if (line[lineLength - 1] == '\r') {
        --lineLength;
      }
      if (lineLength > 0) {
        line[lineLength] = '\0';
        handleLine();
      }
    }
    lineLength = 0;
    discardLine = false;
    return;
  }
  if (discardLine) {
    return;
  }
  if (byte == '\0' || lineLength >= sizeof(line) - 1) {
    lineLength = 0;
    discardLine = true;
    rejectLine("ERR frame");
    return;
  }
  if (lineLength == 0) {
    lineStartedAt = millis();
  }
  line[lineLength++] = byte;
}

void setup() {
  const bool leftReady = leftMotor.begin();
  const bool rightReady = rightMotor.begin();
  motorsReady = leftReady && rightReady;
  Serial.begin(kBaudRate);
  Serial.println(motorsReady ? "READY" : "ERR PWM setup");
}

void loop() {
  const uint32_t now = millis();
  if ((leftMotor.pwm != 0 || rightMotor.pwm != 0) &&
      now - lastDriveAt >= kCommandTimeoutMs) {
    stopMotors();
    Serial.println("STOP timeout");
  }
  if (lineLength > 0 && now - lineStartedAt >= kCommandTimeoutMs) {
    lineLength = 0;
    discardLine = true;
    rejectLine("ERR frame timeout");
  }
  for (uint8_t count = 0; count < kBytesPerLoop && Serial.available() > 0; ++count) {
    readSerialByte(static_cast<char>(Serial.read()));
  }
}
