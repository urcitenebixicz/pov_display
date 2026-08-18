#include <Adafruit_NeoPixel.h>

#define NUM_LEDS 14
#define DATA_PIN 13
// HALL_PIN odstranen - senzor neni potreba pri konstantni rychlosti

#ifndef RGBPIXEL_DEFINED
#define RGBPIXEL_DEFINED
struct RGBPixel {
  uint8_t r;
  uint8_t g;
  uint8_t b;
};
#endif

// Serial-only firmware: image data is loaded over Serial, not from image_data.h.
// Jas podle pozice: 1/13, 3/13, ..., 13/13
float brightness[7] = {1.0/13, 3.0/13, 5.0/13, 7.0/13, 9.0/13, 11.0/13, 13.0/13};

// Uhlova rychlost: 31*pi rad/s
const float omega = 5.0 * PI;

// Pocet uhlu pro obraz (menší pro úsporu paměti)
const int ANGLES = 30;
const int FRAME_BYTES = ANGLES * NUM_LEDS * 3;
const uint32_t IMAGE_MAGIC = 0x4D564F50UL; // little-endian value of bytes "POVM" as read from Serial

// Obraz v RAM; data se načtou z image_data.h nebo přes Serial
RGBPixel image[ANGLES][14];

bool readFrameFromSerial() {
  while (Serial.available() > 0) {
    if (Serial.peek() != 0x50) { // 'P' in "POVM"; discard stale garbage bytes until magic start
      Serial.read();
      continue;
    }

    if (Serial.available() < 8) {
      return false;
    }

    uint32_t magic = 0;
    magic |= (uint32_t)Serial.read();
    magic |= ((uint32_t)Serial.read()) << 8;
    magic |= ((uint32_t)Serial.read()) << 16;
    magic |= ((uint32_t)Serial.read()) << 24;

    if (magic != IMAGE_MAGIC) {
      // Keep scanning for the next valid header in the stream.
      Serial.print("Invalid serial header: 0x");
      Serial.println(magic, HEX);
      continue;
    }

    uint32_t incomingLength = 0;
    incomingLength |= (uint32_t)Serial.read();
    incomingLength |= ((uint32_t)Serial.read()) << 8;
    incomingLength |= ((uint32_t)Serial.read()) << 16;
    incomingLength |= ((uint32_t)Serial.read()) << 24;

    if (incomingLength != FRAME_BYTES) {
      Serial.print("Unexpected frame length: ");
      Serial.print(incomingLength);
      Serial.print(" bytes (expected ");
      Serial.print(FRAME_BYTES);
      Serial.println(")");
      return false;
    }

    if (Serial.available() < FRAME_BYTES) {
      return false;
    }

    int receivedBytes = 0;
    for (int a = 0; a < ANGLES; a++) {
      for (int l = 0; l < NUM_LEDS; l++) {
        image[a][l].r = Serial.read();
        image[a][l].g = Serial.read();
        image[a][l].b = Serial.read();
        receivedBytes += 3;
      }
    }

    Serial.print("Image updated. Received bytes: ");
    Serial.println(receivedBytes);
    Serial.print("Sample pixel [0][0]: R=");
    Serial.print(image[0][0].r);
    Serial.print(" G=");
    Serial.print(image[0][0].g);
    Serial.print(" B=");
    Serial.println(image[0][0].b);
    return true;
  }

  return false;
}

// Zmeneno: zruseny volatile promenne pro senzor
unsigned long startTime = 0;

Adafruit_NeoPixel strip(NUM_LEDS, DATA_PIN,NEO_GRB + NEO_KHZ800);



void setup() {
  //FastLED.addLeds<WS2812B, DATA_PIN, GRB>(leds, NUM_LEDS);

  //FastLED.addLeds<SK6812, DATA_PIN, GRB>(leds, NUM_LEDS).setRgbw(RgbwDefault());
  //FastLED.setBrightness(128);
  delay(2000);
  // Zruseno: pinMode a attachInterrupt pro HALL_PIN
  Serial.begin(9600);

  startTime = millis(); // Zacatek casovani

  // Serial-only mode: pri startu je obraz cerny, dokud neprijde validni frame pres Serial.
  for (int a = 0; a < ANGLES; a++) {
    for (int l = 0; l < NUM_LEDS; l++) {
      image[a][l].r = 0;
      image[a][l].g = 0;
      image[a][l].b = 0;
    }
  }

  strip.begin();
  strip.show();
  Serial.println("POV Display ready (serial-only mode). Send image data over Serial to update.");
}

void loop() {
  // Kontrola Serial pro novy obraz
  if (readFrameFromSerial()) {
    // data byla uspesne nacitana
  } else if (Serial.available() > 0) {
    Serial.print("Waiting for full image: available bytes = ");
    Serial.println(Serial.available());
  }

  // Zmeneno: vypocet uhlu na zaklade casu od startu, bez senzoru
  unsigned long currentTime = millis();
  float timeElapsed = (currentTime - startTime) / 1000.0; // cas v sekundach
  float currentAngleRad = fmod(timeElapsed * omega, 2 * PI);
  int currentAngle = (int)(currentAngleRad * ANGLES / (2 * PI)) % ANGLES;

  for(int i = 0; i < NUM_LEDS; i++) {
    uint8_t r = (uint8_t)(image[currentAngle][i].r * brightness[i % 7]);
    uint8_t g = (uint8_t)(image[currentAngle][i].g * brightness[i % 7]);
    uint8_t b = (uint8_t)(image[currentAngle][i].b * brightness[i % 7]);
    strip.setPixelColor(i, r, g, b);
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

