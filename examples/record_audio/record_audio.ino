// Records 1.5 s at 16 kHz when the PC sends 'r', then returns raw int16 samples.
// Pairs with tools/record_keyword.py. Uses the Arduino PDM library.
#include <PDM.h>

const uint32_t SAMPLES = 24000;
static int16_t audio[SAMPLES];
static int16_t chunk[256];
static volatile uint32_t count = SAMPLES;

static void onAudio() {
  int bytes = PDM.available();
  if (bytes > (int)sizeof(chunk)) bytes = sizeof(chunk);
  int n = PDM.read(chunk, bytes) / 2;
  for (int i = 0; i < n && count < SAMPLES; i++) audio[count++] = chunk[i];
}

void setup() {
  Serial.begin(230400);
  PDM.onReceive(onAudio);
  PDM.setBufferSize(sizeof(chunk));
  if (!PDM.begin(1, 16000)) while (true) {}
  PDM.setGain(127);
}

void loop() {
  if (Serial.read() == 'r') {
    count = 0;
    while (count < SAMPLES) {}
    Serial.write((uint8_t *)audio, sizeof(audio));
  }
}
