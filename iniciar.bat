@echo off
rem Abre o OSLO Video Editor. Na primeira vez, baixa o que falta: uv, Python, ffmpeg e bibliotecas.
chcp 65001 >nul
cd /d "%~dp0editor"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>nul || powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
uv run --script server.py
pause
