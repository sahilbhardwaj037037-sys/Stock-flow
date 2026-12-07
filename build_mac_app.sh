#!/usr/bin/env zsh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

ARCH="$(uname -m)"
ICONSET_DIR="/tmp/StockFlow.iconset"
ICNS_PATH="/tmp/StockFlow.icns"
ZIP_PATH="/Users/sahilbhardwaj/Downloads/StockFlow-macOS-${ARCH}-v1.1.0.zip"

if [ ! -x ".venv-build/bin/pyinstaller" ]; then
    echo "Creating .venv-build and installing PyInstaller + requirements..."
    python3 -m venv .venv-build
    .venv-build/bin/pip install --upgrade pip
    .venv-build/bin/pip install -r requirements.txt pyinstaller
fi

echo "Building StockFlow.icns from assets/icons/logo_source.png..."
rm -rf "$ICONSET_DIR" "$ICNS_PATH"
mkdir -p "$ICONSET_DIR"

sips -z 16 16     "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_16x16.png" >/dev/null
sips -z 32 32     "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_16x16@2x.png" >/dev/null
sips -z 32 32     "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_32x32.png" >/dev/null
sips -z 64 64     "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_32x32@2x.png" >/dev/null
sips -z 128 128   "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_128x128.png" >/dev/null
sips -z 256 256   "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_128x128@2x.png" >/dev/null
sips -z 256 256   "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_256x256.png" >/dev/null
sips -z 512 512   "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_256x256@2x.png" >/dev/null
sips -z 512 512   "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_512x512.png" >/dev/null
sips -z 1024 1024 "assets/icons/logo_source.png" --out "$ICONSET_DIR/icon_512x512@2x.png" >/dev/null

iconutil -c icns "$ICONSET_DIR" -o "$ICNS_PATH"

echo "Packaging Stock Flow.app with PyInstaller..."
rm -rf build dist "Stock Flow.spec"
.venv-build/bin/pyinstaller \
    --noconfirm \
    --windowed \
    --name "Stock Flow" \
    --icon "$ICNS_PATH" \
    --exclude-module config \
    --add-data "assets/icons:assets/icons" \
    --add-data "schema.sql:." \
    main.py

echo "Creating release zip at: $ZIP_PATH"
rm -f "$ZIP_PATH"
ditto -c -k --sequesterRsrc --keepParent "dist/Stock Flow.app" "$ZIP_PATH"

ls -lh "$ZIP_PATH"
