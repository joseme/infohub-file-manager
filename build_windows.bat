@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    if exist "venv" (
        echo El entorno virtual existente no es valido para Windows, recreando...
        rmdir /s /q venv
    )
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: no se pudo crear el entorno virtual. Verifica que Python este instalado y en el PATH.
        exit /b 1
    )
)

call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: no se pudo activar el entorno virtual.
    exit /b 1
)

python -m pip install --upgrade pip
rem Versiones fijadas en requirements.txt y requirements-build.txt
python -m pip install -r requirements-build.txt
if errorlevel 1 (
    echo ERROR: fallo la instalacion de dependencias.
    exit /b 1
)

python -m PyInstaller build.spec --clean
if errorlevel 1 (
    echo ERROR: fallo la compilacion con PyInstaller.
    exit /b 1
)

rem El ejecutable sirve assets\ desde su propia carpeta (BASE_DIR en config_manager.py)
if exist "dist\assets" rmdir /s /q "dist\assets"
xcopy /e /i /q assets "dist\assets" >nul

rem Instalador (Inno Setup 7): dist\instaladores\infohub-file-manager-setup.exe.
rem VERSION llega por el entorno (p. ej. set VERSION=1.5.0); si no, 0.0.0.
if not defined VERSION set VERSION=0.0.0
if "%VERSION:~0,1%"=="v" set VERSION=%VERSION:~1%
set ISCC=
where ISCC.exe >nul 2>nul && set ISCC=ISCC.exe
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not defined ISCC (
    echo ERROR: no se encontro Inno Setup 7 ^(ISCC.exe^). Instalalo desde https://jrsoftware.org/isdl.php
    exit /b 1
)
"%ISCC%" /Q /DAppVersion=%VERSION% packaging\windows\infohub-file-manager.iss
if errorlevel 1 (
    echo ERROR: fallo el instalador de Inno Setup.
    exit /b 1
)

rem Suma SHA-256 (la verifica instalar.ps1) y el script del comando del piloto.
powershell -NoProfile -Command "$h=(Get-FileHash -Algorithm SHA256 'dist\instaladores\infohub-file-manager-setup.exe').Hash.ToLower(); [IO.File]::WriteAllText('dist\instaladores\infohub-file-manager-setup.exe.sha256', $h + '  infohub-file-manager-setup.exe' + [char]10)"
copy /y packaging\instalar.ps1 dist\instaladores\ >nul

echo.
echo Build OK: dist\infohub-file-manager.exe
echo Instalador: dist\instaladores\infohub-file-manager-setup.exe ^(v%VERSION%^)
endlocal
