#!/bin/bash
# Label Station - macOS app builder (Apple Silicon).
#
# Creates:
#   dist/Label Station.app
#   dist/LabelStation_macOS.dmg   (drag-to-Applications installer to give users)
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
VENV=".venv-mac"
DMG="dist/LabelStation_macOS.dmg"

echo "============================================="
echo "Label Station - macOS App Builder"
echo "============================================="
echo

if [ "$(uname -m)" != "arm64" ]; then
    echo "ERROR: Build on an Apple Silicon Mac."
    exit 1
fi

if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "ERROR: Python 3 was not found."
    echo "Install Python from https://www.python.org/downloads/macos/"
    exit 1
fi

if [ ! -d "$VENV" ]; then
    echo "Creating build virtual environment ($VENV)..."
    "$PYTHON" -m venv "$VENV"
fi
PY="$VENV/bin/python"

"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements.txt -r requirements-build.txt -r requirements-mac.txt

rm -rf build "dist/Label Station.app" "$DMG"

echo "Building Label Station.app..."
"$PY" -m PyInstaller --clean --noconfirm LabelStation_mac.spec
# PyInstaller leaves the unbundled folder next to the .app; only the .app is needed.
rm -rf dist/LabelStation

echo "Creating $DMG..."
STAGE="build/dmg"
rm -rf "$STAGE"
mkdir -p "$STAGE"
ditto "dist/Label Station.app" "$STAGE/Label Station.app"
ln -s /Applications "$STAGE/Applications"
ditto ma_plugins "$STAGE/grandMA3 Plugins"
cp README.md "$STAGE/README.md"
chmod -R go+rX "$STAGE"
hdiutil create -quiet -volname "Label Station" -srcfolder "$STAGE" -ov -format UDZO "$DMG"

echo
echo "============================================="
echo "BUILD COMPLETE"
echo "============================================="
echo "Test with:"
echo "  open \"dist/Label Station.app\""
echo
echo "Give users:"
echo "  $DMG"
