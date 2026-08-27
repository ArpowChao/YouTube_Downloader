@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\python.exe" goto :USE_DOTVENV
if exist "%~dp0venv\Scripts\python.exe" goto :USE_VENV
if exist "%~dp0python_runtime\python.exe" goto :USE_PORTABLE

where python >nul 2>nul
if %ERRORLEVEL% equ 0 goto :USE_SYSTEM_PYTHON

where py >nul 2>nul
if %ERRORLEVEL% equ 0 goto :USE_SYSTEM_PY

echo [錯誤] 找不到 Python 環境！
echo 請先建立 .venv 或安裝 Python 3。
pause
exit /b 1

:USE_DOTVENV
set "PYTHON_CMD=%~dp0.venv\Scripts\python.exe"
goto :RUN

:USE_VENV
set "PYTHON_CMD=%~dp0venv\Scripts\python.exe"
goto :RUN

:USE_PORTABLE
set "PYTHON_CMD=%~dp0python_runtime\python.exe"
set "TCL_LIBRARY=%~dp0python_runtime\tcl\tcl8.6"
set "TK_LIBRARY=%~dp0python_runtime\tcl\tk8.6"
set "PATH=%~dp0python_runtime;%PATH%"
goto :RUN

:USE_SYSTEM_PYTHON
set "PYTHON_CMD=python"
goto :RUN

:USE_SYSTEM_PY
set "PYTHON_CMD=py"
goto :RUN

:RUN
echo 正在啟動 YouTube Web 下載器...
"%PYTHON_CMD%" "%~dp0web_main.py"
if %ERRORLEVEL% neq 0 pause
