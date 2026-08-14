import os
import sys

import shutil
# --- Path Setup ---
if getattr(sys, 'frozen', False):
    APP_BASE_PATH = os.path.dirname(sys.executable)
    INTERNAL_DIR = sys._MEIPASS
    ffmpeg_exe_name = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
    FFMPEG_PATH = os.path.join(INTERNAL_DIR, 'bin', ffmpeg_exe_name)
else:
    APP_BASE_PATH = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    INTERNAL_DIR = os.path.join(APP_BASE_PATH, '_internal')
    
    # Check bundled windows ffmpeg first
    bundled_ffmpeg = os.path.join(INTERNAL_DIR, 'ffmpeg-master-latest-win64-gpl', 'bin', 'ffmpeg.exe')
    if sys.platform == 'win32' and os.path.exists(bundled_ffmpeg):
        FFMPEG_PATH = bundled_ffmpeg
    else:
        # Check system PATH or fallback to 'ffmpeg'
        FFMPEG_PATH = shutil.which('ffmpeg') or 'ffmpeg' 

COOKIES_DIR = os.path.join(APP_BASE_PATH, 'cookies')
COOKIES_FILE = os.path.join(COOKIES_DIR, 'netscape_cookies.txt')
CONFIG_FILE = os.path.join(APP_BASE_PATH, 'config.json')

# --- Portable Python Setup (for environment.py) ---
PYTHON_VERSION = "3.12.9"
PYTHON_ARCH = "amd64"
PORTABLE_RUNTIME_DIR = os.path.join(APP_BASE_PATH, "python_runtime")

# --- UI Defaults ---
DEFAULT_WINDOW_SIZE = (1650, 1200)
MIN_WINDOW_SIZE = (1200, 800)
DEFAULT_THEME = "superhero"

# --- Browsers ---
SUPPORTED_BROWSERS = ["無", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "safari"]
