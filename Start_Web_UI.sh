#!/usr/bin/env bash
cd "$(dirname "$0")"

# Check for python3
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo "[錯誤] 找不到 Python！請先安裝 Python 3。"
    exit 1
fi

echo "正在啟動 YouTube 下載器 (Web 介面)..."
$PYTHON_CMD web_main.py
