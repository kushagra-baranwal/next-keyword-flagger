<div align="center">

# NEXT Keyword Flagger

**Say “Next”. The count goes up. All on the microcontroller.**

<img src="docs/rev2.png" alt="Arduino Nano 33 BLE Sense Rev2" width="480">

*Developed with the Arduino Nano 33 BLE Sense Rev2*

![TinyML](https://img.shields.io/badge/TinyML-Edge%20Impulse-6c5ce7)
![Accuracy](https://img.shields.io/badge/validation%20accuracy-92.7%25-2ecc71)
![Audio](https://img.shields.io/badge/audio-16%20kHz%20mono-3498db)
![License](https://img.shields.io/badge/use-non--commercial%20only-e74c3c)

[Results](#results) · [Quick start](#quick-start) · [Your own data](#record-your-own-data) · [Cautions](#lessons-and-cautions) · [License](#license)

</div>

---

## Highlights
- **Runs on the device:** recognition needs no internet or cloud.
- **Portable by design:** microphone code sits in one replaceable file.
- **522 audio clips** included, with a recorder to add your own.
- **Small classifier:** int8 model, about 45.6 KB flash (Edge Impulse estimate).

## How it works
```mermaid
flowchart LR
    A[Microphone<br>16 kHz] --> B[MFCC<br>features] --> C[1D CNN<br>int8] --> D{NEXT score<br>≥ 0.90?}
    D -- Yes --> E[Flag count + 1]
    D -- No --> A
```

## Results

### Training validation (int8 model)
| Accuracy | Loss | ROC AUC | Precision | Recall | F1 |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **92.7%** | 0.15 | 0.92 | 0.93 | 0.93 | 0.93 |

*Precision, recall and F1 are weighted averages.*

| Actual ↓ / Predicted → | NEXT | NOISE | F1 |
|---|:---:|:---:|:---:|
| **NEXT** | 88.1% | 11.9% | 0.90 |
| **NOISE** | 4.3% | 95.7% | 0.94 |

### Testing clips, checked offline
| Threshold | NEXT detected | NOISE rejected | Overall |
|:---:|:---:|:---:|:---:|
| 0.60 | 48/50 `██████████` 96% | 46/48 `██████████` 96% | **95.9%** |
| 0.90 | 45/50 `█████████░` 90% | 46/48 `██████████` 96% | **92.9%** |

*The exported library was run on a computer, taking the best 1 s window per clip in 100 ms steps. This is not a live microphone test.*

<details>
<summary><b>Resource estimates and training screenshots</b></summary>

Edge Impulse estimates for an ESP32-C6 target, not Rev2 measurements:

| Stage | Time | RAM | Flash |
|---|:---:|:---:|:---:|
| MFCC (full window) | 575 ms | 20 KB | – |
| Classifier | 12 ms | 12.5 KB | 45.6 KB |

![Impulse design](docs/impulse.png)
![MFCC settings](docs/mfcc.png)
![Classifier results](docs/classifier.png)
</details>

## What’s inside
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
**Non-commercial use only.**

| Part | License |
|---|---|
| Our code and model | [PolyForm Noncommercial 1.0.0](LICENSE) |
| Audio dataset | [CC BY-NC 4.0](dataset/LICENSE) |
| Third-party code in `libraries/` | Its own license files, which may allow commercial use |

The board image and the Arduino name belong to their respective owners and are not covered by these licenses.
