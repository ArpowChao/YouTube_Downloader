# YouTube Downloader (雙介面影音下載器)

基於 `yt-dlp` 打造的現代化 YouTube 影音下載工具，支援 **桌面 GUI (ttkbootstrap)** 與 **本地網頁介面 (Flask Web UI)**，並完美相容 **Windows** 與 **macOS / Linux**。

---

## 🌟 功能特色

- 🎨 **雙介面支援**：可使用桌面視窗程式或瀏覽器 Web 介面操作。
- ⚡ **yt-dlp 核心**：支援單曲、播放清單解析與批次下載。
- 🎵 **影音格式彈性**：支援高畫質影片下載、自動影音合併 (需 FFmpeg) 或純音訊轉檔 (MP3/M4A)。
- 🍪 **瀏覽器 Cookie 整合**：支援讀取本機瀏覽器 Cookie 或手動匯入，以解析年齡限制與會員專屬內容。
- 🔄 **跨平台相容**：Windows 與 macOS / Linux 原生相容。

---

## 🚀 快速開始

### 1. 安裝前置需求

#### macOS / Linux
```bash
# 透過 Homebrew 安裝 ffmpeg 與 python-tk
brew install ffmpeg python-tk python
```

#### Windows
- 需安裝 [Python 3.10+](https://www.python.org/downloads/)
- 需安裝 [FFmpeg](https://ffmpeg.org/download.html) 並加入系統 PATH（若已有可略過）

---

### 2. 安裝 Python 依賴

```bash
git clone https://github.com/ArpowChao/YouTube_Downloader.git
cd YouTube_Downloader

pip install -r requirements.txt
```

---

### 3. 啟動方式

#### 🌐 方式 A：網頁版介面 (Web UI)
- **Windows**: 執行 `Start_Web_UI.bat` 或在終端機輸入 `python web_main.py`
- **macOS / Linux**: 執行 `./Start_Web_UI.sh` 或在終端機輸入 `python3 web_main.py`
- 瀏覽器將自動開啟 `http://127.0.0.1:54321`

#### 🖥️ 方式 B：桌面版介面 (Desktop GUI)
- **Windows**: 執行 `Start_Desktop_UI.bat` 或在終端機輸入 `python main.py`
- **macOS / Linux**: 執行 `./Start_Desktop_UI.sh` 或在終端機輸入 `python3 main.py`

---

## 📁 專案架構

```text
YouTube_Downloader/
├── src/
│   ├── core/          # 核心下載與環境管理 (yt-dlp, ffmpeg)
│   ├── models/        # 設定檔與資料模型
│   ├── ui/            # Tkinter 桌面介面元件
│   ├── utils/         # 常數與日誌工具
│   └── web/           # Flask Web 介面 (模板與靜態資源)
├── main.py            # 桌面版入口
├── web_main.py        # 網頁版入口
├── requirements.txt   # Python 依賴清單
├── Start_Desktop_UI.* # 桌面版啟動腳本 (.bat / .sh)
└── Start_Web_UI.*     # 網頁版啟動腳本 (.bat / .sh)
```

---

## 🔒 隱私與安全性注意
- 本專案預設已將使用者的個人 Cookie (`cookies/`)、下載檔案 (`YT_download/`) 與本地設定檔 (`config.json`) 列入 `.gitignore`，不會上傳任何私人資訊至 GitHub。
