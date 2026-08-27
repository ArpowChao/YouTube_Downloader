#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

# Priority: .venv -> venv -> python_runtime -> python3 -> python
if [ -f ".venv/bin/python" ]; then
    PYTHON_CMD=".venv/bin/python"
elif [ -f "venv/bin/python" ]; then
    PYTHON_CMD="venv/bin/python"
elif [ -f "python_runtime/bin/python" ]; then
    PYTHON_CMD="python_runtime/bin/python"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "[錯誤] 找不到 Python！請先建立 .venv 或安裝 Python 3。"
    exit 1
fi

echo "正在啟動 YouTube 下載器 (Web 介面)..."
exec "$PYTHON_CMD" web_main.py "$@"

