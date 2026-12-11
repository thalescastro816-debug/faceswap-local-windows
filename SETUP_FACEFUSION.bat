@echo off
setlocal
title FaceSwapLocal - Instalar FaceFusion
set "ROOT=%LOCALAPPDATA%\FaceSwapLocal\engines"
set "DEST=%ROOT%\FaceFusion"
if not exist "%ROOT%" mkdir "%ROOT%"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher nao encontrado. Instale Python 3.11 x64 e tente novamente.
  pause
  exit /b 1
)
py -3.11 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 x64 nao encontrado. Instale-o antes de continuar.
  pause
  exit /b 1
)
if not exist "%DEST%\facefusion.py" (
  where git >nul 2>nul
  if errorlevel 1 (
    echo Git nao encontrado. Instale Git for Windows e tente novamente.
    pause
    exit /b 1
  )
  git clone https://github.com/facefusion/facefusion.git "%DEST%"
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
echo Instalacao de dependencias concluida.
echo Abra o FaceSwapLocal, clique em Configurar FaceFusion e selecione:
echo %DEST%
echo A primeira inicializacao pode baixar modelos e levar algum tempo.
pause
exit /b 0
:failed
echo.
echo A instalacao falhou. Consulte a mensagem acima e tente novamente.
pause
exit /b 1
