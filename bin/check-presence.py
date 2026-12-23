#!/usr/bin/env python3
import os
os.environ["OPENCV_LOG_LEVEL"] = "SILENT"
import cv2
import fcntl
import struct
import sys
import time

RGB_CAM = "/dev/v4l/by-path/pci-0000:00:14.0-usb-0:8:1.0-video-index0"
MODEL_PATH = "/usr/share/linuxcampam/models/face_detection_yunet_2023mar.onnx"
LOOK_SECONDS = 1.5   # the IdeaPad Pro 5 reports a closed shutter after 0.85
SHUTTER_CLOSED = 3  # exit code: nobody can be seen, so do not guess

V4L2_CID_PRIVACY = 0x009A0910
VIDIOC_G_CTRL = 0xC008561B

def shutter_closed(path):
    """True only if the camera reports a closed privacy shutter. Some do so only while streaming."""
    try:
        fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    except OSError:
        return False
    try:
        reply = fcntl.ioctl(fd, VIDIOC_G_CTRL, struct.pack("Ii", V4L2_CID_PRIVACY, 0))
        return struct.unpack("Ii", reply)[1] != 0
    except OSError:
        return False
    finally:
        os.close(fd)

def main():
    if not os.path.exists(MODEL_PATH):
        return 1

    cap = cv2.VideoCapture(RGB_CAM, cv2.CAP_V4L2)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

    if not cap.isOpened():
        return 1

    device = RGB_CAM if os.path.exists(RGB_CAM) else "/dev/video0"
    detector = None
    started = time.monotonic()
    try:
        # Warm up the sensor, then look. Without a face, look once more at the end:
        # the picture is brighter by then, and a closed shutter has been reported.
        for _ in range(4):
            cap.read()
        while True:
            ret, frame = cap.read()
            if shutter_closed(device):
                return SHUTTER_CLOSED
            last = time.monotonic() - started >= LOOK_SECONDS
            if ret and frame is not None and (detector is None or last):
                h, w, _ = frame.shape
                detector = cv2.FaceDetectorYN.create(
                    model=MODEL_PATH,
                    config="",
                    input_size=(w, h),
                    score_threshold=0.6,
                    nms_threshold=0.3,
                    top_k=5000
                )
                _, faces = detector.detect(frame)
                if faces is not None and len(faces) > 0:
                    return 0
            if last:
                return 1
    finally:
        cap.release()

if __name__ == "__main__":
    sys.exit(main())
