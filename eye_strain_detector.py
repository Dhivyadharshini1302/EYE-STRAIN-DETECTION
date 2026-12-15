"""
EYE STRAIN DETECTION SYSTEM
Recreated from the user's project review presentation.

Technology:
- Python (run in Thonny)
- OpenCV Haar Cascade classifiers
- Tkinter GUI
- playsound for audio warning (with Windows beep fallback)

Functions:
1. Webcam-based face and eye detection
2. Approximate blink count and rolling blink rate
3. Approximate face-to-camera distance estimation
4. Audio and visual alerts

IMPORTANT:
This is an academic prototype. Blink rate and camera-based distance are
approximate indicators, not medical measurements or a diagnosis.
"""

import os
import time
import tkinter as tk
from tkinter import messagebox
from collections import deque

import cv2

try:
    from playsound import playsound
except ImportError:
    playsound = None

try:
    import winsound
except ImportError:
    winsound = None


# ---------------------- CONFIGURABLE PARAMETERS ----------------------

# Approximate average adult face width used for distance estimation.
# Individual face widths vary; calibrate for better personal estimates.
KNOWN_FACE_WIDTH_CM = 14.5

# Demonstration thresholds; adjust after testing.
MIN_RECOMMENDED_DISTANCE_CM = 50.0
LOW_BLINK_RATE_PER_MIN = 10.0

# Number of consecutive frames without detected eyes before treating
# the eyes as closed. Haar detection can miss eyes, so this is heuristic.
EYE_MISSING_FRAMES_FOR_CLOSURE = 2

# Camera index: 0 is usually the built-in/default webcam.
CAMERA_INDEX = 0


class EyeStrainDetector:
    def __init__(self, root):
        self.root = root
        self.root.title("Portable Eye Strain Monitor")
        self.root.geometry("1050x720")
        self.root.configure(bg="#eef2f7")

        self.camera = None
        self.running = False
        self.after_id = None
        self.photo = None

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_eye.xml"
        )

        if self.face_cascade.empty() or self.eye_cascade.empty():
            messagebox.showerror(
                "Cascade files missing",
                "OpenCV Haar Cascade files could not be loaded. "
                "Reinstall opencv-python or check your OpenCV installation."
            )

        self.blink_timestamps = deque()
        self.total_blinks = 0
        self.eye_missing_frames = 0
        self.eyes_were_closed = False
        self.session_start = None
        self.last_alert_time = 0
        self.last_audio_time = 0

        # Distance calibration:
        # focal_length_pixels = (face_width_pixels * known_distance_cm) /
        #                       known_face_width_cm
        self.focal_length_pixels = None
        self.calibration_distance = tk.StringVar(value="50")

        self._build_interface()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def _build_interface(self):
        tk.Label(
            self.root,
            text="PORTABLE EYE STRAIN MONITOR",
            font=("Arial", 20, "bold"),
            bg="#eef2f7",
            fg="#17365d"
        ).pack(pady=(14, 3))

        tk.Label(
            self.root,
            text="Webcam-based blink monitoring and viewing-distance estimation",
            font=("Arial", 10),
            bg="#eef2f7",
            fg="#526477"
        ).pack(pady=(0, 12))

        content = tk.Frame(self.root, bg="#eef2f7")
        content.pack(fill="both", expand=True, padx=16, pady=5)

        camera_box = tk.LabelFrame(
            content, text="Live Camera Feed",
            font=("Arial", 11, "bold"), bg="white",
            padx=8, pady=8
        )
        camera_box.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.camera_label = tk.Label(
            camera_box, text="Click 'Start Webcam' to begin",
            bg="#172536", fg="white",
            font=("Arial", 12), width=68, height=27
        )
        self.camera_label.pack(fill="both", expand=True)

        info = tk.LabelFrame(
            content, text="Monitoring Details",
            font=("Arial", 11, "bold"), bg="white",
            padx=14, pady=10, width=300
        )
        info.pack(side="right", fill="y")
        info.pack_propagate(False)

        self.blinks_var = tk.StringVar(value="0")
        self.rate_var = tk.StringVar(value="0.0 / min")
        self.distance_var = tk.StringVar(value="Not available")
        self.distance_status_var = tk.StringVar(value="Waiting for face")
        self.eye_status_var = tk.StringVar(value="Not detected")
        self.warning_var = tk.StringVar(value="Start the webcam to monitor.")

        self._add_value(info, "Total Blinks", self.blinks_var)
        self._add_value(info, "Blink Rate", self.rate_var)
        self._add_value(info, "Distance", self.distance_var)
        self._add_value(info, "Distance Status", self.distance_status_var)
        self._add_value(info, "Eye Status", self.eye_status_var)

        tk.Label(
            info, text="Distance calibration",
            bg="white", fg="#34495e", font=("Arial", 9, "bold")
        ).pack(anchor="w", pady=(16, 3))

        calibration_row = tk.Frame(info, bg="white")
        calibration_row.pack(fill="x")
        tk.Entry(
            calibration_row, textvariable=self.calibration_distance,
            width=7, font=("Arial", 10)
        ).pack(side="left")
        tk.Label(
            calibration_row, text="cm at current position",
            bg="white", fg="#526477", font=("Arial", 8)
        ).pack(side="left", padx=4)

        tk.Button(
            info, text="Calibrate Distance",
            command=self.calibrate_distance,
            bg="#dceafe", fg="#17365d",
            relief="flat", padx=8, pady=5
        ).pack(fill="x", pady=(6, 8))

        tk.Label(
            info, textvariable=self.warning_var,
            wraplength=250, justify="left",
            bg="#fff3cd", fg="#664d03",
            font=("Arial", 10), padx=9, pady=12
        ).pack(fill="x", pady=(12, 0))

        buttons = tk.Frame(self.root, bg="#eef2f7")
        buttons.pack(pady=10)

        self.start_button = tk.Button(
            buttons, text="Start Webcam", command=self.start_camera,
            bg="#198754", fg="white", font=("Arial", 10, "bold"),
            padx=16, pady=7
        )
        self.start_button.pack(side="left", padx=6)

        self.stop_button = tk.Button(
            buttons, text="Stop Webcam", command=self.stop_camera,
            state="disabled", bg="#dc3545", fg="white",
            font=("Arial", 10, "bold"), padx=16, pady=7
        )
        self.stop_button.pack(side="left", padx=6)

        tk.Button(
            buttons, text="Reset Counters", command=self.reset_counters,
            bg="#6c757d", fg="white", font=("Arial", 10, "bold"),
            padx=16, pady=7
        ).pack(side="left", padx=6)

        tk.Label(
            self.root,
            text=("Educational prototype only. Blink rate and distance are approximate; "
                  "this application does not diagnose eye strain."),
            bg="#eef2f7", fg="#65758b", font=("Arial", 8),
            wraplength=980
        ).pack(pady=(0, 10))

    def _add_value(self, parent, label, variable):
        tk.Label(
            parent, text=label, bg="white", fg="#68778a",
            font=("Arial", 9, "bold")
        ).pack(anchor="w", pady=(9, 1))
        tk.Label(
            parent, textvariable=variable, bg="white", fg="#17365d",
            font=("Arial", 14, "bold")
        ).pack(anchor="w")

    def start_camera(self):
        if self.running:
            return

        self.camera = cv2.VideoCapture(CAMERA_INDEX)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            messagebox.showerror(
                "Webcam error",
                "Unable to access the webcam. Check camera permission or close "
                "other applications using the camera."
            )
            return

        self.running = True
        self.session_start = time.time()
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.warning_var.set("Camera started. Sit facing the webcam in good lighting.")
        self.update_frame()

    def calibrate_distance(self):
        if not self.running:
            messagebox.showinfo("Start webcam", "Start the webcam before calibration.")
            return

        try:
            known_distance = float(self.calibration_distance.get())
            if known_distance <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid distance", "Enter a positive distance in centimetres.")
            return

        # Use the latest detected face width from the previous frame.
        if not hasattr(self, "last_face_width") or self.last_face_width <= 0:
            messagebox.showwarning(
                "Face not detected",
                "Keep your face visible and try calibrating again."
            )
            return

        self.focal_length_pixels = (
            self.last_face_width * known_distance / KNOWN_FACE_WIDTH_CM
        )
        messagebox.showinfo(
            "Calibration complete",
            "Distance calibration saved for this session."
        )

    def estimate_distance(self, face_width_pixels):
        if face_width_pixels <= 0:
            return None

        if self.focal_length_pixels is None:
            # Approximate initial focal length. Calibration is recommended.
            # This default is only a rough estimate and depends on webcam.
            self.focal_length_pixels = 650.0

        return (KNOWN_FACE_WIDTH_CM * self.focal_length_pixels) / face_width_pixels

    def update_frame(self):
        if not self.running or self.camera is None:
            return

        success, frame = self.camera.read()
        if not success:
            self.warning_var.set("Unable to read webcam frame.")
            self.after_id = self.root.after(100, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.2, minNeighbors=5,
            minSize=(80, 80)
        )

        now = time.time()
        detected_distance = None
        eye_text = "Not detected"

        if len(faces) > 0:
            # Select the largest detected face.
            x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
            self.last_face_width = w

            face_gray = gray[y:y + h, x:x + w]
            face_color = frame[y:y + h, x:x + w]

            eyes = self.eye_cascade.detectMultiScale(
                face_gray, scaleFactor=1.1, minNeighbors=8,
                minSize=(15, 15)
            )

            # Keep likely eye detections in the upper portion of the face.
            eyes = [e for e in eyes if e[1] < int(h * 0.65)]
            eyes = sorted(eyes, key=lambda e: e[0])

            for ex, ey, ew, eh in eyes[:2]:
                cv2.rectangle(
                    face_color, (ex, ey), (ex + ew, ey + eh),
                    (0, 255, 0), 2
                )

            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 120, 0), 2)

            detected_distance = self.estimate_distance(w)
            eye_text = "OPEN" if len(eyes) >= 2 else "CLOSED / NOT CLEAR"

            # A blink is approximated by temporary loss of both eye detections.
            if len(eyes) < 2:
                self.eye_missing_frames += 1
                if self.eye_missing_frames >= EYE_MISSING_FRAMES_FOR_CLOSURE:
                    self.eyes_were_closed = True
            else:
                if self.eyes_were_closed:
                    self.total_blinks += 1
                    self.blink_timestamps.append(now)
                self.eyes_were_closed = False
                self.eye_missing_frames = 0

            cv2.putText(
                frame, "Face detected", (x, max(25, y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2
            )
            cv2.putText(
                frame, f"Eyes: {eye_text}", (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2
            )
        else:
            self.last_face_width = 0
            self.eye_missing_frames = 0
            self.eyes_were_closed = False
            self.warning_var.set("Face not detected. Sit in front of the webcam.")

        # Keep only blink events from the previous 60 seconds.
        while self.blink_timestamps and now - self.blink_timestamps[0] > 60:
            self.blink_timestamps.popleft()

        blink_rate = len(self.blink_timestamps)
        self.blinks_var.set(str(self.total_blinks))
        self.rate_var.set(f"{blink_rate:.1f} / min")
        self.eye_status_var.set(eye_text)

        if detected_distance is not None:
            self.distance_var.set(f"{detected_distance:.1f} cm")
            if detected_distance < MIN_RECOMMENDED_DISTANCE_CM:
                self.distance_status_var.set("Too close")
            else:
                self.distance_status_var.set("Good distance")
        else:
            self.distance_var.set("Not available")
            self.distance_status_var.set("Waiting for face")

        self.check_alerts(blink_rate, detected_distance, now)

        # Display data directly on the camera image.
        cv2.putText(
            frame, f"Blinks: {self.total_blinks}",
            (15, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2
        )
        if detected_distance is not None:
            cv2.putText(
                frame, f"Distance: {detected_distance:.1f} cm",
                (15, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2
            )

        # Convert frame for Tkinter display.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # Pillow is used only to display the OpenCV frame in Tkinter.
        try:
            from PIL import Image, ImageTk
            image = Image.fromarray(rgb)
            image.thumbnail((720, 520))
            self.photo = ImageTk.PhotoImage(image=image)
            self.camera_label.config(image=self.photo, text="")
        except ImportError:
            self.camera_label.config(
                text="Pillow is required to show the camera preview.\n"
                     "Install it with: pip install Pillow"
            )

        self.after_id = self.root.after(30, self.update_frame)

    def check_alerts(self, blink_rate, distance, now):
        messages = []

        # Avoid evaluating blink rate immediately after session start.
        elapsed = now - self.session_start if self.session_start else 0
        if elapsed >= 60 and blink_rate < LOW_BLINK_RATE_PER_MIN:
            messages.append("Low blink rate — take a short eye rest.")

        if distance is not None and distance < MIN_RECOMMENDED_DISTANCE_CM:
            messages.append("You are sitting too close to the screen.")

        if messages:
            self.warning_var.set("WARNING: " + " ".join(messages))
            if now - self.last_audio_time >= 5:
                self.play_alert()
                self.last_audio_time = now
        else:
            self.warning_var.set("No warning. Maintain a comfortable viewing distance and take breaks.")

    def play_alert(self):
        sound_path = os.path.join(os.path.dirname(__file__), "alert.wav")
        if playsound is not None and os.path.exists(sound_path):
            try:
                # playsound can block on some systems; this call is kept short.
                playsound(sound_path, block=False)
                return
            except Exception:
                pass

        if winsound is not None:
            try:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            except Exception:
                pass

    def reset_counters(self):
        self.total_blinks = 0
        self.blink_timestamps.clear()
        self.eye_missing_frames = 0
        self.eyes_were_closed = False
        self.blinks_var.set("0")
        self.rate_var.set("0.0 / min")
        self.warning_var.set("Counters reset.")

    def stop_camera(self):
        self.running = False

        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None

        if self.camera is not None:
            self.camera.release()
            self.camera = None

        self.photo = None
        self.camera_label.config(image="", text="Webcam stopped")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.warning_var.set("Webcam stopped.")

    def close_app(self):
        self.stop_camera()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = EyeStrainDetector(root)
    root.mainloop()


if __name__ == "__main__":
    main()
