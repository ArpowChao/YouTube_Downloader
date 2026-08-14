import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox
from src.utils.constants import SUPPORTED_BROWSERS

class SettingsPanel(ttk.Frame):
    def __init__(self, master, config_manager, on_analyze_click, on_update_cookies, **kwargs):
        super().__init__(master, **kwargs)
        self.config_manager = config_manager
        self.config = config_manager.get()
        self.on_analyze = on_analyze_click
        self.on_update_cookies = on_update_cookies
        self.manual_cookie_path = None
        
        self.setup_ui()

    def setup_ui(self):
        # 1. URL & Path
        header_frame = ttk.Labelframe(self, text=" 1. 影片連結與儲存位置 ", padding=15)
        header_frame.pack(fill=X, pady=5)
        
        # URL
        url_sub = ttk.Frame(header_frame)
        url_sub.pack(fill=X, pady=5)
        ttk.Label(url_sub, text="網址:").pack(side=LEFT, padx=(0, 10))
        self.url_var = ttk.StringVar()
        self.url_entry = ttk.Entry(url_sub, textvariable=self.url_var, font=("Microsoft JhengHei", 10, "bold"))
        self.url_entry.pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(url_sub, text="分析影片", command=self.on_analyze, bootstyle=(INFO)).pack(side=LEFT, padx=5)

        # Path
        path_sub = ttk.Frame(header_frame)
        path_sub.pack(fill=X, pady=5)
        ttk.Label(path_sub, text="儲存:").pack(side=LEFT, padx=(0, 10))
        self.path_var = ttk.StringVar(value=self.config.download_path)
        ttk.Entry(path_sub, textvariable=self.path_var).pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(path_sub, text="瀏覽", command=self.browse_path, bootstyle=SECONDARY).pack(side=LEFT, padx=5)

        # 2. Format
        format_frame = ttk.Labelframe(self, text=" 2. 下載格式配置 ", padding=15)
        format_frame.pack(fill=X, pady=10)
        
        # Grid layout for formats
        format_frame.columnconfigure(1, weight=1)
        
        ttk.Label(format_frame, text="影片品質:").grid(row=0, column=0, sticky=W, pady=5)
        self.video_combo = ttk.Combobox(format_frame, state="readonly")
        self.video_combo.grid(row=0, column=1, sticky="ew", padx=10)
        
        ttk.Label(format_frame, text="音訊品質:").grid(row=1, column=0, sticky=W, pady=5)
        self.audio_combo = ttk.Combobox(format_frame, state="readonly")
        self.audio_combo.grid(row=1, column=1, sticky="ew", padx=10)
        
        ttk.Label(format_frame, text="字幕語言:").grid(row=2, column=0, sticky=W, pady=5)
        self.sub_combo = ttk.Combobox(format_frame, state="readonly")
        self.sub_combo.grid(row=2, column=1, sticky="ew", padx=10)

        # 3. Cookies
        cookie_frame = ttk.Labelframe(self, text=" 3. 登入身分 (Cookies) ", padding=15)
        cookie_frame.pack(fill=X, pady=10)
        
        # Browser Selection
        b_row = ttk.Frame(cookie_frame)
        b_row.pack(fill=X, pady=5)
        ttk.Label(b_row, text="瀏覽器:").pack(side=LEFT)
        self.browser_var = ttk.StringVar(value=self.config.last_browser)
        self.browser_combo = ttk.Combobox(b_row, textvariable=self.browser_var, values=SUPPORTED_BROWSERS, state="readonly", width=12)
        self.browser_combo.pack(side=LEFT, padx=5)
        
        ttk.Label(b_row, text="設定檔:").pack(side=LEFT, padx=(10, 5))
        self.profile_var = ttk.StringVar(value=self.config.last_profile)
        ttk.Entry(b_row, textvariable=self.profile_var, width=15).pack(side=LEFT)
        
        self.manual_file_btn = ttk.Button(b_row, text="選 .txt 檔", command=self.select_cookie_file, bootstyle="secondary-outline-small")
        self.manual_file_btn.pack(side=LEFT, padx=10)

        # JSON Paste
        j_row = ttk.Frame(cookie_frame)
        j_row.pack(fill=X, pady=5)
        ttk.Label(j_row, text="貼上 JSON:").pack(side=LEFT)
        self.cookie_text = ttk.Text(j_row, height=1, width=20)
        self.cookie_text.pack(side=LEFT, fill=X, expand=YES, padx=5)
        ttk.Button(j_row, text="更新 Cookie", command=self._update_cookies, bootstyle=LINK).pack(side=LEFT)

    def browse_path(self):
        p = filedialog.askdirectory()
        if p:
            self.path_var.set(p)
            self.config.download_path = p
            self.config_manager.save()

    def select_cookie_file(self):
        f = filedialog.askopenfilename(filetypes=[("Txt Files", "*.txt")])
        if f:
            self.manual_cookie_path = f
            self.manual_file_btn.config(text="已選取", bootstyle=SUCCESS)
            self.browser_var.set("無")

    def _update_cookies(self):
        txt = self.cookie_text.get("1.0", END).strip()
        if txt: self.on_update_cookies(txt)
            
    def get_options(self):
        return {
            'url': self.url_var.get(),
            'path': self.path_var.get(),
            'video_fmt': self.video_combo.get(),
            'audio_fmt': self.audio_combo.get(),
            'sub': self.sub_combo.get(),
            'browser': self.browser_var.get(),
            'profile': self.profile_var.get(),
            'cookie_file': self.manual_cookie_path
        }

    def set_format_options(self, v_opts, a_opts, s_opts):
        self.video_combo['values'] = v_opts
        if v_opts: self.video_combo.current(0)
        
        self.audio_combo['values'] = a_opts
        if a_opts: self.audio_combo.current(0)
        
        self.sub_combo['values'] = s_opts
        if s_opts: self.sub_combo.current(0)
