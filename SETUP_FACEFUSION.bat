@echo off
setlocal EnableExtensions
title FaceSwapLocal - Instalador FaceFusion
set "ROOT=%LOCALAPPDATA%\FaceSwapLocal\engines"
set "DEST=%ROOT%\FaceFusion"
echo.
echo ==== INSTALACAO DO FACEFUSION - CPU ====
where py >nul 2>nul
if errorlevel 1 (echo ERRO: instale Python 3.11 x64 com Python Launcher. & goto failed)
py -3.11 --version
if errorlevel 1 (echo ERRO: Python 3.11 x64 nao encontrado. & goto failed)
where git >nul 2>nul
if errorlevel 1 (echo ERRO: instale Git for Windows. & goto failed)
if not exist "%ROOT%" mkdir "%ROOT%"
if not exist "%DEST%\facefusion.py" (
 echo Baixando codigo oficial...
 git clone --depth 1 https://github.com/facefusion/facefusion.git "%DEST%"
 if errorlevel 1 goto failed
)
if not exist "%DEST%\.venv\Scripts\python.exe" (
 py -3.11 -m venv "%DEST%\.venv"
 if errorlevel 1 goto failed
)
"%DEST%\.venv\Scripts\python.exe" -m pip install --upgrade pip wheel
if errorlevel 1 goto failed
"%DEST%\.venv\Scripts\python.exe" -m pip install -r "%DEST%\requirements.txt"
if errorlevel 1 goto failed
echo.
echo Dependencias instaladas. Abra o FaceSwapLocal e clique em ABRIR FACEFUSION.
echo Os modelos podem ser baixados na primeira inicializacao. Reserve varios GB livres.
pause
exit /b 0
:failed
echo.
echo Instalacao incompleta. Instale os requisitos indicados e execute novamente.
pause
exit /b 1
