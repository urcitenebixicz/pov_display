#include <FastLED.h>
#include <Adafruit_NeoPixel.h>

#define NUM_LEDS 14
#define DATA_PIN 3
// HALL_PIN odstranen - senzor neni potreba pri konstantni rychlosti

// Jas podle pozice: 1/13, 3/13, ..., 13/13
float brightness[7] = {1.0/13, 3.0/13, 5.0/13, 7.0/13, 9.0/13, 11.0/13, 13.0/13};

// Uhlova rychlost: 31*pi rad/s
const float omega = 31.0 * PI;

// Pocet uhlu pro obraz (menší pro úsporu paměti)
const int ANGLES = 30;

// Obraz v RAM (načte se přes Serial nebo hardcoded)
CRGB image[ANGLES][14];

// Zmeneno: zruseny volatile promenne pro senzor
unsigned long startTime = 0;

Adafruit_NeoPixel strip(NUM_LEDS, DATA_PIN, NEO_RGBW + NEO_KHZ400);



void setup() {
  //FastLED.addLeds<WS2812B, DATA_PIN, GRB>(leds, NUM_LEDS);

  //FastLED.addLeds<SK6812, DATA_PIN, GRB>(leds, NUM_LEDS).setRgbw(RgbwDefault());
  //FastLED.setBrightness(128);
  delay(2000);
  // Zruseno: pinMode a attachInterrupt pro HALL_PIN
  Serial.begin(9600);

  startTime = millis(); // Zacatek casovani

  // Hardcoded jednoduchy obraz - barevny kruh
  /*
  for(int a = 0; a < ANGLES; a++) {
    for(int l = 0; l < 14; l++) {
      uint8_t r = (a * 255 / ANGLES);
      uint8_t g = (l * 36); // 255/7 ≈36
      uint8_t b = 255 - r;
      image[a][l] = CRGB(r, g, b);
    }
  }
  */
  // Hardcoded jednoduchy obraz - barevny kruh

  for(int a = 0; a < ANGLES; a++) {
    for(int l = 0; l < 14; l++) {
      uint8_t r;
      uint8_t g;
      uint8_t b;
      if (l==0) {
        if (a<5) {
          r = 0;
          g = 255;
          b = 0;
        } else {
          r = 255;
          g = 0;
          b = 0;
        }
      } else {
        r = 255;
        g = 0;
        b = 0;
      }
      image[a][l] = CRGB(r, g, b);
    }
  }


  strip.begin();
  strip.show();
  Serial.println("POV Display ready (no sensor version). Send image data over Serial to update.");
}

void loop() {
  // Kontrola Serial pro novy obraz
  if(Serial.available()) {
    // Nacitat data: ocekava ANGLES * 14 * 3 bajty (r,g,b)
    for(int a = 0; a < ANGLES; a++) {
      for(int l = 0; l < 14; l++) {
        while(!Serial.available());
        image[a][l].r = Serial.read();
        while(!Serial.available());
        image[a][l].g = Serial.read();
        while(!Serial.available());
        image[a][l].b = Serial.read();
      }
    }
    Serial.println("Image updated.");
  }

  // Zmeneno: vypocet uhlu na zaklade casu od startu, bez senzoru
  unsigned long currentTime = millis();
  float timeElapsed = (currentTime - startTime) / 1000.0; // cas v sekundach
  float currentAngleRad = fmod(timeElapsed * omega, 2 * PI);
  int currentAngle = (int)(currentAngleRad * ANGLES / (2 * PI)) % ANGLES;

  for(int i = 0; i < NUM_LEDS; i++) {
    strip.setPixelColor(i,
                        (uint8_t)(image[currentAngle][i].g * brightness[i % 7]),
                        (uint8_t)(image[currentAngle][i].r * brightness[i % 7]),
                        (uint8_t)(image[currentAngle][i].b * brightness[i % 7]),
                        (uint8_t)(50 * brightness[i % 7]));
  }
  strip.show();

  /*
  // Zobraz obraz pro aktualni uhel
  for(int i = 0; i < NUM_LEDS; i++) {
    leds[i] = image[currentAngle][i];
    leds[i].r = (uint8_t)(leds[i].r * brightness[i % 7]);
    leds[i].g = (uint8_t)(leds[i].g * brightness[i % 7]);
    leds[i].b = (uint8_t)(leds[i].b * brightness[i % 7]);
  }

  FastLED.show();
  */
  delayMicroseconds(100); // Kratke zpozdeni pro stabilnost
}

