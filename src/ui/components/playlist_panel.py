import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledFrame
from typing import List
from src.models.video_info import VideoInfo

class PlaylistPanel(ttk.Labelframe):
    def __init__(self, master, **kwargs):
        super().__init__(master, text=" 4. 播放清單挑選與命名 ", padding=10, **kwargs)
        
        # Header
        header = ttk.Frame(self)
        header.pack(fill=X, pady=(0, 5), padx=5)
        ttk.Label(header, text="選取", width=5, font=("Microsoft JhengHei", 9, "bold")).pack(side=LEFT)
        ttk.Label(header, text="影片標題", width=40, font=("Microsoft JhengHei", 9, "bold")).pack(side=LEFT, padx=5)
        ttk.Label(header, text="自定義下載名稱 (留白則不改名)", font=("Microsoft JhengHei", 9, "bold")).pack(side=LEFT, padx=5)

        # Scrolled Content
        self.scroll = ScrolledFrame(self, height=300, autohide=True)
        self.scroll.pack(fill=BOTH, expand=YES)
        
        self.items = [] # Tuples of (VideoInfo, BooleanVar, StringVar)
        self.msg_label = ttk.Label(self.scroll, text="(分析播放清單後此處會列出影片)", foreground="gray")
        self.msg_label.pack(pady=20)

    def populate(self, video_infos: List[VideoInfo]):
        # Clear old
        for widget in self.scroll.winfo_children():
            widget.destroy()
        self.items.clear()
        
        if not video_infos:
            ttk.Label(self.scroll, text="沒有找到影片或是單一影片模式", foreground="gray").pack(pady=20)
            return

        for v in video_infos:
            row = ttk.Frame(self.scroll)
            row.pack(fill=X, pady=2, padx=5)
            
            # Checkbox
            chk_var = ttk.BooleanVar(value=True)
            chk = ttk.Checkbutton(row, variable=chk_var, bootstyle=SUCCESS)
            chk.pack(side=LEFT, padx=5)
            
            # Title
            display_title = (v.title[:35] + '..') if len(v.title) > 35 else v.title
            ttk.Label(row, text=display_title, width=40, font=("Microsoft JhengHei", 9)).pack(side=LEFT, padx=5)
            
            # Rename
            name_var = ttk.StringVar(value="")
            ent = ttk.Entry(row, textvariable=name_var, width=35)
            ent.pack(side=LEFT, fill=X, expand=YES, padx=5)
            
            ttk.Label(row, text=".mp4", foreground="gray").pack(side=LEFT)
            
            self.items.append((v, chk_var, name_var))

    def get_selected(self) -> List[VideoInfo]:
        """Returns list of VideoInfo with updated state from UI."""
        selected = []
        for v, c_var, n_var in self.items:
            if c_var.get():
                v.custom_filename = n_var.get().strip()
                selected.append(v)
        return selected
