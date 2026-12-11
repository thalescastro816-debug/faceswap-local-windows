@echo off
setlocal
title FaceSwapLocal - Instalar VisoMaster NVIDIA
where nvidia-smi >nul 2>nul
if errorlevel 1 (
  echo VisoMaster nao sera instalado neste computador.
  echo O pacote enviado requer NVIDIA CUDA; Intel UHD nao oferece esse backend CUDA.
  echo Este notebook nao atende aos requisitos do motor.
  pause
  exit /b 2
)
where conda >nul 2>nul
if errorlevel 1 (
  echo Conda nao encontrado. Instale Miniconda ou Anaconda e tente novamente.
  pause
  exit /b 1
)
set "ROOT=%LOCALAPPDATA%\FaceSwapLocal\engines"
set "DEST=%ROOT%\VisoMaster"
if not exist "%ROOT%" mkdir "%ROOT%"
if not exist "%DEST%\main.py" (
  git clone https://github.com/visomaster/VisoMaster.git "%DEST%"
  if errorlevel 1 goto failed
)
conda create -n visomaster python=3.10.13 -y
if errorlevel 1 goto failed
conda install -n visomaster -c nvidia/label/cuda-12.4.1 cuda-runtime -y
if errorlevel 1 goto failed
conda install -n visomaster -c conda-forge cudnn scikit-image -y
if errorlevel 1 goto failed
conda run -n visomaster pip install -r "%DEST%\requirements_cu124.txt"
if errorlevel 1 goto failed
conda run -n visomaster python "%DEST%\download_models.py"
if errorlevel 1 goto failed
echo.
echo Dependencias e modelos principais instalados.
echo IMPORTANTE: baixe tambem os assets da release indicada no README do VisoMaster
echo e extraia-os na pasta dependencies do VisoMaster.
echo Depois configure a pasta no FaceSwapLocal.
pause
exit /b 0
:failed
echo.
echo A instalacao falhou. Consulte a mensagem acima e tente novamente.
pause
exit /b 1
