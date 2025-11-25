@echo off
REM Build standalone installers for DS2Deluge using PyInstaller (Windows)

echo ================================
echo DS2Deluge Installer Build Script
echo ================================
echo.

REM Check if PyInstaller is installed
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
)

REM Clean previous builds
echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Build CLI version
echo.
echo Building CLI executable...
pyinstaller ds2deluge.spec

REM Build GUI version
echo.
echo Building GUI executable...
pyinstaller ds2deluge-gui.spec

REM Create distribution folder
echo.
echo Creating distribution package...
set DIST_NAME=ds2deluge-windows
mkdir "dist\%DIST_NAME%"

REM Copy executables
copy "dist\ds2deluge.exe" "dist\%DIST_NAME%\"
copy "dist\ds2deluge-gui.exe" "dist\%DIST_NAME%\"

REM Copy README
copy README.md "dist\%DIST_NAME%\"

REM Create archive (requires 7-Zip)
cd dist
where 7z >nul 2>&1
if errorlevel 1 (
    echo.
    echo Warning: 7-Zip not found. Please manually zip the %DIST_NAME% folder.
) else (
    7z a "%DIST_NAME%.zip" "%DIST_NAME%"
    echo.
    echo Build complete: dist\%DIST_NAME%.zip
)

echo.
echo Executables are also available in: dist\
echo   - CLI: dist\ds2deluge.exe
echo   - GUI: dist\ds2deluge-gui.exe
echo.

pause
