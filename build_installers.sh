#!/bin/bash
# Build standalone installers for DS2Deluge using PyInstaller

set -e

echo "================================"
echo "DS2Deluge Installer Build Script"
echo "================================"
echo ""

# Check if PyInstaller is installed
if ! command -v pyinstaller &> /dev/null; then
    echo "PyInstaller not found. Installing..."
    pip install pyinstaller
fi

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build dist

# Build CLI version
echo ""
echo "Building CLI executable..."
pyinstaller ds2deluge.spec

# Build GUI version
echo ""
echo "Building GUI executable..."
pyinstaller ds2deluge-gui.spec

# Create distribution folder
echo ""
echo "Creating distribution package..."
DIST_NAME="ds2deluge-$(uname -s)-$(uname -m)"
mkdir -p "dist/$DIST_NAME"

# Copy executables based on platform
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    cp dist/ds2deluge "dist/$DIST_NAME/"
    cp -r dist/DS2Deluge.app "dist/$DIST_NAME/"
    echo "macOS app bundle created: dist/DS2Deluge.app"
elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    # Windows
    cp dist/ds2deluge.exe "dist/$DIST_NAME/"
    cp dist/ds2deluge-gui.exe "dist/$DIST_NAME/"
else
    # Linux
    cp dist/ds2deluge "dist/$DIST_NAME/"
    cp dist/ds2deluge-gui "dist/$DIST_NAME/"
fi

# Copy README
cp README.md "dist/$DIST_NAME/"

# Create archive
cd dist
if [[ "$OSTYPE" == "darwin"* ]] || [[ "$OSTYPE" == "linux-gnu"* ]]; then
    tar -czf "$DIST_NAME.tar.gz" "$DIST_NAME"
    echo ""
    echo "✓ Build complete: dist/$DIST_NAME.tar.gz"
else
    zip -r "$DIST_NAME.zip" "$DIST_NAME"
    echo ""
    echo "✓ Build complete: dist/$DIST_NAME.zip"
fi

echo ""
echo "Executables are also available in: dist/"
echo "  - CLI: dist/ds2deluge (or .exe on Windows)"
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "  - GUI: dist/DS2Deluge.app"
else
    echo "  - GUI: dist/ds2deluge-gui (or .exe on Windows)"
fi
