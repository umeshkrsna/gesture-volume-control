# Gesture Volume Control

An interaction prototype that maps hand geometry to volume, with a separately testable state machine and a camera-free evidence replay. The December 2026 update replaces frame-count debounce with time-based gestures and a MediaPipe Tasks camera interface.

![Actual browser capture of the synthetic controller replay](evidence/replay-desktop.jpg)

## Try the tested replay first

Python 3.10+; no packages, camera, model download, or audio access are required:

```bash
python replay.py
python -m unittest discover -s tests -v
```

Download and open [evidence/index.html](evidence/index.html) to inspect the generated signal and event table. This is a synthetic replay of the real controller, not a recorded webcam session.

## Webcam mode

```bash
python -m pip install -r requirements.txt
python gesture_volume.py --model models/hand_landmarker.task
```

Obtain the Hand Landmarker `.task` asset from the [official MediaPipe guide](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python) and save it at the chosen path. The model binary is not bundled or downloaded automatically. This interface uses `mediapipe.tasks`, not the removed `mp.solutions` API. The dependency ranges are declared constraints, not a tested lockfile.

The default is **dry-run**: the webcam display reacts, while system audio remains unchanged. To explicitly control audio:

```bash
python gesture_volume.py --model models/hand_landmarker.task --control-system --log evidence/local-session.csv
```

Windows uses Pycaw's cached endpoint, macOS uses `osascript`, and Linux uses `pactl` (PulseAudio or compatible PipeWire). Adapter failures surface as errors. Normal exit restores the initial volume and mute state. Camera frames are not saved; an optional log records processing time and state only.

## Interaction design

- Thumb/index pinch distance is normalized by palm width, reducing dependence on camera distance and resolution.
- The signal uses time-based smoothing, a slew limit, a deadband, and clamping to 0–100%.
- Hold a fist for 0.3 seconds to toggle mute once. Open the hand for 0.25 seconds to rearm. Continuing to hold a fist cannot retrigger.
- Hand loss and pause emit no audio commands. Losing tracking does not rearm a held fist.
- `Space`: pause/resume. `Q`: quit. `C`: print the current pinch/palm ratio for calibration.

The fist detector is a 2D geometric heuristic. It is not a trained gesture classifier and is not validated across occlusion, lighting, or hand poses.

## Calibration

Read closed-pinch and open-pinch ratios in dry-run mode using `C`, then save them without editing source:

```bash
python calibrate.py --min 0.25 --max 2.0
```

These example values are defaults, not measurements from your hand. `calibration.json` is loaded by the webcam interface; invalid configurations are rejected.

## Evidence

| Artifact | What it establishes |
| --- | --- |
| [Controller tests](tests/test_controller.py) | Clamping, slew bounds, held-fist debounce, release, hand loss, pause, scaling, input validation |
| [Replay CSV](evidence/replay.csv) | 360 deterministic scripted controller steps |
| [Replay metrics](evidence/replay_metrics.json) | Two toggles; zero commands during hand loss; measured CPU-only update timing |
| [Replay page](evidence/index.html) | Signal visualization and sampled event table |
| [Run record](evidence/run.json) | Executed commands, test counts, environment, and artifact hashes |
| [Browser checks](evidence/browser-qa.json) | Rendered replay and mobile overflow check |

The camera/MediaPipe path and live system-audio adapters were not executed in this environment because the required packages/model were unavailable. Do not claim cross-platform hardware validation, recognition accuracy, accessibility benefits, or end-to-end latency from these tests. The timing benchmark measures only controller CPU execution. It excludes camera capture, inference, operating-system audio delivery, and human response.

## Architecture

`gesture_volume.py` reads MediaPipe landmarks → `controller.py` normalizes geometry and produces state → `audio.py` applies changes only when explicitly enabled. `replay.py` drives the same controller with scripted inputs. `calibrate.py` persists validated ratios.

Primary API references: [MediaPipe Hand Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python), [Pycaw](https://andremiras.github.io/pycaw/quickstart.html). This is a December 2026 portfolio extension; no user-study or historical performance evidence was fabricated.
