from dataclasses import dataclass, field
from typing import Optional, List, Dict

@dataclass
class VideoInfo:
    id: str
    title: str
    url: str
    duration: Optional[int] = 0
    thumbnail: Optional[str] = None
    uploader: Optional[str] = None
    
    # For UI state
    is_checked: bool = True
    custom_filename: str = ""

@dataclass
class DownloadTaskOptions:
    url: str
    path: str
    video_format_id: str
    audio_format_id: str
    subtitle_lang: str
    merge_output: bool
    audio_only: bool
    audio_only: bool
    profile: str = "Default"
    browser: str = "無"
    cookie_file: Optional[str] = None
    client: str = "auto" # auto, android, ios, web, tv
    user_agent: Optional[str] = None
