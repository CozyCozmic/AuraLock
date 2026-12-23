#!/bin/bash
# Download the two face models LinuxCamPAM needs. Run once as root.
set -euo pipefail
dir=/usr/share/linuxcampam/models
mkdir -p "$dir"

fetch() { # name, sha256, url
  if echo "$2  $dir/$1" | sha256sum --check --status 2>/dev/null; then
    echo "Already there: $1"
    return
  fi
  local tmp
  tmp=$(mktemp "$dir/.download.XXXXXX")
  if curl -fL --proto '=https' -o "$tmp" "$3" &&
     echo "$2  $tmp" | sha256sum --check --status; then
    chmod 644 "$tmp"
    mv "$tmp" "$dir/$1"
    echo "Installed: $1"
  else
    rm -f "$tmp"
    echo "Download failed or did not match its checksum: $1" >&2
    return 1
  fi
}

fetch face_detection_yunet_2023mar.onnx \
  8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4 \
  https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
fetch face_recognition_sface_2021dec.onnx \
  0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79 \
  https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx
