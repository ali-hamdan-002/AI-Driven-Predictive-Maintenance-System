///net///
#include <SoftwareSerial.h>
#include <WiFiEsp.h>
#include <ArduinoJson.h>
SoftwareSerial espSerial(2, 3); // RX, TX to ESP module (adjust pins to your wiring)
#define ESP_BAUD 115200

char ssid[] = "D1";
char pass[] = "123456789qwert";

const char* host = "10.188.204.27";
const uint16_t port = 8000;
const char* path = "/ai/api/routines_from_arduino/";

WiFiEspClient client;

// // Sensor pins
// #define PH_SENSOR_PIN A0
// #define WATER_LEVEL_PIN A1
// #define VOLTAGE_SENSOR_PIN A2
// #define DHT_PIN 4
// #define BUTTON_PIN 5
// #define DHT_TYPE DHT22

// // // Objects initialization

// LiquidCrystal_I2C lcd(0x27, 16, 2); // I2C address may be 0x3F in some cases
// DHT dht(DHT_PIN, DHT_TYPE);
// unsigned long lastSendTime = 0;
// const unsigned long sendInterval = 43200000; // 12 hours in milliseconds

void setup() {
  // dht.begin();
  // lcd.init();
  // lcd.backlight();
  // lcd.clear();
  // lcd.print("Initializing...");
  
  // // Initialize button pin
  // pinMode(BUTTON_PIN, INPUT_PULLUP);
  Serial.begin(115200);
  espSerial.begin(ESP_BAUD);
  WiFi.init(&espSerial);

  if (WiFi.status() == WL_NO_SHIELD) {
    Serial.println("ESP not present");
    while (true);
  }

  Serial.print("Connecting to WiFi ");
  Serial.print(ssid);
  // Try to connect until successful
  while (WiFi.begin(ssid, pass) != WL_CONNECTED) {
    Serial.print(".");
    delay(500);
  }
  Serial.println();
  Serial.print("Connected, IP: ");
  Serial.println(WiFi.localIP());

}

void loop() {
  // // Check if it's time to send data (every 12 hours)
  // if (millis() - lastSendTime >= sendInterval) {
  //   sendSensorData();
  //   lastSendTime = millis();
  // }
  
  // Check if button is pressed
  // if (digitalRead(BUTTON_PIN) == LOW) {
  //   Serial.println("button clicked");
  //   delay(50); 
  //   if (digitalRead(BUTTON_PIN) == LOW) {
  //     showOnLCD();
  //     while (digitalRead(BUTTON_PIN) == LOW); // Wait for button release
  //   }
  // }
  sendSensorData1();
  delay(3000); // Small delay to stabilize loop
}


void sendSensorData1() {
  Serial.println("test send");

  if (client.connect(host, port)) {
    // Build JSON
    StaticJsonDocument<256> doc;
    doc["filter_id"] = "5";
    doc["volt"] = 1.5;
    doc["rotate"] = 2.5;
    doc["pressure"] = 3.5;
    doc["vibration"] = 4.5;
    String body;
    serializeJson(doc, body);

    // Build raw HTTP POST
    String request = String("POST ") + path + " HTTP/1.1\r\n" +
                     "Host: " + host + ":" + String(port) + "\r\n" +
                     "Accept: application/json\r\n" +
                     "Content-Type: application/json\r\n" +
                     "Content-Length: " + String(body.length()) + "\r\n" +
                     "Connection: close\r\n\r\n" +
                     body;

    client.print(request);
    Serial.println("Sent POST:");
    Serial.println(request);

    // read response (simple)
    long timeout = millis() + 5000;
    while (client.connected() && millis() < timeout) {
      while (client.available()) {
        char c = client.read();
        Serial.write(c);
        timeout = millis() + 5000; // extend timeout while data flows
      }
    }

    client.stop();
  } else {
    Serial.println("Connection failed");
  }

}


// void sendSensorData() {
//   // Read all sensors
//   float phValue = readPH();
//   float voltage = readVoltage();
//   float temperature = readTemperature();
//   float humidity = readHumidity();
//   int waterLevel = readWaterLevel();
  
//   // Build JSON payload
//   StaticJsonDocument<200> doc;
//   doc["ph"] = phValue;
//   doc["volt"] = voltage;
//   doc["temperature"] = temperature;
//   doc["humidity"] = humidity;
//   doc["water_level"] = waterLevel;
  
//   String jsonData;
//   serializeJson(doc, jsonData);
  
//   Serial.print("Sending JSON: ");
//   Serial.println(jsonData);
  
//   // Send data to server
//   WiFiEspClient client;
//   if (client.connect(host, port)) {
//     client.print("POST /auth/sensor/ HTTP/1.1\r\n");
//     client.print("Host: "); client.print(host); client.print("\r\n");
//     client.print("Content-Type: application/json\r\n");
//     client.print("Content-Length: "); client.print(jsonData.length()); client.print("\r\n");
//     client.print("Connection: close\r\n\r\n");
//     client.print(jsonData);
    
//     Serial.println("Request sent");
    
//     // Wait for response
//     unsigned long startTime = millis();
//     while (client.connected() && millis() - startTime < 5000) {
//       if (client.available()) {
//         char c = client.read();
//         Serial.write(c);
//       }
//     }
    
//     client.stop();
//     Serial.println("Connection closed");
//   } else {
//     Serial.println("Connection failed");
//   }
// }


// float readPH() {
//   int sensorValue = analogRead(PH_SENSOR_PIN);
//   float voltage = (sensorValue * (5.0 / 1023.0))+3.25;
//   // Calibration needed: pH = a * voltage + b
//   // For now, return raw voltage
//   return voltage;
// }

// int readWaterLevel() {
//   return analogRead(WATER_LEVEL_PIN);
// }

// float readVoltage() {
//   int sensorValue = analogRead(VOLTAGE_SENSOR_PIN);
//   // Assuming voltage divider ratio of 5:1 (25V → 5V)
//   float voltage = sensorValue * (25.0 / 1023.0);
//   return voltage;
// }

// float readTemperature() {
//   return dht.readTemperature();
// }

// float readHumidity() {
//   return dht.readHumidity();
// }

// void showOnLCD() {
//   // Read all sensors
//   float phValue = readPH();
//   float voltage = readVoltage();
//   float temperature = readTemperature();
//   float humidity = readHumidity();
//   int waterLevel = readWaterLevel();
  
//   // Display on LCD
//   lcd.clear();
//   lcd.setCursor(0, 0);
//   lcd.print("pH:");
//   lcd.print(phValue, 1);
//   lcd.print(" V:");
//   lcd.print(voltage, 1);
  
//   lcd.setCursor(0, 1);
//   lcd.print("T:");
//   lcd.print(temperature, 1);
//   lcd.print(" H:");
//   lcd.print(humidity, 0);
//   lcd.print("%");
  
//   // Show water level after 4 seconds
//   delay(4000);
//   lcd.clear();
//   lcd.print("Water Level:");
//   lcd.setCursor(0, 1);
//   lcd.print(waterLevel);
  
//   delay(3000);
//   lcd.clear();
// }