@echo off
title J.A.R.V.I.S. 
color 0B


echo    INITIALIZING J.A.R.V.I.S. PROTOCOL

echo.

:: Automatically get the current folder path
cd /d "%~dp0"

echo [System] Waking holographic interface...
:: This opens the HTML file in your default web browser


echo [System] Connecting to Gemini Neural Network...
:: Activate the virtual environment
call .venv\Scripts\activate.bat

:: Start the Python backend
python jarvis_backend.py

pause