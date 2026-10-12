@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1

rem Builds and installs the English translation of The War of Genesis II.
rem   play.bat                     downloads the game from archive.org
rem   play.bat "path\to\The War Of Genesis Complete.isz"   uses your own disc image (drag it onto this file)

py -3.12 -c "" >nul 2>&1
if errorlevel 1 (
    echo Python 3.12 is needed. Install it from https://www.python.org/downloads/ and tick "py launcher".
    goto :fail
)
if not exist "C:\Program Files\7-Zip\7z.exe" (
    echo 7-Zip is needed. Install it from https://www.7-zip.org/
    goto :fail
)
if "%WOG_DOSBOX%"=="" set "WOG_DOSBOX=%LOCALAPPDATA%\Programs\DOSBox Staging\dosbox.exe"
if not exist "%WOG_DOSBOX%" (
    echo DOSBox Staging is needed. Install it from https://www.dosbox-staging.org/
    echo (if it lives somewhere else, set WOG_DOSBOX to its dosbox.exe)
    goto :fail
)

if not exist .venv\Scripts\python.exe (
    echo Setting up Python...
    py -3.12 -m venv .venv
    if errorlevel 1 goto :fail
)
.venv\Scripts\python -m pip install -q -e .
if errorlevel 1 goto :fail

if not exist game\builds\base.zip (
    if "%~1"=="" (
        echo Downloading the game from archive.org, about 700 MB...
        .venv\Scripts\wogctl setup --download --no-core
    ) else (
        .venv\Scripts\wogctl setup --isz "%~1" --no-core
    )
    if errorlevel 1 goto :fail
)

echo Writing the English version...
.venv\Scripts\python -m wogtext build
if errorlevel 1 goto :fail
.venv\Scripts\python -m wogtext install
if errorlevel 1 goto :fail

echo.
echo Done. Start the game from the "War of Genesis II" shortcut on your desktop.
pause
exit /b 0

:fail
echo.
echo Something went wrong; see above.
pause
exit /b 1
