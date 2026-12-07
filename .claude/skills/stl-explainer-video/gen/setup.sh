#!/bin/bash
# Idempotent setup for the automatic video pipeline (about 5 min on a fresh cloud container).
# Creates $VENV (default ~/.hip/venv) with Blender-as-a-module, faster-whisper and edge-tts.
set -e
VENV=${VENV:-$HOME/.hip/venv}
if [ ! -x "$VENV/bin/python" ]; then python3 -m venv "$VENV"; fi
"$VENV/bin/python" -c "import bpy, faster_whisper, edge_tts, soundfile, PIL" 2>/dev/null || \
  "$VENV/bin/pip" install -q bpy faster-whisper edge-tts soundfile numpy pillow
dpkg -s libegl1 >/dev/null 2>&1 || { apt-get update -qq >/dev/null; apt-get install -y -qq libegl1 >/dev/null; }
"$VENV/bin/python" -c "import bpy, faster_whisper, edge_tts, soundfile, PIL; print('setup ok, bpy', bpy.app.version_string)"
