@echo off
setlocal
title FaceSwapLocal - VisoMaster NVIDIA
where nvidia-smi >nul 2>nul
if errorlevel 1 (
  echo VisoMaster nao sera instalado neste computador.
  echo O pacote enviado requer NVIDIA CUDA; Intel UHD nao oferece esse backend CUDA.
  echo Use FaceFusion em CPU ou execute VisoMaster em outro computador com GPU NVIDIA compativel.
  pause
  exit /b 2
)
echo Este instalador requer Conda, CUDA 12.4 e drivers NVIDIA compativeis.
echo Consulte THIRD_PARTY_ENGINES.md antes de prosseguir.
pause
exit /b 0
