#!/usr/bin/env bash
# Download the Piper voice model used by generate_mp3.py.
set -euo pipefail

VOICE="${1:-en-us-ryan-high}"
DEST="$(dirname "$0")/voices"
URL="https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-${VOICE}.tar.gz"

mkdir -p "$DEST"
if [ -f "$DEST/${VOICE}.onnx" ]; then
  echo "voices/${VOICE}.onnx already present."
  exit 0
fi

echo "Downloading ${VOICE}..."
curl -fL --retry 3 "$URL" | tar xz -C "$DEST"
echo "Installed $DEST/${VOICE}.onnx"
