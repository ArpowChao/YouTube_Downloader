import os
import sys
import shutil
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

    @staticmethod
    def get_js_runtime_options() -> Dict:
        """
        Locates a supported JS runtime (Node.js, Deno, Bun) and returns
        the dict formatted for yt-dlp params['js_runtimes'].
        """
        base_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.getcwd()
        portable_node = os.path.join(base_dir, 'nodejs_runtime', 'node.exe' if sys.platform == 'win32' else 'node')
        if os.path.exists(portable_node):
            logger.info(f"JS Engine: Using portable Node.js ({portable_node})")
            return {'node': {'path': portable_node}}

        system_node = shutil.which('node')
        if not system_node and sys.platform == 'win32':
            default_node = r"C:\Program Files\nodejs\node.exe"
            if os.path.exists(default_node):
                system_node = default_node
        if system_node and os.path.exists(system_node):
            logger.info(f"JS Engine: Using system Node.js ({system_node})")
            return {'node': {'path': system_node}}

        deno = shutil.which('deno')
        if deno and os.path.exists(deno):
            logger.info(f"JS Engine: Using system Deno ({deno})")
            return {'deno': {'path': deno}}

        bun = shutil.which('bun')
        if bun and os.path.exists(bun):
            logger.info(f"JS Engine: Using system Bun ({bun})")
            return {'bun': {'path': bun}}

        logger.warning("JS Engine: 未找到 Node.js / Deno 等 JS 引擎，部分影片可能受限。")
        return {}

    @staticmethod
    def get_client_extractor_args(client_mode: str = "auto") -> Dict:
        """
        Configures player clients via extractor_args.
        mweb + android + web yields optimal format extraction and avoids 403.
        """
        mode = (client_mode or "auto").lower().strip()
        if mode == "auto" or not mode:
            return {'youtube': {'player_client': ['mweb', 'android', 'web']}}
        else:
            return {'youtube': {'player_client': [mode]}}

    def get_cookie_options(self, browser: str, profile: str, manual_path: Optional[str] = None) -> Dict:
        options = {}
        if manual_path and os.path.exists(manual_path):
            options['cookiefile'] = manual_path
            logger.info("Using manual cookie file.")
        elif browser and browser != "無":
            options['cookiesfrombrowser'] = (browser, profile)
            logger.info(f"Using cookies from {browser} ({profile}).")
        else:
            if os.path.exists(COOKIES_FILE) and os.path.getsize(COOKIES_FILE) > 50:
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
            'extractor_args': self.get_client_extractor_args("auto"),
        }
        
        js_opts = self.get_js_runtime_options()
        if js_opts:
            ydl_opts['js_runtimes'] = js_opts
        
        if user_agent:
             ydl_opts['user_agent'] = user_agent
             logger.info(f"Using Web UI User-Agent: {user_agent[:40]}...")
        
        cookie_opts = self.get_cookie_options(browser, profile, manual_cookie)
        ydl_opts.update(cookie_opts)

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if info.get('_type') == 'playlist':
                logger.info(f"Playlist detected: {info.get('title')}")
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
            'extractor_args': self.get_client_extractor_args(options.client),
        }
        
        js_opts = self.get_js_runtime_options()
        if js_opts:
            ydl_opts['js_runtimes'] = js_opts
        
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
        
        # Client specific throttling protections
        client_mode = options.client.lower()
        if client_mode in ['android', 'ios']:
            ydl_opts['concurrent_fragment_downloads'] = 1

        total = len(tasks)
        for i, item in enumerate(tasks, 1):
            if self._cancel_requested:
                logger.warning("Download cancelled by user.")
                break
                
            custom_title = item.get('title')
            url = item.get('url')
            
            if custom_title:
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
