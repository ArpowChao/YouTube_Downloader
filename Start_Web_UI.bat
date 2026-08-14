@echo off
setlocal
cd /d "%~dp0"

set PYTHON_CMD=

if exist ".\.venv\Scripts\python.exe" (
    set "PYTHON_CMD=.\.venv\Scripts\python.exe"
) else if exist ".\venv\Scripts\python.exe" (
    set "PYTHON_CMD=.\venv\Scripts\python.exe"
) else if exist ".\python_runtime\python.exe" (
    set "PYTHON_CMD=.\python_runtime\python.exe"
    set TCL_LIBRARY=%~dp0python_runtime\tcl\tcl8.6
    set TK_LIBRARY=%~dp0python_runtime\tcl\tk8.6
    set PATH=%~dp0python_runtime;%PATH%
) else (
    where python >nul 2>nul
    if %ERRORLEVEL% equ 0 (
        set "PYTHON_CMD=python"
    ) else (
        echo [錯誤] 找不到 Python 環境！
        echo 請先建立 .venv 或安裝 Python 3。
        pause
        exit /b 1
    )
)

echo 正在啟動 YouTube Web 下載器...
"%PYTHON_CMD%" "web_main.py"
if %ERRORLEVEL% neq 0 pause
