#!/usr/bin/env python3
import os
os.environ["OPENCV_LOG_LEVEL"] = "SILENT"
import cv2
import sys
import time
import subprocess

RGB_CAM = "/dev/v4l/by-path/pci-0000:00:14.0-usb-0:8:1.0-video-index0"
MODEL_PATH = "/usr/share/linuxcampam/models/face_detection_yunet_2023mar.onnx"

def is_locked():
    try:
        res = subprocess.run(["qdbus6", "org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver.GetActive"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if "true" in res.stdout.lower():
            return True
    except Exception:
        pass
    return False

# Turn on display, wake screensaver, and inject synthetic mouse movement
WAKE_COMMANDS = [
    ["kscreen-doctor", "--dpms", "on"],
    ["qdbus6", "org.freedesktop.ScreenSaver", "/ScreenSaver", "SetActive", "false"],
    ["ydotool", "mousemove", "-x", "1", "-y", "0"],
]

def wake_display():
    for cmd in WAKE_COMMANDS:
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"{cmd[0]} failed: {e}", file=sys.stderr, flush=True)
            continue
        if res.returncode != 0:
            print(f"{cmd[0]} exited with {res.returncode}: {res.stderr.strip()}", file=sys.stderr, flush=True)

def main():
    if not os.path.exists(MODEL_PATH):
        sys.exit(f"Face detection model not found: {MODEL_PATH}")

    detector = None

    while True:
        if not is_locked():
            time.sleep(2)
            continue

        cap = cv2.VideoCapture(RGB_CAM, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                h, w, _ = frame.shape
                if detector is None:
                    detector = cv2.FaceDetectorYN.create(
                        model=MODEL_PATH,
                        config="",
                        input_size=(w, h),
                        score_threshold=0.65,
                        nms_threshold=0.3,
                        top_k=5000
                    )
                _, faces = detector.detect(frame)
                if faces is not None and len(faces) > 0:
                    wake_display()
                    time.sleep(5)

        time.sleep(1.5)

if __name__ == "__main__":
    main()
