import sys
import os
import ttkbootstrap as ttk

# Ensure we can find our src module
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.ui.main_window import MainWindow

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
