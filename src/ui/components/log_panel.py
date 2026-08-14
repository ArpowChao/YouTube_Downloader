import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox

class LogPanel(ttk.Labelframe):
    def __init__(self, master, **kwargs):
        super().__init__(master, text=" 執行日誌 ", padding=10, **kwargs)
        self.pack_propagate(False)
        self.setup_ui()

    def setup_ui(self):
        # Log Text Area
        self.log_text = ttk.Text(self, height=15, font=("Consolas", 9), state="disabled", wrap="none")
        self.log_text.pack(side=LEFT, fill=BOTH, expand=YES)
        
        scroll_y = ttk.Scrollbar(self, orient=VERTICAL, command=self.log_text.yview)
        scroll_y.pack(side=RIGHT, fill=Y)
        self.log_text.config(yscrollcommand=scroll_y.set)

        # Buttons (Bottom)
        btn_frame = ttk.Frame(self)
        btn_frame.place(relx=1.0, rely=0.0, anchor=NE, x=-20, y=5) # Floating buttons? Or just pack at bottom.
        # Let's pack at bottom for stability
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=X, pady=(5, 0))
        
        ttk.Button(btn_frame, text="複製", command=self.copy_logs, bootstyle="secondary-outline-small").pack(side=LEFT, padx=5)
        ttk.Button(btn_frame, text="清除", command=self.clear_logs, bootstyle="secondary-outline-small").pack(side=LEFT, padx=5)

    def write(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert(END, f"{message}\n")
        self.log_text.see(END)
        self.log_text.config(state="disabled")

    def copy_logs(self):
        self.clipboard_clear()
        self.clipboard_append(self.log_text.get("1.0", END))
        messagebox.showinfo("提示", "日誌已複製")

    def clear_logs(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", END)
        self.log_text.config(state="disabled")
