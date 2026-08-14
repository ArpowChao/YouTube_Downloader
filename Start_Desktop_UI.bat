@echo off
setlocal
cd /d "%~dp0"
if not exist ".\python_runtime\python.exe" (
    echo [錯誤] 找不到可攜式 Python 環境！
    echo 請先確認是否已完成環境設定。
    pause
    exit /b
)
echo 正在啟動 YouTube 視窗版下載器...
set TCL_LIBRARY=%~dp0python_runtime\tcl\tcl8.6
set TK_LIBRARY=%~dp0python_runtime\tcl\tk8.6
set PATH=%~dp0python_runtime;%PATH%
".\python_runtime\python.exe" "Youtube_Downloader.py"
pause
