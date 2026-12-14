// Smart Parking - ESP32 gate indicator (plain ESP32 board)
// Python sends one letter over USB serial:
//   'O' = vehicle ENTRY  -> gate LED ON for 3 seconds (gate open)
//   'C' = vehicle EXIT   -> gate LED short blink
//   'F' = parking FULL   -> red LED ON for 3 seconds

#define GATE_LED 2   // built-in LED on most ESP32 boards
#define FULL_LED 4   // connect an LED + 220 ohm resistor to GPIO 4 and GND

void setup() {
  Serial.begin(115200);
  pinMode(GATE_LED, OUTPUT);
  pinMode(FULL_LED, OUTPUT);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'O') {
      digitalWrite(GATE_LED, HIGH);
      delay(3000);
      digitalWrite(GATE_LED, LOW);
    } else if (c == 'C') {
      digitalWrite(GATE_LED, HIGH);
      delay(500);
      digitalWrite(GATE_LED, LOW);
    } else if (c == 'F') {
      digitalWrite(FULL_LED, HIGH);
      delay(3000);
      digitalWrite(FULL_LED, LOW);
    }
  }
}
