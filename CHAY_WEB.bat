@echo off
chcp 65001 >nul
title Website Gioi Thieu Viec Lam va Thuc Tap CNTT - STIN2302_40
cd /d "%~dp0"
if exist "C:\Program Files\Python314\python.exe" (
    "C:\Program Files\Python314\python.exe" app.py
) else (
    python app.py
)
pause
