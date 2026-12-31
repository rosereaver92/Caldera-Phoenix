@echo off
setlocal
python -I -B "%~dp0review_window.py"
if errorlevel 1 pause
