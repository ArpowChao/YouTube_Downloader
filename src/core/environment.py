import os
import sys
import subprocess
import shutil
import logging
from src.utils.constants import PYTHON_VERSION, PORTABLE_RUNTIME_DIR

logger = logging.getLogger("YouTubeDownloader")

class EnvironmentManager:
    @staticmethod
    def is_portable_mode():
        """Detect if running in the custom portable environment we built."""
        # Simple check: is there a 'python_runtime' folder nearby and are we using it?
        # Or just check if we are frozen vs script.
        # But setup_portable.py builds a runtime. 
        # If we are running FROM that runtime, sys.executable will be inside it.
        return "python_runtime" in sys.executable

    @staticmethod
    def get_python_exe():
        if EnvironmentManager.is_portable_mode():
            return sys.executable
        
        # If not running inside it, maybe we are the setup script or external
        # Check if portable runtime exists
        portable_exe = os.path.join(PORTABLE_RUNTIME_DIR, "python.exe")
        if os.path.exists(portable_exe):
            return portable_exe
        
        return sys.executable

    @staticmethod
    def update_dependencies(callback_print=None):
        """
        Updates core dependencies: yt-dlp, pycryptodomex.
        """
        python_exe = EnvironmentManager.get_python_exe()
        
        def log(msg):
            logger.info(msg)
            if callback_print: callback_print(msg)

        log("🚀 正在檢查並更新核心組件 (yt-dlp, pycryptodomex)...")
        
        try:
            # Upgrade dependencies (including build backend 'hatchling' for yt-dlp)
            cmd_deps = [python_exe, "-m", "pip", "install", "--upgrade", "pycryptodomex", "hatchling"]
            cmd_ytdlp = [python_exe, "-m", "pip", "install", "--upgrade", "https://github.com/yt-dlp/yt-dlp/archive/master.zip"]
            
            startupinfo = None
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            # 1. Update Deps (Crucial: hatchling is needed to build yt-dlp from source)
            subprocess.run(cmd_deps, capture_output=True, startupinfo=startupinfo)
            
            # 2. Update yt-dlp from Master
            process = subprocess.run(
                cmd_ytdlp, 
                capture_output=True, 
                text=True, 
                startupinfo=startupinfo
            )
            
            if process.returncode == 0:
                log("✅ 核心組件更新成功！")
                return True, "更新成功"
            else:
                err = f"更新失敗: {process.stderr}"
                log(f"❌ {err}")
                return False, err
        except Exception as e:
            err = f"執行異常: {e}"
            log(f"❌ {err}")
            return False, err

    @staticmethod
    def unlock_browsers(callback_print=None):
        """
        Kills browser processes to unlock DB files across platforms.
        """
        def log(msg):
            logger.info(msg)
            if callback_print: callback_print(msg)
            
        log("⚠️ 正在嘗試解除瀏覽器鎖定 (強制關閉瀏覽器)...")
        
        if sys.platform == 'win32':
            browsers = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe"]
            for b in browsers:
                try:
                    subprocess.run(["taskkill", "/F", "/IM", b, "/T"], capture_output=True)
                except: pass
        elif sys.platform == 'darwin':
            browsers = ["Google Chrome", "Microsoft Edge", "firefox", "Brave Browser", "Safari", "Opera", "Vivaldi"]
            for b in browsers:
                try:
                    subprocess.run(["killall", b], capture_output=True)
                except: pass
        else:
            browsers = ["chrome", "chromium", "firefox", "brave", "edge", "opera", "vivaldi"]
            for b in browsers:
                try:
                    subprocess.run(["pkill", "-f", b], capture_output=True)
                except: pass
            
        log("✅ 指令已發送。若瀏覽器已關閉，請重新嘗試分析。")

    @staticmethod
    def clear_cache(callback_print=None):
        python_exe = EnvironmentManager.get_python_exe()
        
        def log(msg):
            logger.info(msg)
            if callback_print: callback_print(msg)
            
        log("正在清除 yt-dlp 快取...")
        try:
            subprocess.run([python_exe, "-m", "yt_dlp", "--rm-cache-dir"], capture_output=True)
            log("✅ 快取已清除。")
        except Exception as e:
             log(f"❌ 清除失敗: {e}")
