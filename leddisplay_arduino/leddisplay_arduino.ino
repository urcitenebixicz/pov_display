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

// Obraz v RAM; data se načtou přes Serial
RGBPixel image[ANGLES][NUM_LEDS];
RGBPixel lastDisplayed[NUM_LEDS];

bool readFrameFromSerial() {
  static uint8_t header[8];
  static uint8_t headerBytes = 0;
  static uint16_t payloadBytes = 0;
  static bool receivingPayload = false;
  uint8_t *pixelData = reinterpret_cast<uint8_t *>(image);

  if (receivingPayload) {
    while (Serial.available() > 0 && payloadBytes < FRAME_BYTES) {
      pixelData[payloadBytes++] = (uint8_t)Serial.read();
    }
    if (payloadBytes < FRAME_BYTES) {
      return false;
    }
    Serial.print("Image updated. Received bytes: ");
    Serial.println(payloadBytes);
    Serial.print("Sample pixel [0][0]: R=");
    Serial.print(image[0][0].r);
    Serial.print(" G=");
    Serial.print(image[0][0].g);
    Serial.print(" B=");
    Serial.println(image[0][0].b);
    payloadBytes = 0;
    receivingPayload = false;
    return true;
  }

  while (Serial.available() > 0) {
    uint8_t value = (uint8_t)Serial.read();

    if (headerBytes == 0 && value != 'P') {
      continue;
    }

    header[headerBytes++] = value;
    if (headerBytes < sizeof(header)) {
      continue;
    }

    uint32_t magic = (uint32_t)header[0]
      | ((uint32_t)header[1] << 8)
      | ((uint32_t)header[2] << 16)
      | ((uint32_t)header[3] << 24);
    uint32_t incomingLength = (uint32_t)header[4]
      | ((uint32_t)header[5] << 8)
      | ((uint32_t)header[6] << 16)
      | ((uint32_t)header[7] << 24);

    headerBytes = 0;
    if (magic != IMAGE_MAGIC || incomingLength != FRAME_BYTES) {
      Serial.println("Invalid serial frame header");
      continue;
    }

    payloadBytes = 0;
    receivingPayload = true;
    while (Serial.available() > 0 && payloadBytes < FRAME_BYTES) {
      pixelData[payloadBytes++] = (uint8_t)Serial.read();
    }

    if (payloadBytes == FRAME_BYTES) {
      Serial.print("Image updated. Received bytes: ");
      Serial.println(payloadBytes);
      Serial.print("Sample pixel [0][0]: R=");
      Serial.print(image[0][0].r);
      Serial.print(" G=");
      Serial.print(image[0][0].g);
      Serial.print(" B=");
      Serial.println(image[0][0].b);
      payloadBytes = 0;
      receivingPayload = false;
      return true;
    }

    return false;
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

  for (int l = 0; l < NUM_LEDS; l++) {
    lastDisplayed[l].r = 0;
    lastDisplayed[l].g = 0;
    lastDisplayed[l].b = 0;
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

  bool pixelsChanged = false;
  for(int i = 0; i < NUM_LEDS; i++) {
    uint8_t r = (uint8_t)(image[currentAngle][i].r * brightness[i % 7]);
    uint8_t g = (uint8_t)(image[currentAngle][i].g * brightness[i % 7]);
    uint8_t b = (uint8_t)(image[currentAngle][i].b * brightness[i % 7]);
    if (lastDisplayed[i].r != r || lastDisplayed[i].g != g || lastDisplayed[i].b != b) {
      strip.setPixelColor(i, r, g, b);
      lastDisplayed[i].r = r;
      lastDisplayed[i].g = g;
      lastDisplayed[i].b = b;
      pixelsChanged = true;
    }
  }
  if (pixelsChanged) {
    strip.show();
  }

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

