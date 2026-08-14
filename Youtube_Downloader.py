import os
import sys

# --- Portable Environment Setup ---
if not getattr(sys, 'frozen', False):
    app_base_path = os.path.dirname(os.path.abspath(__file__))
    runtime_dll_path = os.path.join(app_base_path, "python_runtime")
    if os.path.exists(os.path.join(runtime_dll_path, "python.exe")):
        if hasattr(os, 'add_dll_directory'):
            os.add_dll_directory(runtime_dll_path)
        if runtime_dll_path not in os.environ['PATH']:
            os.environ['PATH'] = runtime_dll_path + os.pathsep + os.environ['PATH']

import yt_dlp
import threading
import json
import queue
import subprocess
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame  # Updated import path
from tkinter import filedialog, messagebox

class YDLLogger:
    """Custom logger to redirect yt-dlp output to our UI console."""
    def __init__(self, app):
        self.app = app

    def debug(self, msg):
        # For debug messages, we only log if it contains relevant info
        if msg.startswith('[debug] '): pass
        else: self.app.q_status(msg)

    def info(self, msg):
        self.app.q_status(msg)

    def warning(self, msg):
        self.app.q_status(f"【警告】{msg}")

    def error(self, msg):
        self.app.q_status(f"【錯誤】{msg}")
        if "DPAPI" in msg or "decrypt" in msg.lower():
            self.app.master.after(0, self.app.show_dpapi_fix)

class YouTubeDownloader:
    def __init__(self, master):
        self.master = master
        self.master.title("YouTube Pro 下載器 (自定義比例版)")
        self.master.geometry("1650x1200") # Extreme widescreen/vertical layout
        self.master.minsize(1600, 1200)   # User-defined minimum size
        
        # New: Manual cookie file path
        self.manual_cookie_path = None
        
        # New: Playlist management
        self.playlist_items = [] # List of dicts: {'id', 'title', 'checked', 'rename_var', 'row_frame'}
        
        # Thread-safe UI update queue
        self.msg_queue = queue.Queue()
        self.check_queue()

        # Custom Logger for yt-dlp
        self.ydl_logger = YDLLogger(self)

        # Cache
        self.cached_is_playlist = False
        self.cached_title = ""

        # Paths
        if getattr(sys, 'frozen', False):
            self.application_path = os.path.dirname(sys.executable)
            self.ffmpeg_path = os.path.join(sys._MEIPASS, 'bin', 'ffmpeg.exe')
        else:
            self.application_path = os.path.dirname(os.path.abspath(__file__))
            self.ffmpeg_path = os.path.join(self.application_path, '_internal', 'ffmpeg-master-latest-win64-gpl', 'bin', 'ffmpeg.exe')

        self.cookies_dir = os.path.join(self.application_path, 'cookies')
        os.makedirs(self.cookies_dir, exist_ok=True)
        self.cookies_file = os.path.join(self.cookies_dir, 'netscape_cookies.txt')

        self.setup_ui()
        self.master.protocol("WM_DELETE_WINDOW", self.on_closing)

    def check_queue(self):
        try:
            while True:
                task = self.msg_queue.get_nowait()
                action = task.get('action')
                data = task.get('data')

                if action == 'update_status':
                    self.status_var.set(data)
                elif action == 'show_error':
                    messagebox.showerror(data['title'], data['message'])
                    self.log_to_console(f"【錯誤】{data['title']}: {data['message']}")
                elif action == 'show_warning':
                    messagebox.showwarning(data['title'], data['message'])
                    self.log_to_console(f"【警告】{data['title']}: {data['message']}")
                elif action == 'show_info':
                    messagebox.showinfo(data['title'], data['message'])
                    self.log_to_console(f"【資訊】{data['title']}: {data['message']}")
                elif action == 'update_title':
                    self.title_var.set(data)
                    self.log_to_console(f"分析到影片: {data}")
                elif action == 'update_combobox':
                    cb = data['widget']
                    cb['values'] = data['values']
                    cb.set(data['default'])
                elif action == 'update_progress':
                    if 'maximum' in data:
                        self.progress_bar['maximum'] = data['maximum']
                    self.progress_bar['value'] = data['value']
                elif action == 'populate_playlist':
                    self.populate_playlist(data)
                
                self.msg_queue.task_done()
        except queue.Empty:
            pass
        finally:
            self.master.after(100, self.check_queue)

    def log_to_console(self, text):
        """Append text to the selectable log area."""
        self.log_text.config(state="normal")
        self.log_text.insert(END, f"{text}\n")
        self.log_text.see(END)
        self.log_text.config(state="disabled")

    def update_dependencies_thread(self):
        """Update yt-dlp and related libs in the background."""
        def task():
            try:
                self.q_status("🚀 正在啟動核心自動修：更新 yt-dlp 與加密庫...")
                python_exe = os.path.join(self.application_path, "python_runtime", "python.exe")
                # Update yt-dlp and pycryptodomex (crucial for DPAPI)
                cmd = [python_exe, "-m", "pip", "install", "--upgrade", "yt-dlp[default]", "pycryptodomex"]
                process = subprocess.run(cmd, capture_output=True, text=True)
                if process.returncode == 0:
                    self.q_status("✅ 核心修復完成！請重新嘗試抓取 Cookie。")
                else:
                    self.q_status(f"❌ 修復失敗: {process.stderr}")
            except Exception as e:
                self.q_status(f"❌ 發生異常: {e}")
        threading.Thread(target=task, daemon=True).start()

    def clear_yt_dlp_cache(self):
        """Invoke yt-dlp --rm-cache-dir to clear potential corrupted sessions."""
        def task():
            try:
                self.q_status("正在清除 yt-dlp 快取...")
                subprocess.run([".\\python_runtime\\python.exe", "-m", "yt_dlp", "--rm-cache-dir"], capture_output=True)
                self.q_status("快取清除成功！請嘗試重新啟動 Chrome 後再測試。")
            except Exception as e:
                self.q_status(f"清除快取失敗: {e}")
        threading.Thread(target=task, daemon=True).start()

    def unlock_browsers_thread(self):
        """Force kill browser processes to release cookie database locks."""
        def task():
            try:
                self.q_status("⚠️ 正在解除瀏覽器鎖定：強制關閉 Chrome/Edge/Firefox...")
                # Taskkill commands for common browsers
                browsers = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"]
                for b in browsers:
                    subprocess.run(["taskkill", "/F", "/IM", b, "/T"], capture_output=True)
                self.q_status("✅ 鎖定解除成功！瀏覽器已關閉。請重新嘗試按【分析影片】。")
            except Exception as e:
                self.q_status(f"❌ 解除鎖定失敗: {e}")
        threading.Thread(target=task, daemon=True).start()

    def populate_playlist(self, entries):
        """Dynamically create UI rows for playlist entries."""
        # Clear existing
        for item in self.playlist_items:
            item['row_frame'].destroy()
        self.playlist_items.clear()
        
        try: self.playlist_label.pack_forget()
        except: pass

        if not entries:
            self.playlist_label.pack(pady=20)
            return

        for entry in entries:
            row = ttk.Frame(self.playlist_container)
            row.pack(fill=X, pady=2, padx=5)
            
            c_var = ttk.BooleanVar(value=True)
            chk = ttk.Checkbutton(row, variable=c_var, bootstyle=SUCCESS)
            chk.pack(side=LEFT, padx=5)
            
            # Original Title (truncated if too long)
            title = entry.get('title', 'Unknown Title')
            display_title = (title[:35] + '..') if len(title) > 35 else title
            lbl = ttk.Label(row, text=display_title, font=("Microsoft JhengHei", 9, "bold"), width=40)
            lbl.pack(side=LEFT, padx=5)
            
            # Rename field - Explicitly ensure it is normal state and responsive
            r_var = ttk.StringVar()
            ent = ttk.Entry(row, textvariable=r_var, font=("Microsoft JhengHei", 9, "bold"), width=35, state="normal")
            ent.pack(side=LEFT, fill=X, expand=YES, padx=5)
            # Add a hint that tells user they can type here
            ent.insert(0, "") # Ensure clear start
            
            ttk.Label(row, text=".mp4", font=("Consolas", 9), foreground="gray").pack(side=LEFT, padx=(2, 5))
            
            self.playlist_items.append({
                'id': entry.get('id'),
                'title': title,
                'check_var': c_var,
                'rename_var': r_var,
                'row_frame': row
            })

    def setup_ui(self):
        # Master Scrolled Frame
        self.main_scroll = ScrolledFrame(self.master, padding=20, autohide=True)
        self.main_scroll.pack(fill=BOTH, expand=YES)
        
        # Container for the two columns - Using PanedWindow for resizable layout
        content_container = ttk.Panedwindow(self.main_scroll, orient=HORIZONTAL)
        content_container.pack(fill=BOTH, expand=YES)

        # Left Column: Inputs and Configuration
        left_col = ttk.Frame(content_container)
        content_container.add(left_col, weight=3)  # Takes more space by default

        # Section 1: Connection & Folder
        header_frame = ttk.Labelframe(left_col, text=" 1. 影片連結與儲存位置 ", padding=15)
        header_frame.pack(fill=X, pady=(0, 10))
        
        # Configure global styles for boldness if possible
        style = ttk.Style()
        style.configure('TLabel', font=("Microsoft JhengHei", 10, "bold"))
        style.configure('TButton', font=("Microsoft JhengHei", 10, "bold"))
        style.configure('TCheckbutton', font=("Microsoft JhengHei", 10, "bold"))
        style.configure('TLabelframe.Label', font=("Microsoft JhengHei", 10, "bold")) # For Labelframe titles

        # URL Row
        url_sub = ttk.Frame(header_frame)
        url_sub.pack(fill=X, pady=5)
        ttk.Label(url_sub, text="網址:").pack(side=LEFT, padx=(0, 10))
        self.url_var = ttk.StringVar()
        self.url_entry = ttk.Entry(url_sub, textvariable=self.url_var, font=("Microsoft JhengHei", 10, "bold"))
        self.url_entry.pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(url_sub, text="分析影片", command=self.analyze_thread, bootstyle=(INFO, OUTLINE)).pack(side=LEFT, padx=5)

        # Path Row
        path_sub = ttk.Frame(header_frame)
        path_sub.pack(fill=X, pady=5)
        ttk.Label(path_sub, text="儲存:").pack(side=LEFT, padx=(0, 10))
        self.path_var = ttk.StringVar(value=os.path.join(self.application_path, 'YT_Downloads'))
        os.makedirs(self.path_var.get(), exist_ok=True)
        ttk.Entry(path_sub, textvariable=self.path_var).pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(path_sub, text="瀏覽", command=self.browse_path, bootstyle=SECONDARY).pack(side=LEFT, padx=5)

        # Section 2: Config
        format_frame = ttk.Labelframe(left_col, text=" 2. 下載格式配置 ", padding=15)
        format_frame.pack(fill=X, pady=10)

        ttk.Label(format_frame, text="影片品質:").grid(row=0, column=0, sticky=W, pady=5)
        self.video_formats_menu = ttk.Combobox(format_frame, state="readonly")
        self.video_formats_menu.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        format_frame.columnconfigure(1, weight=1)

        ttk.Label(format_frame, text="音訊品質:").grid(row=1, column=0, sticky=W, pady=5)
        self.audio_formats_menu = ttk.Combobox(format_frame, state="readonly")
        self.audio_formats_menu.grid(row=1, column=1, sticky="ew", padx=10, pady=5)

        ttk.Label(format_frame, text="字幕語言:").grid(row=2, column=0, sticky=W, pady=5)
        self.subtitle_menu = ttk.Combobox(format_frame, state="readonly")
        self.subtitle_menu.grid(row=2, column=1, sticky="ew", padx=10, pady=5)

        # Section 3: Browser Cookies (For age-restricted/private videos)
        cookie_frame = ttk.Labelframe(left_col, text=" 3. 登入身分 (可選 - 用於年齡限制/私人影片) ", padding=15)
        cookie_frame.pack(fill=X, pady=10)

        cookie_row = ttk.Frame(cookie_frame)
        cookie_row.pack(fill=X, pady=5)
        ttk.Label(cookie_row, text="瀏覽器:").pack(side=LEFT, padx=5)
        self.browser_var = ttk.StringVar(value="無")
        self.browser_menu = ttk.Combobox(cookie_row, textvariable=self.browser_var, state="readonly", width=12)
        self.browser_menu['values'] = ["無", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "safari"]
        self.browser_menu.pack(side=LEFT, padx=5)

        profile_row = ttk.Frame(cookie_frame)
        profile_row.pack(fill=X, pady=5)
        ttk.Label(profile_row, text="帳號/設定檔:").pack(side=LEFT, padx=5)
        self.profile_var = ttk.StringVar(value="Default")
        ttk.Entry(profile_row, textvariable=self.profile_var, width=15, font=("Microsoft JhengHei", 10, "bold")).pack(side=LEFT, padx=5)

        json_row = ttk.Frame(cookie_frame)
        json_row.pack(fill=X, pady=5)
        ttk.Label(json_row, text="或貼上 JSON:").pack(side=LEFT, padx=5)
        self.cookies_text = ttk.Text(json_row, height=1, width=20)
        self.cookies_text.pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(json_row, text="更新", command=self.update_cookies_thread, width=6, bootstyle=LINK).pack(side=LEFT)

        # Section 4: Playlist Selection
        self.playlist_outer = ttk.Labelframe(left_col, text=" 4. 播放清單挑選與命名 ", padding=10)
        self.playlist_outer.pack(fill=BOTH, expand=YES, pady=10)

        # Playlist Header Row
        p_header = ttk.Frame(self.playlist_outer)
        p_header.pack(fill=X, pady=(0, 5), padx=5)
        ttk.Label(p_header, text="選取", font=("Microsoft JhengHei", 9, "bold"), width=5).pack(side=LEFT)
        ttk.Label(p_header, text="原始影片標題", font=("Microsoft JhengHei", 9, "bold"), width=40).pack(side=LEFT, padx=5)
        ttk.Label(p_header, text="自定義下載名稱 (留白則不改名)", font=("Microsoft JhengHei", 9, "bold")).pack(side=LEFT, padx=5)
        
        # We use a ScrolledFrame inside the Labelframe
        self.playlist_scroll = ScrolledFrame(self.playlist_outer, height=300, autohide=True)
        self.playlist_scroll.pack(fill=BOTH, expand=YES)
        self.playlist_container = self.playlist_scroll
        
        self.playlist_label = ttk.Label(self.playlist_container, text="(分析播放清單後此處會列出影片)", foreground="gray")
        self.playlist_label.pack(pady=20)


        # Right Column: Resizable via PanedWindow
        right_col = ttk.Frame(content_container)
        content_container.add(right_col, weight=1)  # Takes less space by default

        # Status Frame
        info_frame = ttk.Labelframe(right_col, text=" 任務狀態 ", padding=15)
        info_frame.pack(fill=X, pady=(0, 10))

        self.title_var = ttk.StringVar(value="等待分析...")
        ttk.Label(info_frame, textvariable=self.title_var, font=("Microsoft JhengHei", 10, "bold"), anchor=CENTER).pack(fill=X, pady=5)
        self.progress_bar = ttk.Progressbar(info_frame, orient=HORIZONTAL, bootstyle=(SUCCESS, STRIPED))
        self.progress_bar.pack(fill=X, pady=10)
        self.status_var = ttk.StringVar(value="就緒")
        ttk.Label(info_frame, textvariable=self.status_var, font=("Consolas", 9), anchor=W).pack(fill=X)

        # Options inside right column
        option_frame = ttk.Labelframe(right_col, text=" 5. 其他下載選項 ", padding=15)
        option_frame.pack(fill=X, pady=10)
        self.merge_var = ttk.BooleanVar(value=True)
        ttk.Checkbutton(option_frame, text="自動合併影音", variable=self.merge_var, bootstyle="round-toggle").pack(side=LEFT, padx=15)
        self.audio_only_var = ttk.BooleanVar(value=False)
        ttk.Checkbutton(option_frame, text="僅下載 MP3", variable=self.audio_only_var, bootstyle="round-toggle").pack(side=LEFT, padx=15)

        # Log Console
        log_frame = ttk.Labelframe(right_col, text=" 6. 執行日誌 ", padding=10)
        log_frame.pack(fill=BOTH, expand=YES, pady=10)
        
        self.log_text = ttk.Text(log_frame, height=15, font=("Consolas", 9), state="disabled", wrap=NONE)
        self.log_text.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar = ttk.Scrollbar(log_frame, orient=VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.log_text.config(yscrollcommand=scrollbar.set)

        log_btn_frame = ttk.Frame(log_frame)
        log_btn_frame.pack(fill=X, pady=5)
        ttk.Button(log_btn_frame, text="複製日誌", command=self.copy_logs, bootstyle=(SECONDARY, OUTLINE)).pack(side=LEFT, padx=5)
        ttk.Button(log_btn_frame, text="清除日誌", command=self.clear_logs, bootstyle=(SECONDARY, OUTLINE)).pack(side=LEFT, padx=5)

        # Big Download Button
        ttk.Button(right_col, text="🚀 開始下載任務", command=self.download_thread, bootstyle=SUCCESS, width=40).pack(pady=20)

    def browse_path(self):
        path = filedialog.askdirectory()
        if path:
            self.path_var.set(path)

    def select_cookie_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
        if file_path:
            self.manual_cookie_path = file_path
            self.q_status(f"已選取 Cookie 檔案: {os.path.basename(file_path)}")
            # Visually unselect browser when file is picked
            self.browser_var.set("無")

    def show_profile_help(self):
        msg = ("當自動抓取失敗 (DPAPI 報錯) 時：\n\n"
               "1. 請在 Chrome 安裝『Get cookies.txt LOCALLY』擴充功能。\n"
               "2. 在 YouTube 頁面點擊擴充功能匯出 cookies.txt。\n"
               "3. 在下載器中點擊【選 .txt 檔】並選擇該檔案即可百分百成功！\n\n"
               "* 若仍想挑戰自動抓取：\n"
               "- 請確認填寫正確設定檔 (如 Default)。\n"
               "- 並『以管理員身分執行』啟動下載器。")
        messagebox.showinfo("Cookie 終極幫助", msg)

    def show_dpapi_fix(self):
        msg = ("⚠️ 偵測到 Chrome 金鑰解密失敗 (DPAPI)\n\n"
               "這通常是 Windows 權限保護導致下載器無法讀取 Chrome 的加密金鑰。\n\n"
               "【解決方案】\n"
               "1. 請完全關閉下載器。\n"
               "2. 對著《啟動下載器.bat》點擊右鍵。\n"
               "3. 選擇【以系統管理員身分執行】。\n\n"
                "這樣程式就有權限幫您解開 Cookie 了！")
        messagebox.showwarning("權限修復建議", msg)

    def show_json_help(self):
        msg = ("如何獲取 JSON 格式的 Cookie？\n\n"
               "1. 在 Chrome/Edge 安裝擴充功能：『EditThisCookie』或『Get cookies.txt LOCALLY』。\n"
               "2. 打開 YouTube 並登入您的帳號。\n"
               "3. 點擊該擴充功能圖示。\n"
               "4. 選擇『匯出為 JSON (Export as JSON)』並點擊複製。\n"
               "5. 回到本下載器，將內容貼上到輸入框中，點擊【更新】按鈕。\n\n"
               "💡 這種方式最穩定，完全不受瀏覽器版本或系統權限影響！")
        messagebox.showinfo("JSON Cookie 教學", msg)

    def copy_logs(self):
        """Copy all text from log console to clipboard."""
        logs = self.log_text.get("1.0", END)
        self.master.clipboard_clear()
        self.master.clipboard_append(logs)
        messagebox.showinfo("成功", "已複製日誌內容到剪貼簿！")

    def clear_logs(self):
        """Clear all text from log console."""
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", END)
        self.log_text.config(state="disabled")

    # --- Queue Helpers ---
    def q_status(self, text):
        self.msg_queue.put({'action': 'update_status', 'data': text})
        # Also log to console for copying
        self.master.after(0, lambda: self.log_to_console(text))

    def q_error(self, title, message):
        self.msg_queue.put({'action': 'show_error', 'data': {'title': title, 'message': message}})

    def q_warning(self, title, message):
        self.msg_queue.put({'action': 'show_warning', 'data': {'title': title, 'message': message}})

    def q_info(self, title, message):
        self.msg_queue.put({'action': 'show_info', 'data': {'title': title, 'message': message}})
    
    def q_progress(self, value, maximum=None):
        data = {'value': value}
        if maximum is not None:
            data['maximum'] = maximum
        self.msg_queue.put({'action': 'update_progress', 'data': data})

    def analyze_thread(self):
        self.status_var.set("正在分析影片資訊...")
        self.progress_bar['value'] = 0
        threading.Thread(target=self.analyze_video, daemon=True).start()

    def safe_float_parse(self, value_str):
        try:
            numeric_str = ''.join(c for c in str(value_str) if c.isdigit() or c == '.')
            if numeric_str:
                return float(numeric_str)
            return 0.0
        except:
            return 0.0

    def analyze_video(self):
        try:
            url = self.url_var.get()
            if not url:
                self.q_warning("警告", "請輸入 YouTube URL。")
                return

            self.q_status("連線分析中...")
            self.cached_is_playlist = False

            ydl_opts_initial = {
                'quiet': True, 
                'noplaylist': True,
                'logger': self.ydl_logger,
            }

            # Node.js Integration (Auto-Detect Portable & System)
            portable_node = os.path.join(self.application_path, 'nodejs_runtime', 'node.exe')
            system_node = r"C:\Program Files\nodejs\node.exe"
            
            node_exe = None
            if os.path.exists(portable_node):
                node_exe = portable_node
                self.q_status(f"⚡ 已啟用 免安裝版 Node.js (High-Speed Engine)")
            elif os.path.exists(system_node):
                node_exe = system_node
                self.q_status(f"⚡ 已啟用 系統版 Node.js (High-Speed Engine)")

            if node_exe:
                ydl_opts_initial['js_runtimes'] = {'node': {'args': [node_exe]}}
            browser_choice = self.browser_var.get()
            profile_choice = self.profile_var.get()

            if self.manual_cookie_path:
                ydl_opts_initial['cookiefile'] = self.manual_cookie_path
                self.q_status(f"使用手動載入的 Cookie 檔案...")
            elif browser_choice != "無":
                # 指定瀏覽器與設定檔，yt-dlp 會嘗試自動拷貝鎖定的資料庫
                self.q_status(f"正在從 {browser_choice} ({profile_choice}) 讀取登入資訊...")
                ydl_opts_initial['cookiesfrombrowser'] = (browser_choice, profile_choice)
            else:
                ydl_opts_initial['cookiefile'] = self.cookies_file

            with yt_dlp.YoutubeDL(ydl_opts_initial) as ydl_initial:
                try:
                    initial_info = ydl_initial.extract_info(url, download=False, process=False)
                except Exception as e:
                    self.q_error("錯誤", f"無法連線分析：{e}")
                    return

                full_info = None
                if initial_info.get('_type') == 'playlist':
                    self.cached_is_playlist = True
                    self.msg_queue.put({'action': 'update_title', 'data': f"播放清單: {initial_info.get('title')}"})
                    full_info = ydl_initial.extract_info(url, download=False)
                    video_info = full_info['entries'][0] if (full_info and full_info.get('entries')) else None
                else:
                    video_info = ydl_initial.extract_info(url, download=False)
                    self.msg_queue.put({'action': 'update_title', 'data': video_info.get('title')})

            if not video_info:
                return

            formats = video_info.get('formats', [])
            v_fs = [f for f in formats if f.get('vcodec') != 'none' and f.get('height')]
            a_fs = [f for f in formats if f.get('acodec') != 'none' and f.get('abr')]

            v_val = ['best - 最高品質'] + sorted([f"{f['format_id']} - {f['height']}p {f.get('fps','')}fps" for f in v_fs], key=lambda x: self.safe_float_parse(x), reverse=True)
            a_val = ['bestaudio - 最高音質'] + sorted([f"{f['format_id']} - {f.get('abr','')}kbps" for f in a_fs], key=lambda x: self.safe_float_parse(x), reverse=True)
            s_val = ['無'] + list(video_info.get('subtitles', {}).keys())

            self.msg_queue.put({'action': 'update_combobox', 'data': {'widget': self.video_formats_menu, 'values': v_val, 'default': v_val[0]}})
            self.msg_queue.put({'action': 'update_combobox', 'data': {'widget': self.audio_formats_menu, 'values': a_val, 'default': a_val[0]}})
            self.msg_queue.put({'action': 'update_combobox', 'data': {'widget': self.subtitle_menu, 'values': s_val, 'default': '無'}})
            
            # Playlist UI Population
            if self.cached_is_playlist and full_info:
                self.msg_queue.put({'action': 'populate_playlist', 'data': full_info.get('entries', [])})
            else:
                self.msg_queue.put({'action': 'populate_playlist', 'data': []})

            self.q_status("分析完成，請在清單勾選欲下載項目並點擊下載。")
        except Exception as e:
            err_msg = str(e)
            if "database is locked" in err_msg.lower() or "permission denied" in err_msg.lower():
                self.q_error("瀏覽器權限錯誤", f"無法偵測 Cookie：{err_msg}\n\n請務必【完全關閉】您的瀏覽器後再試一次。")
            else:
                self.q_error("分析失敗", f"分析時發生錯誤：\n{err_msg}")
            self.q_status(f"分析失敗: {err_msg[:50]}...")

    def _progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p = float(d.get('_percent_str', '0').replace('%',''))
                self.q_progress(p, 100)
                self.q_status(f"下載中: {d.get('_percent_str')} ETA: {d.get('_eta_str')}")
            except: pass
        elif d['status'] == 'finished':
            self.q_progress(100)
            self.q_status("下載完成，處理中...")

    def download_thread(self):
        try:
            args = (self.url_var.get(), self.path_var.get(), self.video_formats_menu.get(), self.audio_formats_menu.get(), 
                    self.subtitle_menu.get(), self.merge_var.get(), self.audio_only_var.get(), self.browser_var.get(), self.profile_var.get(), self.manual_cookie_path)
            threading.Thread(target=self.download_task, args=args, daemon=True).start()
        except: pass

    def download_task(self, url, path, v_fmt, a_fs, sub, merge, audio_only, browser, profile, manual_cookie):
        try:
            self.q_status("啟動下載任務...")
            v_id = v_fmt.split(' ')[0]
            a_id = a_fs.split(' ')[0]
            
            # Determine URLs to download
            to_download = []
            if self.cached_is_playlist and self.playlist_items:
                for item in self.playlist_items:
                    if item['check_var'].get():
                        custom_name = item['rename_var'].get().strip()
                        to_download.append({
                            'url': f"https://www.youtube.com/watch?v={item['id']}",
                            'title': custom_name if custom_name else item['title']
                        })
            else:
                to_download.append({'url': url, 'title': '%(title)s'}) # Single video

            if not to_download:
                self.q_warning("提醒", "請至少勾選一個影片進行下載。")
                return

            total = len(to_download)
            for i, item in enumerate(to_download, 1):
                self.q_status(f"正在下載第 {i}/{total} 部: {item['title']}...")
                
                # Dynamic output template for custom naming
                outtmpl = os.path.join(path, f"{item['title']}.%(ext)s")
                
                ydl_opts = {
                    'outtmpl': outtmpl,
                    'ffmpeg_location': self.ffmpeg_path,
                    'progress_hooks': [self._progress_hook],
                    'logger': self.ydl_logger,
                    'format': f"{v_id}+{a_id}/best" if not audio_only else a_id,
                    'noplaylist': True, # We handle the loop ourselves
                }

                # Node.js Integration (Auto-Detect Portable & System)
                portable_node = os.path.join(self.application_path, 'nodejs_runtime', 'node.exe')
                system_node = r"C:\Program Files\nodejs\node.exe"
                if os.path.exists(portable_node):
                    ydl_opts['js_runtimes'] = {'node': {'args': [portable_node]}}
                elif os.path.exists(system_node):
                    ydl_opts['js_runtimes'] = {'node': {'args': [system_node]}}
                if manual_cookie: ydl_opts['cookiefile'] = manual_cookie
                elif browser != "無": ydl_opts['cookiesfrombrowser'] = (browser, profile)
                else: ydl_opts['cookiefile'] = self.cookies_file
    
                if audio_only:
                    ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}]
                elif merge:
                    ydl_opts['postprocessors'] = [{'key': 'FFmpegVideoConvertor','preferedformat': 'mp4'}]
    
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([item['url']])
            
            self.q_info("批次下載完成", f"共成功下載 {total} 個檔案！")
            self.q_status("所有任務完畢")
        except Exception as e:
            self.q_error("下載錯誤", str(e))

    def update_cookies_thread(self):
        try:
            txt = self.cookies_text.get("1.0", END).strip()
            if txt: threading.Thread(target=self.update_cookies_task, args=(txt,), daemon=True).start()
        except: pass

    def update_cookies_task(self, json_str):
        try:
            data = json.loads(json_str)
            with open(self.cookies_file, 'w', encoding='utf-8') as f:
                f.write("# Netscape HTTP Cookie File\n")
                for e in data:
                    dom = e['domain'] if e['domain'].startswith('.') else f".{e['domain']}"
                    f.write(f"{dom}\tTRUE\t{e['path']}\t{'TRUE' if e.get('secure') else 'FALSE'}\t{int(e.get('expirationDate',0))}\t{e['name']}\t{e['value']}\n")
            self.q_info("成功", "JSON Cookies 已更新")
        except: self.q_error("失敗", "JSON 格式錯誤")

    def on_closing(self):
        self.master.destroy()

def auto_update_dependencies():
    try:
        print("同步最新 yt-dlp 環境...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp[default]"], stdout=subprocess.DEVNULL)
    except: pass

if __name__ == "__main__":
    if not getattr(sys, 'frozen', False):
        auto_update_dependencies()
    
    # 建立主題視窗
    app = ttk.Window(themename="superhero") # superhero 是一款深色、專業的主題
    YouTubeDownloader(app)
    app.mainloop()