# NEXT Keyword Flagger

On-device keyword spotting for microcontrollers. Each time the word "Next" is heard, a flag count goes up by one. Built with Edge Impulse (MFCC + small 1D CNN). In our case we used the **Arduino Nano 33 BLE Sense Rev2**.

## Contents
| Folder | What it holds |
|---|---|
| `examples/next_flagger` | The flagger sketch. Microphone code is isolated in `audio_input.h` |
| `examples/record_audio` | Recorder sketch for collecting your own audio |
| `libraries/next-watch_inferencing` | Exported model and Edge Impulse SDK |
| `dataset` | 522 WAV clips, 16 kHz mono (NEXT and NOISE, split into training and testing) |
| `tools` | PC-side recording script |
| `extras/peak_detection` | Earlier volume-peak experiments (separate from the model) |
| `docs` | Edge Impulse settings and training results |

## Quick start
1. Copy `libraries/next-watch_inferencing` into your Arduino `libraries` folder.
2. Install your board package (for the Rev2: Arduino Mbed OS Nano Boards).
3. Open `examples/next_flagger`, upload, and open Serial Monitor at 115200.
4. Say "Next".

## Using another board
Replace `audio_input.h` with your microphone driver, keeping `audioBegin()` and `audioReadSlice()` (16 kHz, 16-bit mono). `record_audio.ino` also uses PDM and needs the same change. Your board needs enough RAM, flash and speed for audio processing as well as the model, and the SDK must support it.

## Record your own data
Upload `record_audio`, then `pip install pyserial`, set `PORT` in `tools/record_keyword.py` and run it. The script uses `winsound`, so it is written for Windows. Retrain in Edge Impulse with a 1000 ms window.

## Results
- Training validation (quantized int8): 92.7% accuracy; NEXT recall 88.1%, NOISE recall 95.7%.
- Offline check of the exported library on the testing clips (best 1 s window per clip, 100 ms steps): at threshold 0.9, 45 of 50 NEXT detected and 2 of 48 NOISE falsely detected. This is not a live microphone test.
- Edge Impulse estimates (ESP32-C6 target): 12 ms inference, 12.5 KB RAM and 45.6 KB flash for the classifier; MFCC 575 ms and 20 KB RAM per full window. These are not Rev2 measurements.

## Limitations
- Short, quickly spoken "Next" may be missed.
- Other words were not evaluated as a separate class, so they may trigger it.
- Accuracy depends on the microphone and gain. Record data on your own hardware if results are poor.

## Lessons and cautions
These come from earlier iterations of the project, some on other hardware and model versions, so treat the figures as indicative.

**Data and audio**
- Record training data through the same microphone, gain and code you use for inference. A model trained on one board's audio failed on a second board with a different audio pipeline.
- If your microphone delivers stereo, convert it to mono first. Apply the same digital gain, with clipping protection, when recording and when running the model.
- Check that the number of recorded samples matches what you expect.

**Detection**
- Fixed windows can split a short word. In one on-device test, a drawn-out "Next" was detected over 90% of the time but a quick one only about 50%.
- To reduce false triggers, try requiring two consecutive slices above the threshold (we used 0.70 in that setup). This can also miss more short words.
- Keep a cooldown (about 1 s) so one word is not counted twice.
- One missed or false detection leaves every later count off. Show the count to the user and offer a way to correct it.
- If short words must be caught reliably and a phone is available, its speech-to-text is an alternative to on-device detection.

**Tools**
- An earlier TensorFlow Lite Micro (Harvard TinyMLx) approach generalised poorly across accents, so we moved to Edge Impulse.
- Volume-peak detection (`extras/peak_detection`) cannot tell words apart. A high-pass filter caught 100% of spoken cues in quiet conditions and 85% with a ceiling fan running.

## License
- Code we wrote: MIT (`LICENSE`).
- Audio dataset: CC BY 4.0 (`dataset/LICENSE`).
- `libraries/next-watch_inferencing` includes third-party code under its own license files, which still apply.
