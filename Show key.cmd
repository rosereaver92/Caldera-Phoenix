@echo off
setlocal
if not exist "%LOCALAPPDATA%\Caldera-Qwen4\local.key" (
    echo Start the model to generate a local API key.
    pause
    exit /b 1
)
start "" "%SystemRoot%\System32\notepad.exe" "%LOCALAPPDATA%\Caldera-Qwen4\local.key"
