import sys
import os
import threading
import webbrowser
import time

# Ensure the root directory is in sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.web.app import app

def open_browser():
    time.sleep(1.5) # Wait for Flask to start
    webbrowser.open('http://127.0.0.1:54321')

if __name__ == "__main__":
    if getattr(sys, 'frozen', False):
         template_folder = os.path.join(sys._MEIPASS, 'src', 'web', 'templates')
         static_folder = os.path.join(sys._MEIPASS, 'src', 'web', 'static')
         app.template_folder = template_folder
         app.static_folder = static_folder

    print("🚀 啟動 Web UI 中...")
    # Only open browser once (avoid Werkzeug reloader double-trigger if debug mode is used)
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'false':
        threading.Thread(target=open_browser, daemon=True).start()
    app.run(host='127.0.0.1', port=54321, debug=False)

