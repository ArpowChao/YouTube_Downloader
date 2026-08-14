from flask import Flask, render_template, request, jsonify, Response
import os
import sys
import threading
import json
import queue
import time
from src.core.downloader import DownloaderService
from src.models.video_info import DownloadTaskOptions
from src.models.config import ConfigManager
from src.utils.logger import setup_logger

# Initialize Core Services
msg_queue = queue.Queue()
logger = setup_logger(msg_queue)
downloader = DownloaderService()
config_mgr = ConfigManager()

app = Flask(__name__)

@app.route('/')
def index():
    cfg = config_mgr.get()
    return render_template('index.html', config=cfg)

@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.json
    url = data.get('url')
    browser = data.get('browser', '無')
    profile = data.get('profile', 'Default')
    user_agent = request.headers.get('User-Agent') # Capture exact UA
    
    # Run in thread slightly easier for simple blocking, 
    # but for analyzing we want a response.
    # DownloaderService.analyze_url is blocking.
    try:
        # Pass user_agent to allowed options
        info = downloader.analyze_url(url, browser, profile, user_agent=user_agent)
        return jsonify({'status': 'success', 'data': info})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/download', methods=['POST'])
def download():
    data = request.json
    tasks_raw = data.get('tasks', [])
    options_raw = data.get('options', {})
    user_agent = request.headers.get('User-Agent') # Capture exact UA
    
    # Update Config Persistence
    cfg = config_mgr.get()
    cfg.download_path = options_raw.get('path', cfg.download_path)
    cfg.last_browser = options_raw.get('browser', cfg.last_browser)
    cfg.last_profile = options_raw.get('profile', cfg.last_profile)
    cfg.merge_video_audio = options_raw.get('merge', cfg.merge_video_audio)
    cfg.audio_only = options_raw.get('audio_only', cfg.audio_only)
    config_mgr.save()
    
    task_opts = DownloadTaskOptions(
        url="", # Batch mode
        path=options_raw.get('path'),
        video_format_id=options_raw.get('video_fmt', 'best'),
        audio_format_id=options_raw.get('audio_fmt', 'bestaudio'),
        subtitle_lang=options_raw.get('sub', '无'),
        merge_output=options_raw.get('merge', True),
        audio_only=options_raw.get('audio_only', False),
        browser=options_raw.get('browser', '無'),
        profile=options_raw.get('profile', 'Default'),
        client=options_raw.get('client', 'auto'),
        user_agent=user_agent # Pass to dataclass
    )

    # Fire and forget (threaded)
    def run_dl():
        downloader.download_videos(tasks_raw, task_opts, progress_hook)
    
    threading.Thread(target=run_dl, daemon=True).start()
    return jsonify({'status': 'started'})

def progress_hook(d):
    # We push yt-dlp progress into our log queue so frontend sees it
    if d['status'] == 'downloading':
        p = d.get('_percent_str', '').replace('%','')
        msg = f"[PROGRESS] {p}% - {d.get('_eta_str', '')}"
        msg_queue.put({'action': 'log', 'data': msg})
    elif d['status'] == 'finished':
        msg_queue.put({'action': 'log', 'data': "[COMPLETED] Download finished."})

@app.route('/api/stream_logs')
def stream_logs():
    def event_stream():
        while True:
            try:
                # Get message from queue, wait up to 0.5s
                msg = msg_queue.get(timeout=0.5)
                if msg.get('action') == 'log':
                    # SSE format: data: <payload>\n\n
                    yield f"data: {msg['data']}\n\n"
            except queue.Empty:
                # Keep alive
                yield ": keep-alive\n\n"
    
    return Response(event_stream(), mimetype="text/event-stream")

@app.route('/api/browse_folder', methods=['POST'])
def browse_folder():
    # Use Tkinter to open a folder picker on the server (user's PC)
    import tkinter as tk
    from tkinter import filedialog
    
    try:
        root = tk.Tk()
        root.withdraw() # Hide main window
        root.attributes('-topmost', True) # Bring to front
        path = filedialog.askdirectory()
        root.destroy()
        
        if path:
            # Update config immediately
            cfg = config_mgr.get()
            cfg.download_path = path
            config_mgr.save()
            return jsonify({'status': 'success', 'path': path})
        else:
            return jsonify({'status': 'cancelled'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=54321)
