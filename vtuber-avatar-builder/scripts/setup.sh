#!/usr/bin/env bash
# 처음 한 번: 파이썬 가상환경과 모델 준비. 사용: bash setup.sh [--no-upscale]
#  - 필수: numpy, opencv, pillow, onnxruntime + 애니 캐릭터 분할 모델(isnet-anime, 약 170MB)
#  - 선택: torch(CPU) + spandrel + Real-ESRGAN 애니 업스케일 모델(약 18MB) — 제미나이 결과(약 900px)를 선명하게 키움
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"; VENV="$DIR/.venv"; MODELS="$DIR/models"; mkdir -p "$MODELS"
if [ ! -x "$VENV/bin/python" ]; then python3 -m venv "$VENV"; fi
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q numpy opencv-python-headless pillow onnxruntime
if [ ! -s "$MODELS/isnet-anime.onnx" ]; then
  echo "애니 분할 모델 받는 중…"; curl -fL -o "$MODELS/isnet-anime.onnx" https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx
fi
if [ "$1" != "--no-upscale" ]; then
  "$VENV/bin/pip" install -q torch torchvision --index-url https://download.pytorch.org/whl/cpu || echo "torch 설치 실패 → 업스케일 없이 진행 가능"
  "$VENV/bin/pip" install -q spandrel --no-deps || true
  "$VENV/bin/pip" install -q safetensors einops || true
  if [ ! -s "$MODELS/RealESRGAN_x4plus_anime_6B.pth" ]; then
    echo "업스케일 모델 받는 중…"; curl -fL -o "$MODELS/RealESRGAN_x4plus_anime_6B.pth" https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth || echo "업스케일 모델을 받지 못함 → 보간으로 대체"
  fi
fi
"$VENV/bin/python" -c "import cv2, numpy, PIL, onnxruntime; print('준비 완료:', '$VENV/bin/python')"
