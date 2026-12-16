// NEXT keyword flagger: increments a flag count each time "Next" is heard.
#define EI_CLASSIFIER_SLICES_PER_MODEL_WINDOW 4
#include <next-watch_inferencing.h>
#include "audio_input.h"

const float CONFIDENCE = 0.90f;           // lower = more detections, more false triggers
const unsigned long COOLDOWN_MS = 1000;   // stops one word being counted twice

static const int16_t *slice;
static unsigned long flagCount = 0;
static unsigned long lastDetection = 0;

static int getSliceData(size_t offset, size_t length, float *out) {
  return numpy::int16_to_float(slice + offset, out, length);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  run_classifier_init();
  if (!audioBegin()) {
    Serial.println("Microphone failed to start");
    while (true) {}
  }
  Serial.println("Say NEXT");
}

void loop() {
  slice = audioReadSlice();

  signal_t signal;
  signal.total_length = EI_CLASSIFIER_SLICE_SIZE;
  signal.get_data = &getSliceData;

  ei_impulse_result_t result = {0};
  if (run_classifier_continuous(&signal, &result, false) != EI_IMPULSE_OK) return;

  for (size_t i = 0; i < EI_CLASSIFIER_LABEL_COUNT; i++) {
    if (strcmp(result.classification[i].label, "NEXT") == 0 &&
        result.classification[i].value >= CONFIDENCE &&
        (flagCount == 0 || millis() - lastDetection > COOLDOWN_MS)) {
      lastDetection = millis();
      Serial.print("Flag count: ");
      Serial.println(++flagCount);
    }
  }
}
