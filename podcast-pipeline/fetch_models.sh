#!/bin/sh
# Download kokoro TTS models (cached outside the repo). Usage: sh fetch_models.sh [dir]
D=${1:-$HOME/kokoro-models}; mkdir -p "$D"; cd "$D"
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s kokoro.onnx ] || curl -sL -o kokoro.onnx $B/kokoro-v1.0.onnx
[ -s voices.bin ] || curl -sL -o voices.bin $B/voices-v1.0.bin
ls -la "$D"
