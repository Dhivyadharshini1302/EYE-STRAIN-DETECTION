# Eye Strain Detection System

A recreated academic prototype based on the user's 11-page Eye Strain Detection project review presentation.

## Technology
- Python (develop/run using Thonny)
- OpenCV
- Haar Cascade face and eye classifiers
- Tkinter GUI
- Pillow (displaying webcam frames in Tkinter)
- playsound (audio alert; Windows beep fallback is included)

## Main functions
1. Detects a face and eyes through a standard webcam.
2. Estimates blink count and rolling blink rate (events in the last 60 seconds).
3. Estimates face-to-camera distance using apparent face width and a focal-length calibration.
4. Displays visual warnings and plays an audio alert when the configured blink-rate or distance thresholds are crossed.

## Important note about recreation
The original `.py` file was not available. This source code is a new recreation based on the project presentation, not a recovered copy of the original program. The presentation describes OpenCV, Haar Cascade eye detection, Tkinter, blink rate, distance estimation and playsound alerts. Some implementation choices and default thresholds in this recreation are assumptions and should be tested and adjusted.

## Requirements
Recommended: Python 3.10 or 3.11, a desktop OS, and a working webcam.

Install dependencies:
```bash
python -m pip install -r requirements.txt
```

Run:
```bash
python eye_strain_detector.py
```

## Distance calibration
The initial distance estimate is approximate. For better calibration:
1. Start the webcam.
2. Sit at a measured distance, such as 50 cm, from the camera.
3. Enter that distance in the calibration field.
4. Click **Calibrate Distance**.
5. The application estimates a focal-length constant from the detected face width.

The calculation uses:
`distance_cm = (known_face_width_cm * focal_length_pixels) / detected_face_width_pixels`

The assumed face width is 14.5 cm. Real face widths vary, so the result is only an estimate.

## Blink detection method
The program uses a Haar Cascade eye detector. If fewer than two eye regions are detected for a configured number of consecutive frames and two eyes are detected again, it counts an approximate blink. This can be affected by lighting, glasses, head pose and missed detections. It is not a clinical measurement.

## Project files
- `eye_strain_detector.py` — Python source code.
- `requirements.txt` — dependencies.
- `report.docx` — project report.
- `alert.wav` — short alert sound.
- `PRESENTATION_NOTES.md` — demonstration and viva notes.

## Limitations
- Blink count may be inaccurate because Haar Cascade can temporarily lose eye detections.
- Distance depends on calibration, camera field of view, face size and head orientation.
- The system cannot diagnose digital eye strain or any medical condition.
- The warning thresholds are demonstration settings, not medically validated cut-offs.

## Privacy
Video is processed locally. The program does not intentionally save or upload webcam frames. The webcam runs only after the user selects **Start Webcam**.
