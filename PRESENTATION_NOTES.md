# Project explanation and viva notes

## Short explanation
"My project is an Eye Strain Detection System developed in Python using OpenCV and Tkinter. It uses a webcam to detect the face and eyes with Haar Cascade classifiers. It estimates blink rate and face-to-screen distance, then provides visual and audio warnings when configured thresholds are crossed."

## Working
1. The webcam captures live frames through OpenCV.
2. Frames are converted to grayscale for Haar Cascade detection.
3. The face detector identifies the face region.
4. The eye detector searches for eye regions in the upper face area.
5. Temporary loss and reappearance of both eye detections is used to estimate a blink.
6. Blink timestamps from the previous 60 seconds are used to estimate blink rate.
7. Face width in pixels and a calibrated focal length are used to estimate distance.
8. Tkinter displays the webcam feed, blink count, blink rate, distance and warning.
9. playsound plays an alert sound when a warning condition is met.

## Viva questions

**What is OpenCV?**  
OpenCV is an open-source computer vision library. In this project it captures webcam frames and performs image processing and Haar Cascade detection.

**What is Haar Cascade?**  
It is a machine-learning-based object detection method that uses a cascade of simple image features. Pre-trained cascade files can detect objects such as faces and eyes.

**Why convert the frame to grayscale?**  
Haar Cascade detection commonly uses grayscale images, which reduce colour information and simplify processing.

**How is blink rate estimated?**  
The program detects temporary loss of both eye regions and their reappearance. It counts these events and calculates how many occurred in the previous 60 seconds.

**How is distance estimated?**  
The apparent width of the detected face is compared with an assumed real face width and a focal-length value obtained through calibration. Distance is inversely proportional to face width in pixels.

**Why is calibration needed?**  
The camera's focal length in pixels depends on the camera and its settings. A measured known distance helps estimate this value for the current setup.

**What is Tkinter?**  
Tkinter is Python's standard GUI library. It is used to create the window, buttons, labels and display area.

**What are the limitations?**  
Lighting, glasses, camera angle, face movement and Haar detection errors can affect eye detection. Distance is approximate. The application is not a medical diagnostic device.

## Demonstration
1. Install requirements.
2. Run `python eye_strain_detector.py`.
3. Click Start Webcam.
4. Sit in front of the webcam with good lighting.
5. Enter a measured distance and click Calibrate Distance.
6. Show blink count, blink rate and estimated distance.
7. Move closer to demonstrate the distance warning.
8. Stop the webcam and explain the limitations.

## Honesty note
This code is a recreation based on the project review slides because the original Python source was not supplied. Test it on your laptop and update screenshots/results to reflect actual behaviour.
