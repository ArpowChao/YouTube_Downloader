import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
import logging
from typing import List, Optional, Callable, Dict
import yt_dlp
from yt_dlp.utils import DateRange

# Ensure Node.js is in PATH for PhantomJS/JS Interp
if sys.platform == 'win32':
    node_path = r"C:\Program Files\nodejs"
    if os.path.exists(node_path) and node_path not in os.environ.get('PATH', ''):
        os.environ['PATH'] += os.pathsep + node_path
else:
    for node_dir in ["/opt/homebrew/bin", "/usr/local/bin"]:
        if os.path.exists(node_dir) and node_dir not in os.environ.get('PATH', ''):
            os.environ['PATH'] += os.pathsep + node_dir

from src.utils.logger import get_logger, UILogHandler
from src.models.video_info import VideoInfo, DownloadTaskOptions
from src.utils.constants import FFMPEG_PATH, COOKIES_FILE
from src.core.environment import EnvironmentManager

logger = logging.getLogger("YouTubeDownloader")

class YtdlpLoggerAdapter:
    """Adapts yt-dlp logging to our standard logger."""
    def debug(self, msg):
        if msg.startswith('[debug] '): return
        logger.debug(msg)

    def info(self, msg):
        logger.info(msg, extra={'status': True}) 

    def warning(self, msg):
        logger.warning(f"Warning: {msg}")

    def error(self, msg):
        if "Could not copy Chrome cookie database" in msg:
            logger.error("🛑 錯誤：Chrome Cookie 檔案被鎖定。")
            logger.error("👉 請【完全關閉 Chrome】或點擊左下角的【解鎖瀏覽器】按鈕再試。")
        else:
            logger.error(f"Error: {msg}")

class DownloaderService:
    def __init__(self):
        self._cancel_requested = False

    def get_cookie_options(self, browser: str, profile: str, manual_path: Optional[str] = None) -> Dict:
        options = {}
        if manual_path and os.path.exists(manual_path):
            options['cookiefile'] = manual_path
            logger.info("Using manual cookie file.")
        elif browser and browser != "無":
            options['cookiesfrombrowser'] = (browser, profile)
            logger.info(f"Using cookies from {browser} ({profile}).")
        else:
            if os.path.exists(COOKIES_FILE):
                options['cookiefile'] = COOKIES_FILE
                logger.info("Using cached cookies.txt")
        return options

    def analyze_url(self, url: str, browser: str, profile: str, manual_cookie: Optional[str] = None, user_agent: Optional[str] = None) -> List[Dict]:
        """
        Returns a list of raw entries from yt-dlp extract_info.
        """
        try:
            import yt_dlp.version
            ver = yt_dlp.version.__version__
        except:
            ver = "Unknown"
        logger.info(f"Analyzing: {url} (yt-dlp version: {ver})...")
        
        ydl_opts = {
            'quiet': True,
            'noplaylist': True, 
            'extract_flat': 'in_playlist',
            'logger': YtdlpLoggerAdapter(),
        }
        
        if user_agent:
             ydl_opts['user_agent'] = user_agent
             logger.info(f"Using Web UI User-Agent: {user_agent[:40]}...")
        
        cookie_opts = self.get_cookie_options(browser, profile, manual_cookie)
        ydl_opts.update(cookie_opts)

        # Smart Client Selection: Use Android only if NO cookies are present
        if not cookie_opts:
            ydl_opts['client'] = 'android'

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if info.get('_type') == 'playlist':
                logger.info(f"Playlist detected: {info.get('title')}")
                # If flat extracted, we have entries.
                return info
            else:
                logger.info(f"Video detected: {info.get('title')}")
                return info

    def download_videos(self, tasks: List[Dict], options: DownloadTaskOptions, progress_hook: Callable):
        """
        tasks: list of {'url': str, 'title': str}
        """
        logger.info(f"Starting batch download of {len(tasks)} items.")
        
        # Prepare common options
        v_id = options.video_format_id.split(' ')[0]
        a_id = options.audio_format_id.split(' ')[0]
        
        ydl_opts = {
            'ffmpeg_location': FFMPEG_PATH,
            'logger': YtdlpLoggerAdapter(),
            'progress_hooks': [progress_hook],
            'noplaylist': True,
        }
        
        if options.user_agent:
            ydl_opts['user_agent'] = options.user_agent
            logger.info(f"Using Web UI User-Agent for Download: {options.user_agent[:40]}...")
        
        # Format selection
        if options.audio_only:
            ydl_opts['format'] = a_id
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        else:
            ydl_opts['format'] = f"{v_id}+{a_id}/best"
            if options.merge_output:
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                }]

        ydl_opts.update(self.get_cookie_options(options.browser, options.profile, options.cookie_file))
        
        # Client Selection Logic
        client_mode = options.client.lower()
        if client_mode != 'auto' and client_mode:
            # User forced specific client
            ydl_opts['client'] = client_mode
            logger.info(f"Forcing client: {client_mode}")
            
            # Throttling protection for mobile clients
            if client_mode in ['android', 'ios']:
                ydl_opts['concurrent_fragment_downloads'] = 1
        else:

            # Auto / Smart Mode
            portable_node = os.path.join(os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd(), 'nodejs_runtime', 'node.exe')
            system_node = r"C:\Program Files\nodejs\node.exe"
            
            node_exe = None
            if os.path.exists(portable_node):
                node_exe = portable_node
                logger.info(f"Auto Mode: Detected Portable Node.js at {node_exe}")
            elif os.path.exists(system_node):
                node_exe = system_node
                logger.info(f"Auto Mode: Detected System Node.js at {node_exe}")

            if node_exe:
                # If Node.js is available, use it to solve challenges (mimic Web Browser)
                # We do NOT set 'client' here, letting it default to 'web' (standard browser behavior)
                ydl_opts['js_runtimes'] = {'node': {'args': [node_exe]}}
                logger.info(f"Auto Mode: Enabled JS Engine.")
            else:
                # Fallback: If no JS runtime, use iOS client which is robust against 403s without JS
                ydl_opts['client'] = 'ios'
                ydl_opts['concurrent_fragment_downloads'] = 1
                logger.info("Auto Mode: Node.js not found. Fallback to 'iOS' client.")

        total = len(tasks)
        for i, item in enumerate(tasks, 1):
            if self._cancel_requested:
                logger.warning("Download cancelled by user.")
                break
                
            custom_title = item.get('title')
            url = item.get('url')
            
            # Sanitize filename handling is done by yt-dlp mostly, but we set outtmpl
            # If custom title is provided, use it. Otherwise use default template.
            if custom_title:
                # We need to escape custom_title or trust yt-dlp to handle common chars. 
                # Better: allow yt-dlp to fill extension.
                # Note: 'outtmpl' keys: 'default' or specific.
                ydl_opts['outtmpl'] = os.path.join(options.path, f"{custom_title}.%(ext)s")
            else:
                ydl_opts['outtmpl'] = os.path.join(options.path, "%(title)s.%(ext)s")

            logger.info(f"Processing ({i}/{total}): {custom_title or url}")
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
            except Exception as e:
                logger.error(f"Failed to download {url}: {e}")

        logger.info("All tasks completed.")

    def update_json_cookies(self, json_data):
        try:
            with open(COOKIES_FILE, 'w', encoding='utf-8') as f:
                f.write("# Netscape HTTP Cookie File\n")
                for e in json_data:
                    dom = e['domain'] if e['domain'].startswith('.') else f".{e['domain']}"
                    secure = 'TRUE' if e.get('secure') else 'FALSE'
                    exp = int(e.get('expirationDate', 0))
                    f.write(f"{dom}\tTRUE\t{e['path']}\t{secure}\t{exp}\t{e['name']}\t{e['value']}\n")
            logger.info("Successfully converted JSON to cookies.txt")
            return True
        except Exception as e:
            logger.error(f"Cookie conversion failed: {e}")
            return False
