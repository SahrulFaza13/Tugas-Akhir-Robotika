

#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoOTA.h>

const char AP_SSID[] = "iMCLab-OTA";
const char AP_PASSWORD[] = "imclab123";  // Demo WiFi password; choose your own (8-63 characters).
const char OTA_PASSWORD[] = "OTA-26";
const char OTA_HOSTNAME[] = "imclab-ota";

// Change only this setting between the LED OFF and LED ON OTA test uploads.
const bool LED_ON = false;
const int LED_PIN = 2;

const int MOTOR_IN1 = 27;
const int MOTOR_IN2 = 26;
const int MOTOR_ENABLE = 12;

bool otaStarted = false;
unsigned long lastProgressMs = 0;

void setup() {
  // Disable motor drive before starting the LED/OTA experiment.
  digitalWrite(MOTOR_ENABLE, LOW);
  pinMode(MOTOR_ENABLE, OUTPUT);
  pinMode(MOTOR_IN1, OUTPUT);
  pinMode(MOTOR_IN2, OUTPUT);
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, LOW);

  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LED_ON ? HIGH : LOW);
  Serial.begin(115200);
  Serial.printf("Firmware running: LED %s\n", LED_ON ? "ON" : "OFF");

  ArduinoOTA.setHostname(OTA_HOSTNAME);
  ArduinoOTA.setPort(3232);
  ArduinoOTA.setPassword(OTA_PASSWORD);

  ArduinoOTA.onStart([]() {
    lastProgressMs = 0;
    Serial.println("OTA update started.");
  });
  ArduinoOTA.onEnd([]() {
    Serial.println("\nOTA update complete. Rebooting into the new sketch.");
  });
  ArduinoOTA.onProgress([](unsigned int progress, unsigned int total) {
    unsigned int percent = total ? (progress * 100ULL) / total : 0;
    unsigned long now = millis();
    if (percent == 100 || now - lastProgressMs >= 500) {
      lastProgressMs = now;
      Serial.printf("OTA progress: %u%%\n", percent);
    }
  });
  ArduinoOTA.onError([](ota_error_t error) {
    Serial.printf("OTA error %u: ", (unsigned int)error);
    if (error == OTA_AUTH_ERROR) Serial.println("authentication failed");
    else if (error == OTA_BEGIN_ERROR) Serial.println("update could not start; check OTA partition");
    else if (error == OTA_CONNECT_ERROR) Serial.println("upload connection failed");
    else if (error == OTA_RECEIVE_ERROR) Serial.println("upload receive failed");
    else if (error == OTA_END_ERROR) Serial.println("update finalization failed");
  });

  // AP mode broadcasts a network; it does not join the home router.
  WiFi.mode(WIFI_AP);
  IPAddress address(192, 168, 4, 1);
  IPAddress subnet(255, 255, 255, 0);
  if (!WiFi.softAPConfig(address, address, subnet) ||
      !WiFi.softAP(AP_SSID, AP_PASSWORD)) {
    Serial.println("ERR: access point failed to start. Check AP_PASSWORD (8-63 characters).");
    return;
  }

  ArduinoOTA.begin();
  otaStarted = true;
  Serial.print("Connect your laptop WiFi to: ");
  Serial.println(AP_SSID);
  Serial.print("ESP32 access point IP: ");
  Serial.println(WiFi.softAPIP());
  Serial.printf("OTA ready. Arduino IDE network port: %s\n", OTA_HOSTNAME);
}

void loop() {
  // WL_CONNECTED describes station mode, so it must not gate AP-mode OTA.
  if (otaStarted) ArduinoOTA.handle();
  delay(2);
}
