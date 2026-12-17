@echo off
REM AIMO Launcher - Windows Batch Script
REM Runs native PyInstaller --onedir build or installer

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo ==========================================
echo AIMO Launcher
echo ==========================================
echo.
echo Choose mode:
echo   1) Run installed AIMO (from Start Menu / Desktop)
echo   2) Run portable EXE (WebView only) - dist\AIMO\AIMO.exe
echo   3) Run portable EXE (Debug - console visible)
echo   4) Run portable EXE (Debug Dual - console + WebView)
echo   5) Run Installer (AIMO-Setup-x64-v2.exe)
echo   6) Build portable EXE (Release)
echo   7) Build portable EXE (Debug - console visible)
echo   8) Build portable EXE (Debug Dual - console + WebView)
echo   9) Build Installer (Inno Setup) - if build_installer.py exists
echo  10) Exit
echo.

set /p CHOICE=Enter choice [1-10]:

if "%CHOICE%"=="1" goto RUN_INSTALLED
if "%CHOICE%"=="2" goto RUN_EXE
if "%CHOICE%"=="3" goto RUN_EXE_DEBUG
if "%CHOICE%"=="4" goto RUN_EXE_DEBUG_DUAL
if "%CHOICE%"=="5" goto RUN_INSTALLER
if "%CHOICE%"=="6" goto BUILD_EXE
if "%CHOICE%"=="7" goto BUILD_EXE_DEBUG
if "%CHOICE%"=="8" goto BUILD_EXE_DEBUG_DUAL
if "%CHOICE%"=="9" goto BUILD_INSTALLER
if "%CHOICE%"=="10" goto EXIT
echo Invalid choice.
pause
goto EXIT

:RUN_INSTALLED
echo Starting installed AIMO...
start "" "AIMO"
goto EXIT

:RUN_EXE
echo Starting portable EXE (WebView only)...
if exist "dist\AIMO\AIMO.exe" (
    start "" "dist\AIMO\AIMO.exe"
) else (
    echo ERROR: Portable EXE not found. Run option 6 first.
    pause
)
goto EXIT

:RUN_EXE_DEBUG
echo Starting portable EXE (Debug - console visible)...
if exist "dist\AIMO\AIMO.exe" (
    "dist\AIMO\AIMO.exe" --debug
) else (
    echo ERROR: Portable EXE not found. Run option 7 first.
    pause
)
goto EXIT

:RUN_EXE_DEBUG_DUAL
echo Starting portable EXE (Debug Dual - console + WebView)...
if exist "dist\AIMO\AIMO.exe" (
    "dist\AIMO\AIMO.exe" --debug-dual
) else (
    echo ERROR: Portable EXE not found. Run option 8 first.
    pause
)
goto EXIT

:RUN_INSTALLER
echo Running AIMO Installer...
if exist "dist\AIMO-Setup-x64-v2.exe" (
    start "" "dist\AIMO-Setup-x64-v2.exe"
) else (
    echo ERROR: Installer not found. Run option 9 first.
    pause
)
goto EXIT

:BUILD_EXE
echo Building portable EXE (Release - WebView only)...
python build\nuitka\build_exe.py
pause
goto EXIT

:BUILD_EXE_DEBUG
echo Building portable EXE (Debug - console visible)...
python build\nuitka\build_exe.py --debug
pause
goto EXIT

:BUILD_EXE_DEBUG_DUAL
echo Building portable EXE (Debug Dual - console + WebView)...
python build\nuitka\build_exe.py --debug-dual
pause
goto EXIT

:BUILD_INSTALLER
echo Building AIMO Installer (Inno Setup)...
if exist "build\installer\build_installer.py" (
    python build\installer\build_installer.py
) else (
    echo ERROR: build_installer.py not found. Installer build not available.
)
pause
goto EXIT

:EXIT
exit /b