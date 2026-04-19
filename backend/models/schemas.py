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


class SearchResult(BaseModel):
    id: str
    title: str
    uploader: Optional[str] = None
    duration: Optional[int] = None          # seconds
    thumbnail: Optional[str] = None
    webpage_url: str
    view_count: Optional[int] = None
    upload_date: Optional[str] = None       # YYYYMMDD format


class SearchRequest(BaseModel):
    query: str
    max_results: int = 20
    duration: Optional[str] = None          # 'short' | 'medium' | 'long' | None (any)
    sort_by: str = "relevance"              # 'relevance' | 'upload_date' | 'view_count' | 'rating'


class PlaylistItem(BaseModel):
    index: int                              # 1-based
    id: str
    title: str
    uploader: Optional[str] = None
    duration: Optional[int] = None
    thumbnail: Optional[str] = None
    webpage_url: str


class PlaylistBatchRequest(BaseModel):
    url: str                                # playlist URL
    indices: list[int]                      # 1-based video indices to download
    format_id: str
    merge_audio: bool = True
    folder: Optional[str] = None


class PlaylistVideo(BaseModel):
    id: str
    url: str
    title: str
    added_at: str


class PlaylistChunk(BaseModel):
    id: str
    name: str
    indices: list[int]
    created_at: str


class PlaylistVideoInput(BaseModel):
    url: str
    title: Optional[str] = None
    id: Optional[str] = None


class ImportPlaylistRequest(BaseModel):
    name: str
    folder: Optional[str] = None
    tags: Optional[list[str]] = None
    videos: list[PlaylistVideoInput]


class CreatePlaylistGroupRequest(BaseModel):
    name: str
    indices: list[int]


class SavedPlaylist(BaseModel):
    id: str
    name: str
    folder: str
    tags: list[str] = []
    videos: list[PlaylistVideo] = []
    groups: list[PlaylistChunk] = []
    created_at: str
    updated_at: str


class CreatePlaylistRequest(BaseModel):
    name: str
    folder: Optional[str] = None
    tags: Optional[list[str]] = None


class UpdatePlaylistRequest(BaseModel):
    name: Optional[str] = None
    folder: Optional[str] = None
    tags: Optional[list[str]] = None


class AddVideoToPlaylistRequest(BaseModel):
    video_url: str
    video_title: Optional[str] = None
    video_id: Optional[str] = None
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
