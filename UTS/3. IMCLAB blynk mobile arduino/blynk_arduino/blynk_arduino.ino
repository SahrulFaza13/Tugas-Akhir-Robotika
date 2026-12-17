//#define BLYNK_TEMPLATE_ID "TMPL_REPLACE_ME"
#define BLYNK_TEMPLATE_ID ""
//#define BLYNK_TEMPLATE_NAME "iMCLab Motor"
#define BLYNK_TEMPLATE_NAME ""
//#define BLYNK_AUTH_TOKEN "YOUR_DEVICE_AUTH_TOKEN"
#define BLYNK_AUTH_TOKEN ""
#define BLYNK_PRINT Serial

#include <Arduino.h>
#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

const char WIFI_SSID[] = "2.4Ghz SSID";
const char WIFI_PASSWORD[] = "";

const int ledPin = 2;
const int motor1Pin1 = 27;
const int motor1Pin2 = 26;
const int enable1Pin = 12;
const int PWM_FREQ = 30000;
const int PWM_RESOLUTION = 8;
const int PWM_MAX = 255;
const int DEFAULT_DUTY = 200;
const int DUTY_STEP = 10;

int dutyCycle = 0;
bool pwmReady = false;
bool stateDirty = true;
unsigned long lastWifiAttemptMs = 0;
unsigned long lastCloudAttemptMs = 0;
unsigned long lastPublishMs = 0;

void applyMotor(int duty) {
  if (!pwmReady) return;
  dutyCycle = constrain(duty, 0, PWM_MAX);
  digitalWrite(motor1Pin1, dutyCycle > 0 ? HIGH : LOW);
  digitalWrite(motor1Pin2, LOW);
  ledcWrite(enable1Pin, dutyCycle);
  digitalWrite(ledPin, dutyCycle > 0 ? HIGH : LOW);
  stateDirty = true;
  Serial.printf("PWM=%d/255 LED=%s\n", dutyCycle,
                dutyCycle > 0 ? "ON" : "OFF");
}

void stopOnDisconnect() {
  if (dutyCycle > 0) {
    applyMotor(0);
    Serial.println("Motor stopped: WiFi/Blynk connection lost.");
  }
}

void publishState() {
  if (!Blynk.connected()) return;
  Blynk.virtualWrite(V0, dutyCycle);
  Blynk.virtualWrite(V1, dutyCycle > 0 ? 1 : 0);
  Blynk.virtualWrite(V5, dutyCycle);
  Blynk.virtualWrite(V6, dutyCycle > 0 ? 255 : 0);
  lastPublishMs = millis();
  stateDirty = false;
}

bool canDrive() {
  return pwmReady && WiFi.status() == WL_CONNECTED && Blynk.connected();
}

BLYNK_CONNECTED() {
  // Publish zero instead of requesting old server-side control values.
  // Never use syncAll/syncVirtual to restore a previous run command here.
  applyMotor(0);
  Blynk.virtualWrite(V2, 0);
  Blynk.virtualWrite(V3, 0);
  Blynk.virtualWrite(V4, 0);
  publishState();
  Serial.println("Blynk connected. Motor stopped; choose a speed in the app.");
}

BLYNK_WRITE(V0) {
  if (canDrive()) applyMotor(param.asInt());
}

BLYNK_WRITE(V1) {
  if (!canDrive()) return;
  if (param.asInt() == 1) {
    applyMotor(dutyCycle > 0 ? dutyCycle : DEFAULT_DUTY);
  } else {
    applyMotor(0);
  }
}

BLYNK_WRITE(V2) {
  if (canDrive() && param.asInt() == 1) applyMotor(dutyCycle + DUTY_STEP);
}

BLYNK_WRITE(V3) {
  if (canDrive() && param.asInt() == 1) applyMotor(dutyCycle - DUTY_STEP);
}

BLYNK_WRITE(V4) {
  if (pwmReady && param.asInt() == 1) applyMotor(0);
}

void setup() {
  Serial.begin(115200);
  digitalWrite(enable1Pin, LOW);
  pinMode(enable1Pin, OUTPUT);
  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(ledPin, OUTPUT);
  digitalWrite(motor1Pin1, LOW);
  digitalWrite(motor1Pin2, LOW);
  digitalWrite(ledPin, LOW);

  pwmReady = ledcAttach(enable1Pin, PWM_FREQ, PWM_RESOLUTION);
  if (!pwmReady) {
    Serial.println("ERR PWM_SETUP: check ESP32 board/core selection.");
    return;
  }
  applyMotor(0);

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastWifiAttemptMs = millis();
  Blynk.config(BLYNK_AUTH_TOKEN);
  Serial.println("Connecting to WiFi and Blynk; motor stays stopped.");
}

void loop() {
  if (!pwmReady) return;
  unsigned long now = millis();

  if (WiFi.status() != WL_CONNECTED) {
    stopOnDisconnect();
    if (Blynk.connected()) Blynk.disconnect();
    if (now - lastWifiAttemptMs >= 10000) {
      lastWifiAttemptMs = now;
      WiFi.reconnect();
    }
    return;
  }

  if (!Blynk.connected()) {
    stopOnDisconnect();
    if (now - lastCloudAttemptMs >= 5000) {
      lastCloudAttemptMs = now;
      Blynk.connect(1000);
    }
    return;
  }

  Blynk.run();
  if (!canDrive()) {
    stopOnDisconnect();
    return;
  }

  // At most one state batch per second; never flood writes in a tight loop.
  if (stateDirty && now - lastPublishMs >= 1000) publishState();
}
