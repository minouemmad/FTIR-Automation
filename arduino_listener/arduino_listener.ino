void setup() {
  Serial.begin(9600);
  Serial.println("READY");
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    Serial.print("ECHO: ");
    Serial.println(c);
  }
}