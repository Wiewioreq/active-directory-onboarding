@echo off
setlocal EnableExtensions
cd /d "%~dp0" || goto :fail
if not exist main.py (echo main.py missing & goto :fail)
python -m PyInstaller --version >nul 2>&1 || (echo PyInstaller missing & goto :fail)
python -m PyInstaller --noconfirm --onefile --windowed --name OnboardingSystem --distpath dist_latest --workpath build_latest --specpath build_latest --add-data "ad;ad" --add-data "gui;gui" main.py
if errorlevel 1 goto :fail
echo Built dist_latest\OnboardingSystem.exe. Keep configuration beside the EXE.
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1
