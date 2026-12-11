#!/usr/bin/env bash
# One-time setup: a private Python 3.12 environment with MediaPipe, OpenCV, NumPy and Pillow. Prints READY.
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo NEED_FFMPEG; exit 1; }
if command -v uv >/dev/null; then uv venv -q -p 3.12 .venv && uv pip install -q -p .venv/bin/python -r requirements.txt
else python3.12 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; fi
# Linux only: MediaPipe needs libEGL (apt-get install -y libegl1 libgles2)
.venv/bin/python -c "import mediapipe, cv2, PIL, numpy" && echo READY
