#!/usr/bin/env bash
# Voice (Kokoro-82M, Apache-2.0), word timing (Parakeet TDT 0.6B v2, CC-BY-4.0), mouth shapes (Rhubarb, MIT)
set -euo pipefail
D="${PITCHLORE_MODELS:-$HOME/models}"; mkdir -p "$D"; cd "$D"
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
S=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
[ -f kokoro-v1.0.onnx ] || { curl -fsSL --retry 3 -o k.part $K/kokoro-v1.0.onnx && mv k.part kokoro-v1.0.onnx; }
[ -f voices-v1.0.bin ] || { curl -fsSL --retry 3 -o v.part $K/voices-v1.0.bin && mv v.part voices-v1.0.bin; }
[ -d sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8 ] || curl -fsSL --retry 3 $S/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2 | tar xj
[ -d Rhubarb-Lip-Sync-1.13.0-Linux ] || { curl -fsSL --retry 3 -o r.zip https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.13.0/Rhubarb-Lip-Sync-1.13.0-Linux.zip && unzip -q r.zip && rm r.zip; }
