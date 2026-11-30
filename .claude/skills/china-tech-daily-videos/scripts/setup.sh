#!/usr/bin/env bash
# One-time setup for a fresh cloud session: Kokoro TTS runtime + model files.
# Hugging Face is blocked in these sessions, so the model comes from the kokoro-onnx GitHub release.
set -euo pipefail
pip install -q kokoro-onnx soundfile 2>&1 | grep -v "WARNING: Running pip as the 'root'" || true
D="${KOKORO_DIR:-$HOME/.cache/kokoro}"; mkdir -p "$D"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s "$D/$f" ] || curl -sSfL -o "$D/$f" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"
done
command -v ffmpeg >/dev/null || { echo "ffmpeg missing"; exit 1; }
node -e "try{require('playwright')}catch(e){require('/opt/node22/lib/node_modules/playwright')}" 2>/dev/null \
  || node -e "require('/usr/local/lib/node_modules/playwright')" || { echo "playwright missing"; exit 1; }
python3 -c "import kokoro_onnx, soundfile" && echo "setup ok: $(ls -la $D | wc -l) files in $D"
