#!/bin/bash
set -e

cd "$(dirname "$0")/.."

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name FACTUR \
  --collect-all reportlab \
  --collect-all PySide6 \
  main.py

echo "Aplicación creada en dist/FACTUR.app"
