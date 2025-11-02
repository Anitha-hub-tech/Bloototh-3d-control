#include <SoftwareSerial.h>

// Pin configuration
const int joyXPin = A0;
const int joyYPin = A1;
const int buttonPin = 2;

// HC-05 Bluetooth module pins
const int BT_TX = 10;   // HC-05 TX → Arduino pin 10
const int BT_RX = 11;   // HC-05 RX → Arduino pin 11 (via voltage divider)
SoftwareSerial BTSerial(BT_TX, BT_RX);

// Timing variables
unsigned long lastDataTime = 0;
unsigned long lastKeepAliveTime = 0;

// Transmission intervals
const unsigned long dataInterval = 100;       // milliseconds
const unsigned long keepAliveInterval = 2000; // milliseconds

void setup() {
  Serial.begin(9600);    // For debugging via USB serial monitor
  BTSerial.begin(9600);  // HC-05 default baud rate
  pinMode(buttonPin, INPUT_PULLUP);

  Serial.println("Bluetooth joystick controller initialized.");
}

void loop() {
  unsigned long currentTime = millis();

  // Send joystick data at fixed intervals
  if (currentTime - lastDataTime >= dataInterval) {
    lastDataTime = currentTime;

    int joyX = analogRead(joyXPin);
    int joyY = analogRead(joyYPin);
    int buttonState = digitalRead(buttonPin);

    // Format: X,Y,Button
    String data = String(joyX) + "," + String(joyY) + "," + String(buttonState) + "\n";

    BTSerial.print(data);   // Transmit to HC-05
    Serial.print(data);     // Output to Serial Monitor for verification
  }

  // Send keep-alive message periodically
  if (currentTime - lastKeepAliveTime >= keepAliveInterval) {
    lastKeepAliveTime = currentTime;
    BTSerial.println("ping");
  }
}
