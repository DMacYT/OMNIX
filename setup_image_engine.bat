@echo off
chcp 65001 >nul
title OMNIX Image Engine Setup
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] OMNIX environment not found. Run install.bat first.
  pause
  exit /b 1
)

echo ==========================================
echo       OMNIX LOCAL IMAGE ENGINE
echo ==========================================
echo.
echo This installs CUDA-enabled PyTorch and Diffusers.
echo The first image generation downloads the model (several GB).
echo Model cache will be stored inside this OMNIX folder.
echo.

set HF_HOME=%CD%\models\huggingface
set HUGGINGFACE_HUB_CACHE=%CD%\models\huggingface\hub
if not exist "%HF_HOME%" mkdir "%HF_HOME%"

echo [1/3] Updating pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error

echo.
echo [1/3] Installing CUDA PyTorch (CUDA 13.0)...
".venv\Scripts\python.exe" -m pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu130
if errorlevel 1 goto error

echo.
echo [2/3] Installing Diffusers and model libraries...
".venv\Scripts\python.exe" -m pip install --upgrade diffusers transformers accelerate safetensors "httpx2[socks]" "httpx[socks]" "requests[socks]"
if errorlevel 1 goto error

echo.
echo [3/3] Checking CUDA...
".venv\Scripts\python.exe" -c "import torch; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'Not detected')"
if errorlevel 1 goto error

echo.
echo ==========================================
echo Image Engine setup finished.
echo Restart OMNIX and open Images.
echo ==========================================
pause
exit /b 0

:error
echo.
echo [ERROR] Image Engine setup failed. Check the message above.
pause
exit /b 1
