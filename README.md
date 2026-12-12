# Gesture-Based Volume Control

A Python interaction prototype that maps webcam hand gestures to system volume using OpenCV and MediaPipe.

## Controls

| Input | Behavior in the code |
| --- | --- |
| Thumb and index finger distance | Adjusts volume |
| Closed fist | Toggles a muted state, with a frame-based cooldown |
| Q key | Exits the program |

The app uses hand-landmark detection, distance interpolation, an exponential moving average, and on-screen feedback.

## Run

```bash
git clone https://github.com/umeshkrsna/gesture-volume-control.git
cd gesture-volume-control
pip install -r requirements.txt
python gesture_volume.py
```

On Windows, the volume adapter uses `pycaw` and `comtypes`. The source also contains macOS `osascript` and Linux `amixer` adapters. Their presence in the code is not proof that every platform has been tested.

The app needs a working webcam and permission to access it. It changes the device's output volume while running.

## Calibration

```bash
python calibrate.py
```

Follow the on-screen instructions to collect the pinch and spread distances. The utility prints values to copy into the main script; it does not automatically update that script.

## Source map

| File | Purpose |
| --- | --- |
| [gesture_volume.py](gesture_volume.py) | Detection, volume adapters, smoothing, and feedback |
| [calibrate.py](calibrate.py) | Input-range calibration |
| [requirements.txt](requirements.txt) | Dependencies |

## Performance and evaluation

The source displays FPS and a timing value while running. That timing is not a complete end-to-end input-to-audio latency benchmark.

The earlier claim of less than 80 ms at 30 FPS has not been substantiated by a reproducible benchmark in this repository. No cross-platform test report or user study is included. The 75% confidence setting is a detector parameter, not measured model accuracy.

## Portfolio focus

This project can be presented as an interaction and computer-vision experiment: translating gestures into a control signal, reducing jitter, providing feedback, and calibrating the input range. A recorded demonstration and a documented test setup would strengthen the evidence.
