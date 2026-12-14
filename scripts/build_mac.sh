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
  --icon app/assets/icons/factur-mac-icon.icns \
  --osx-bundle-identifier app.factur.desktop \
  --collect-all reportlab \
  --add-data "app/assets/icons/factur-mac-icon.png:app/assets/icons" \
  --add-data "app/assets/icons/chevron-down.png:app/assets/icons" \
  main.py

mkdir -p dist/FACTUR-dmg-root
rm -rf dist/FACTUR-dmg-root/FACTUR.app
ditto dist/FACTUR.app dist/FACTUR-dmg-root/FACTUR.app
ln -sfn /Applications dist/FACTUR-dmg-root/Applications
hdiutil create \
  -volname FACTUR \
  -srcfolder dist/FACTUR-dmg-root \
  -ov \
  -format UDZO \
  dist/FACTUR-mac.dmg
rm -rf dist/FACTUR-dmg-root

echo "Aplicación creada en dist/FACTUR.app"
echo "Disco de instalación creado en dist/FACTUR-mac.dmg"
