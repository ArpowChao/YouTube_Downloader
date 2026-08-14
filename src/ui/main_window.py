import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
import threading
import queue

# Components
from src.ui.components.settings_panel import SettingsPanel
from src.ui.components.playlist_panel import PlaylistPanel
from src.ui.components.log_panel import LogPanel

# Logic
from src.models.config import ConfigManager
from src.models.video_info import VideoInfo, DownloadTaskOptions
from src.core.downloader import DownloaderService
from src.core.environment import EnvironmentManager
from src.utils.logger import setup_logger
from src.utils.constants import DEFAULT_WINDOW_SIZE, MIN_WINDOW_SIZE

class MainWindow(ttk.Window):
    def __init__(self):
        # Load config first to get theme
        self.config_mgr = ConfigManager()
        cfg = self.config_mgr.get()
        
        super().__init__(themename=cfg.theme)
        self.title("YouTube Pro 下載器 (MVC Refactored)")
        self.geometry(f"{DEFAULT_WINDOW_SIZE[0]}x{DEFAULT_WINDOW_SIZE[1]}")
        self.minsize(*MIN_WINDOW_SIZE)
        
        # Core Services
        self.msg_queue = queue.Queue()
        self.logger = setup_logger(self.msg_queue)
        self.downloader = DownloaderService()
        
        # State
        self.cached_playlist = []
        
        self.setup_ui()
        self.start_msg_loop()
        
        # Auto-check logic could go here
        
    def setup_ui(self):
        # Main Container (Scrolled Main Window)
        from ttkbootstrap.scrolled import ScrolledFrame
        main_scroll = ScrolledFrame(self, autohide=True)
        main_scroll.pack(fill=BOTH, expand=YES)
        
        container = ttk.Frame(main_scroll)
        container.pack(fill=BOTH, expand=YES, padx=20, pady=20)
        
        # Left Col
        left_col = ttk.Frame(container)
        left_col.pack(side=LEFT, fill=BOTH, expand=YES, padx=(0, 10))
        
        # Right Col
        right_col = ttk.Frame(container, width=450)
        right_col.pack(side=RIGHT, fill=Y, padx=(10, 0))
        
        # --- Left Components ---
        self.settings_panel = SettingsPanel(left_col, self.config_mgr, self.start_analysis, self.update_cookies)
        self.settings_panel.pack(fill=X, pady=5)
        
        self.playlist_panel = PlaylistPanel(left_col)
        self.playlist_panel.pack(fill=BOTH, expand=YES, pady=5)
        
        # Tools
        tools_frame = ttk.Labelframe(left_col, text=" 5. 核心工具 ", padding=10)
        tools_frame.pack(fill=X, pady=10)
        ttk.Button(tools_frame, text="⚙️ 更新核心組件", command=self.run_update_deps, bootstyle=INFO).pack(side=LEFT, padx=5)
        ttk.Button(tools_frame, text="🔓 解鎖瀏覽器", command=self.run_unlock, bootstyle=WARNING).pack(side=LEFT, padx=5)
        ttk.Button(tools_frame, text="🧹 清除快取", command=self.run_clear_cache, bootstyle=SECONDARY).pack(side=LEFT, padx=5)

        # --- Right Components ---
        # Status
        status_frame = ttk.Labelframe(right_col, text=" 狀態 ", padding=15)
        status_frame.pack(fill=X, pady=5)
        self.status_var = ttk.StringVar(value="就緒")
        ttk.Label(status_frame, textvariable=self.status_var, wraplength=400).pack(fill=X)
        self.progress = ttk.Progressbar(status_frame, bootstyle=SUCCESS)
        self.progress.pack(fill=X, pady=10)
        
        # Options
        opt_frame = ttk.Labelframe(right_col, text=" 下載選項 ", padding=15)
        opt_frame.pack(fill=X, pady=5)
        self.merge_var = ttk.BooleanVar(value=self.config_mgr.get().merge_video_audio)
        self.audio_only_var = ttk.BooleanVar(value=self.config_mgr.get().audio_only)
        ttk.Checkbutton(opt_frame, text="自動合併影音", variable=self.merge_var, bootstyle="round-toggle").pack(fill=X, pady=2)
        ttk.Checkbutton(opt_frame, text="僅下載音訊 (MP3)", variable=self.audio_only_var, bootstyle="round-toggle").pack(fill=X, pady=2)
        
        # Logger
        self.log_panel = LogPanel(right_col, height=300)
        self.log_panel.pack(fill=BOTH, expand=YES, pady=5)
        
        # Main Action
        ttk.Button(right_col, text="🚀 開始下載", command=self.start_download, bootstyle=SUCCESS, width=20).pack(pady=20, fill=X)

    # --- Logic ---
    def start_msg_loop(self):
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                action = msg.get('action')
                if action == 'log':
                    self.log_panel.write(msg['data'])
                elif action == 'update_status':
                    self.status_var.set(msg['data'])
                elif action == 'progress':
                    pass # TODO: Implement progress hook parsing
                
                self.msg_queue.task_done()
        except queue.Empty:
            pass
        finally:
            self.after(100, self.start_msg_loop)

    def start_analysis(self):
        opts = self.settings_panel.get_options()
        if not opts['url']: 
            messagebox.showwarning("提示", "請輸入網址")
            return
            
        threading.Thread(target=self._analyze_task, args=(opts,), daemon=True).start()

    def _analyze_task(self, opts):
        self.status_var.set("分析中...")
        try:
            info = self.downloader.analyze_url(opts['url'], opts['browser'], opts['profile'], opts['cookie_file'])
            
            # Update UI in main thread? No, we use queue or after. 
            # Ideally passing data back via queue.
            # For simplicity let's use after for this big payload
            self.after(0, lambda: self._on_analysis_done(info))
        except Exception as e:
            self.logger.error(str(e))

    def _on_analysis_done(self, info):
        self.status_var.set(f"分析完成: {info.get('title')}")
        
        # Populate Formats
        formats = info.get('formats', [])
        # Simplified format filter logic for brevity - in real app, copy full logic
        v_opts = [f"{f['format_id']} - {f.get('height')}p" for f in formats if f.get('height')]
        v_opts.insert(0, "best")
        self.settings_panel.set_format_options(v_opts, ["bestaudio"], ["Default"])
        
        # Playlist
        if info.get('_type') == 'playlist':
            entries = info.get('entries', [])
            v_infos = [VideoInfo(id=e['id'], title=e['title'], url=e['url']) for e in entries]
            self.playlist_panel.populate(v_infos)
            self.cached_playlist = v_infos
        else:
            v = VideoInfo(id=info['id'], title=info['title'], url=info['webpage_url'])
            self.playlist_panel.populate([v])
            self.cached_playlist = [v]

    def start_download(self):
        selected = self.playlist_panel.get_selected()
        if not selected:
            messagebox.showwarning("提示", "未選擇任何影片")
            return
            
        opts = self.settings_panel.get_options()
        dl_opts = DownloadTaskOptions(
            url=opts['url'],
            path=opts['path'],
            video_format_id=opts['video_fmt'],
            audio_format_id=opts['audio_fmt'],
            subtitle_lang=opts['sub'],
            merge_output=self.merge_var.get(),
            audio_only=self.audio_only_var.get(),
            browser=opts['browser'],
            profile=opts['profile'],
            cookie_file=opts['cookie_file']
        )
        
        # Save Config
        cfg = self.config_mgr.get()
        cfg.download_path = opts['path']
        cfg.merge_video_audio = self.merge_var.get()
        cfg.audio_only = self.audio_only_var.get()
        self.config_mgr.save()
        
        tasks = [{'url': v.url, 'title': v.custom_filename or v.title} for v in selected]
        threading.Thread(target=self.downloader.download_videos, args=(tasks, dl_opts, self._progress_hook), daemon=True).start()

    def _progress_hook(self, d):
        if d['status'] == 'downloading':
             p = d.get('_percent_str', '').replace('%','')
             try:
                 val = float(p)
                 self.progress['value'] = val
                 self.status_var.set(f"下載中: {p}%")
             except: pass
        elif d['status'] == 'finished':
             self.progress['value'] = 100
             self.status_var.set("下載完成")

    def run_update_deps(self):
        threading.Thread(target=EnvironmentManager.update_dependencies, daemon=True).start()

    def run_unlock(self):
        threading.Thread(target=EnvironmentManager.unlock_browsers, daemon=True).start()

    def run_clear_cache(self):
        threading.Thread(target=EnvironmentManager.clear_cache, daemon=True).start()

    def update_cookies(self, json_txt):
        import json
        try:
             data = json.loads(json_txt)
             self.downloader.update_json_cookies(data)
             # Auto-switch to "None" so the file is used
             self.settings_panel.browser_var.set("無")
             messagebox.showinfo("成功", "Cookies 已更新！\n已自動將瀏覽器選項設為【無】，以使用此 Cookie 檔。")
        except:
             messagebox.showerror("錯誤", "JSON 格式錯誤")
