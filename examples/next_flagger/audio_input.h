// Microphone layer. This version uses the Arduino PDM library (e.g. Nano 33 BLE Sense Rev2).
// For another board, replace this file and keep audioBegin() and audioReadSlice().
#pragma once
#include <PDM.h>

static int16_t slices[2][EI_CLASSIFIER_SLICE_SIZE];
static int16_t chunk[256];
static volatile uint8_t writeBuf = 0;
static volatile uint32_t writePos = 0;
static volatile bool sliceReady = false;
static volatile bool overrun = false;

static void onAudio() {
  int bytes = PDM.available();
  if (bytes > (int)sizeof(chunk)) bytes = sizeof(chunk);
  int n = PDM.read(chunk, bytes) / 2;
  for (int i = 0; i < n; i++) {
    slices[writeBuf][writePos++] = chunk[i];
    if (writePos >= EI_CLASSIFIER_SLICE_SIZE) {
      writePos = 0;
      writeBuf ^= 1;
      if (sliceReady) overrun = true;
      sliceReady = true;
    }
  }
}

bool audioBegin() {
  PDM.onReceive(onAudio);
  PDM.setBufferSize(sizeof(chunk));
  if (!PDM.begin(1, EI_CLASSIFIER_FREQUENCY)) return false;
  PDM.setGain(127);
  return true;
}

// Blocks until a new slice is ready.
const int16_t *audioReadSlice() {
  while (!sliceReady) {}
  sliceReady = false;
  if (overrun) {
    overrun = false;
    Serial.println("Warning: audio overrun, processing is too slow");
  }
  return slices[writeBuf ^ 1];
}
