import json
import os
from dataclasses import dataclass
from src.utils.constants import CONFIG_FILE, DEFAULT_THEME, DEFAULT_WINDOW_SIZE, COOKIES_DIR

@dataclass
class AppConfig:
    download_path: str = os.path.join(os.getcwd(), 'YT_Downloads')
    theme: str = DEFAULT_THEME
    last_browser: str = "無"
    last_profile: str = "Default"
    last_video_format: str = "best"
    last_audio_format: str = "bestaudio"
    merge_video_audio: bool = True
    audio_only: bool = False
    
    # Advanced
    ffmpeg_location: str = ""

class ConfigManager:
    def __init__(self):
        self.config = AppConfig()
        self.load()

    def load(self):
        if not os.path.exists(CONFIG_FILE):
            return
        
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Safely load known keys
            self.config.download_path = data.get('download_path', self.config.download_path)
            self.config.theme = data.get('theme', self.config.theme)
            self.config.last_browser = data.get('last_browser', self.config.last_browser)
            self.config.last_profile = data.get('last_profile', self.config.last_profile)
            self.config.last_video_format = data.get('last_video_format', self.config.last_video_format)
            self.config.last_audio_format = data.get('last_audio_format', self.config.last_audio_format)
            self.config.merge_video_audio = data.get('merge_video_audio', self.config.merge_video_audio)
            self.config.audio_only = data.get('audio_only', self.config.audio_only)
            self.config.ffmpeg_location = data.get('ffmpeg_location', self.config.ffmpeg_location)
            
        except Exception as e:
            print(f"Error loading config: {e}")

    def save(self):
        data = {
            'download_path': self.config.download_path,
            'theme': self.config.theme,
            'last_browser': self.config.last_browser,
            'last_profile': self.config.last_profile,
            'last_video_format': self.config.last_video_format,
            'last_audio_format': self.config.last_audio_format,
            'merge_video_audio': self.config.merge_video_audio,
            'audio_only': self.config.audio_only,
            'ffmpeg_location': self.config.ffmpeg_location
        }
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get(self) -> AppConfig:
        return self.config
