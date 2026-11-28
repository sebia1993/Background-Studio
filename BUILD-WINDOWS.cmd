@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
echo Background Studio - Windows x64 QA candidate builder
echo Requires Python 3.12 x64 and internet for build dependencies.
echo The resulting candidate EXE does not require Python or Photoshop to be installed.
where py.exe >nul 2>&1
if errorlevel 1 goto no_python
py -3.12 -c "import sys,platform;sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 and platform.machine().upper() in ('AMD64','X86_64') else 1)"
if errorlevel 1 goto no_python
for /f %%I in ('py -3.12 -c "import uuid; print(uuid.uuid4().hex[:12])"') do set "BUILD_ID=%%I"
if not defined BUILD_ID goto failed
set "BUILD_ENV=%CD%\.venv-build-%BUILD_ID%"
set "OUTPUT=%CD%\dist\windows-candidate-%BUILD_ID%"
py -3.12 -m venv "%BUILD_ENV%"
if errorlevel 1 goto failed
"%BUILD_ENV%\Scripts\python.exe" -m pip install -r "%CD%\packaging\requirements-windows.txt"
if errorlevel 1 goto failed
"%BUILD_ENV%\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
"%BUILD_ENV%\Scripts\python.exe" "%CD%\tools\build_windows.py" --output "%OUTPUT%"
if errorlevel 1 goto failed
if not exist "%OUTPUT%\BackgroundStudio-QA-candidate.zip" goto failed
echo.
echo Candidate package created. Manual Windows QA and license review are pending.
echo "%OUTPUT%\BackgroundStudio-QA-candidate.zip"
explorer "%OUTPUT%"
pause
exit /b 0
:no_python
echo Python 3.12 x64 with the Windows py launcher is required for the BUILD machine.
echo Install from https://www.python.org/downloads/ and run this again.
pause
exit /b 2
:failed
echo.
echo Candidate build failed. No final release approved. Review the output above.
pause
exit /b 1
