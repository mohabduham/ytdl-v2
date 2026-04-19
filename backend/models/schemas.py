from pydantic import BaseModel
from typing import Optional


class VideoFormat(BaseModel):
    format_id: str
    ext: str
    resolution: Optional[str] = None
    fps: Optional[float] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    filesize: Optional[int] = None          # bytes
    filesize_approx: Optional[int] = None
    tbr: Optional[float] = None             # total bitrate kbps
    quality_label: Optional[str] = None     # e.g. "1080p", "720p", "audio only"
    has_video: bool = True
    has_audio: bool = True


class VideoInfo(BaseModel):
    id: str
    title: str
    uploader: Optional[str] = None
    duration: Optional[int] = None          # seconds
    thumbnail: Optional[str] = None
    webpage_url: str
    formats: list[VideoFormat]
    # playlist fields (populated when URL is a playlist)
    is_playlist: bool = False
    playlist_count: Optional[int] = None


class DownloadRequest(BaseModel):
    url: str
    format_id: str
    merge_audio: bool = True                # auto-merge best audio if video-only
    # playlist: download only this index (1-based); None = single video
    playlist_index: Optional[int] = None
    folder: Optional[str] = None            # subfolder within DOWNLOAD_DIR


class DownloadStatus(BaseModel):
    task_id: str
    status: str                             # queued | downloading | done | error | cancelled
    progress: float = 0.0                  # 0–100
    speed: Optional[str] = None
    eta: Optional[str] = None
    filename: Optional[str] = None
    title: Optional[str] = None            # video title for history display
    thumbnail: Optional[str] = None
    error: Optional[str] = None
    # filled once done
    filesize_bytes: Optional[int] = None


class TaskListItem(BaseModel):
    task_id: str
    status: str
    progress: float
    title: Optional[str]
    thumbnail: Optional[str]
    filename: Optional[str]
    error: Optional[str]
