@echo off
setlocal
cd /d "%~dp0"
if not defined VSCMD_VER if not exist "target\ham34\vodka.exe" (
    for /f "tokens=*" %%I in ('call "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath') do call "%%I\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
)
set "HAM_PYTHON=%LocalAppData%\Programs\Python\Python312\python.exe"
if not exist "%HAM_PYTHON%" set "HAM_PYTHON=%UserProfile%\AppData\Local\Programs\Python\Python312\python.exe"
if not exist "%HAM_PYTHON%" (
    echo Instale Python 3.12 x64 para o usuario atual no caminho padrao.
    pause
    exit /b 1
)
"%HAM_PYTHON%" -I -B scripts\ham_install.py
if errorlevel 1 (
    echo Falha na preparacao. Confira os requisitos no README.md.
    pause
    exit /b 1
)
echo Pronto. Selecione 60 ou 61 no painel.
start "" "%~dp0HAM-VODKA-Lite.exe"
