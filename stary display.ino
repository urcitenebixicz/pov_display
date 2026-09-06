#include <APA102.h>
#include <ESP32Servo.h>

Servo ESC; // motor control

const uint8_t dataPin = 13; // LED strip pins
const uint8_t clockPin = 12;

APA102<dataPin, clockPin> ledStrip; // object for writing to the LED strip
const uint16_t ledCount = 21; // LEDs to control
rgb_color colors[ledCount]; // buffer for holding the colors (3 bytes per color).
const uint8_t brightness = 1; // LED brightness

const int ANGLES = 30; // LED updates per revolve
unsigned long startTime = 0;
unsigned long currentTime = 0;

int revolves_ps; // revolves per second, to be measured
int hall_sensor_timeout_ms; // hall sensor timeout, to be calculated from rps

int measure_revolves_ps(uint8_t hall_sensor_pin){
  // measure revolves per second from Hall sensor input
  unsigned long startTime, endTime;
  bool hallState = true;

  //wait for the first impulse to start measuring
  while(hallState){
    hallState = digitalRead(hall_sensor_pin);
    delay(1);
  }
  while(!hallState){
    hallState = digitalRead(hall_sensor_pin);
    delay(1);
  }
  Serial.println("Measuring initiated");

  startTime = millis();
  for(uint16_t i=0; i<100; i++){
    while(hallState){
      hallState = digitalRead(hall_sensor_pin);
      delay(1);
    }
    while(!hallState){
      hallState = digitalRead(hall_sensor_pin);
      delay(1);
    }
    Serial.println(i);
  }
  endTime = millis();
  Serial.print("Elapsed time (ms):");
  Serial.println(endTime-startTime);
  unsigned long rps = 100000/(endTime-startTime);
  Serial.print("rps: ");
  Serial.println(rps);
  return int(rps);
}

void setup() {
  Serial.begin(9600);
  pinMode(2, INPUT); // Hall sensor

  // turn all LEDs off
  for(uint16_t i=0; i<ledCount; i++){
    colors[i] = rgb_color(0,0,0);
  }
  ledStrip.write(colors, ledCount, brightness);

  // attach the motor and slowly ramp up the speed
  ESC.attach(27);
  for(uint8_t i=100; i<106; i++){
    ESC.write(i);
    delay(1000);
  }
  delay(1000);

  revolves_ps = measure_revolves_ps(2); // measure rps
  hall_sensor_timeout_ms = 250/revolves_ps;
}

void loop() {
  // on Hall sensor impulse reset the timer
  bool hallState = digitalRead(2);
  if(!hallState && (currentTime - startTime) > hall_sensor_timeout_ms){
    startTime = millis();
  }

  // count current angle from elapsed time
  currentTime = millis();
  int currentAngle = int(currentTime - startTime) * revolves_ps * ANGLES / 1000;

  // update LEDs
  // hardcoded simple line for now, to be replaced later
  if(currentAngle == 0){
    for(uint16_t i=0; i<ledCount; i++){
      colors[i] = rgb_color(255,0,0);
    }
  }
  else if(currentAngle == 10){
    for(uint16_t i=0; i<ledCount; i++){
      colors[i] = rgb_color(0,255,0);
    }
  }
  else if(currentAngle == 20){
    for(uint16_t i=0; i<ledCount; i++){
      colors[i] = rgb_color(0,0,255);
    }
  }
  else{
    for(uint16_t i=0; i<ledCount; i++){
      colors[i] = rgb_color(0,0,0);
    }
  }
  ledStrip.write(colors, ledCount, brightness);

  delayMicroseconds(100);
}
