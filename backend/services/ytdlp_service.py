import asyncio
import os
import uuid
import logging
from typing import Optional, AsyncIterator
import json

import yt_dlp

from core.config import settings
from models.schemas import VideoInfo, VideoFormat, DownloadStatus

logger = logging.getLogger(__name__)

# ── state ────────────────────────────────────────────────────────────────────

_tasks: dict[str, DownloadStatus] = {}
_cancel_flags: dict[str, asyncio.Event] = {}
_semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_DOWNLOADS)

# ── shared yt-dlp options ────────────────────────────────────────────────────

BASE_YDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "concurrent_fragment_downloads": settings.CONCURRENT_FRAGMENT_DOWNLOADS,
    "buffersize": settings.BUFFER_SIZE,
    "http_chunk_size": 10_485_760,
    "writeinfojson": False,
    "writedescription": False,
    "writethumbnail": False,
    "writesubtitles": False,
    "writeautomaticsub": False,
}

# ── helpers ──────────────────────────────────────────────────────────────────

def _label_format(f: dict) -> str:
    height = f.get("height")
    fps = f.get("fps")
    vcodec = f.get("vcodec", "none")
    acodec = f.get("acodec", "none")
    if vcodec == "none" and acodec != "none":
        abr = f.get("abr") or f.get("tbr", 0)
        return f"Audio only · {int(abr)}kbps" if abr else "Audio only"
    if height:
        label = f"{height}p"
        if fps and fps > 30:
            label += f"{int(fps)}"
        return label
    return f.get("format_note") or f.get("format_id", "unknown")


def _build_format_list(raw_formats: list[dict]) -> list[VideoFormat]:
    seen_labels: set[str] = set()
    result: list[VideoFormat] = []
    for f in reversed(raw_formats):
        vcodec = f.get("vcodec", "none")
        acodec = f.get("acodec", "none")
        if f.get("ext") in ("mhtml",) or (vcodec == "none" and acodec == "none"):
            continue
        label = _label_format(f)
        if label in seen_labels:
            continue
        seen_labels.add(label)
        has_video = vcodec != "none"
        has_audio = acodec != "none"
        size = f.get("filesize") or f.get("filesize_approx")
        result.append(VideoFormat(
            format_id=f["format_id"],
            ext=f.get("ext", "mp4"),
            resolution=f"{f['width']}x{f['height']}" if f.get("width") else None,
            fps=f.get("fps"),
            vcodec=vcodec if has_video else None,
            acodec=acodec if has_audio else None,
            filesize=size,
            tbr=f.get("tbr"),
            quality_label=label,
            has_video=has_video,
            has_audio=has_audio,
        ))
    def sort_key(fmt: VideoFormat):
        if fmt.has_video and fmt.has_audio:
            h = int(fmt.resolution.split("x")[1]) if fmt.resolution else 0
            return (0, -h)
        if fmt.has_video:
            h = int(fmt.resolution.split("x")[1]) if fmt.resolution else 0
            return (1, -h)
        return (2, 0)
    return sorted(result, key=sort_key)

# ── public API ───────────────────────────────────────────────────────────────

async def fetch_video_info(url: str) -> VideoInfo:
    def _extract():
        with yt_dlp.YoutubeDL({**BASE_YDL_OPTS, "skip_download": True}) as ydl:
            return ydl.extract_info(url, download=False)
    info = await asyncio.to_thread(_extract)
    is_playlist = info.get("_type") == "playlist"
    playlist_count = len(info.get("entries", [])) if is_playlist else None
    if is_playlist and info.get("entries"):
        first = info["entries"][0]
        def _fetch_first():
            with yt_dlp.YoutubeDL({**BASE_YDL_OPTS, "skip_download": True}) as ydl:
                return ydl.extract_info(first.get("url") or first.get("webpage_url", url), download=False)
        first_info = await asyncio.to_thread(_fetch_first)
        formats = _build_format_list(first_info.get("formats", []))
        thumbs = info.get("thumbnails", [])
        thumb = thumbs[-1].get("url") if thumbs else None
        return VideoInfo(
            id=info.get("id", "playlist"),
            title=info.get("title", "Playlist"),
            uploader=info.get("uploader"),
            duration=None,
            thumbnail=thumb,
            webpage_url=url,
            formats=formats,
            is_playlist=True,
            playlist_count=playlist_count,
        )
    return VideoInfo(
        id=info["id"],
        title=info.get("title", "Unknown"),
        uploader=info.get("uploader"),
        duration=info.get("duration"),
        thumbnail=info.get("thumbnail"),
        webpage_url=info.get("webpage_url", url),
        formats=_build_format_list(info.get("formats", [])),
        is_playlist=False,
    )


def create_task(title: str = "", thumbnail: str = "") -> str:
    task_id = str(uuid.uuid4())
    _tasks[task_id] = DownloadStatus(
        task_id=task_id,
        status="queued",
        title=title or None,
        thumbnail=thumbnail or None,
    )
    _cancel_flags[task_id] = asyncio.Event()
    return task_id


def get_task(task_id: str) -> Optional[DownloadStatus]:
    return _tasks.get(task_id)


def list_tasks() -> list[DownloadStatus]:
    return list(reversed(list(_tasks.values())))


def cancel_task(task_id: str) -> bool:
    flag = _cancel_flags.get(task_id)
    if not flag:
        return False
    flag.set()
    task = _tasks.get(task_id)
    if task and task.status in ("queued", "downloading"):
        task.status = "cancelled"
    return True


def clear_completed() -> int:
    to_remove = [tid for tid, t in _tasks.items() if t.status in ("done", "error", "cancelled")]
    for tid in to_remove:
        _tasks.pop(tid, None)
        _cancel_flags.pop(tid, None)
    return len(to_remove)


async def sse_progress(task_id: str) -> AsyncIterator[str]:
    while True:
        task = _tasks.get(task_id)
        if not task:
            yield f"data: {json.dumps({'error': 'not found'})}\n\n"
            return
        yield f"data: {task.model_dump_json()}\n\n"
        if task.status in ("done", "error", "cancelled"):
            return
        await asyncio.sleep(0.5)


async def start_download(
    task_id: str,
    url: str,
    format_id: str,
    merge_audio: bool,
    title: str = "",
    thumbnail: str = "",
    playlist_index: Optional[int] = None,
    folder: Optional[str] = None,
):
    if title and _tasks.get(task_id):
        _tasks[task_id].title = title
        _tasks[task_id].thumbnail = thumbnail or None
    asyncio.create_task(_download_worker(task_id, url, format_id, merge_audio, playlist_index, folder))


async def _download_worker(
    task_id: str,
    url: str,
    format_id: str,
    merge_audio: bool,
    playlist_index: Optional[int],
    folder: Optional[str],
):
    task = _tasks[task_id]
    cancel = _cancel_flags[task_id]
    task.status = "queued"

    async with _semaphore:
        if cancel.is_set():
            task.status = "cancelled"
            return

        task.status = "downloading"
        # Sanitize folder name
        if folder:
            folder = os.path.basename(folder).strip()
            if not folder:
                folder = None
        download_dir = os.path.join(settings.DOWNLOAD_DIR, folder) if folder else settings.DOWNLOAD_DIR
        os.makedirs(download_dir, exist_ok=True)
        output_path = os.path.join(download_dir, f"{task_id}.%(ext)s")
        fmt_str = f"{format_id}+bestaudio[ext=m4a]/bestaudio/{format_id}" if merge_audio else format_id

        def _progress_hook(d: dict):
            if cancel.is_set():
                raise yt_dlp.utils.DownloadCancelled()
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes", 0)
                task.progress = round(downloaded / total * 100, 1) if total else 0
                task.speed = d.get("_speed_str", "").strip() or None
                task.eta = d.get("_eta_str", "").strip() or None
            elif d["status"] == "finished":
                task.progress = 100.0
                task.filename = os.path.basename(d["filename"])
                fpath = os.path.join(download_dir, task.filename)
                task.filesize_bytes = os.path.getsize(fpath) if os.path.exists(fpath) else None

        opts: dict = {
            **BASE_YDL_OPTS,
            "format": fmt_str,
            "outtmpl": output_path,
            "progress_hooks": [_progress_hook],
            "merge_output_format": "mp4",
            "postprocessor_args": {"ffmpeg": ["-c", "copy"]},
        }
        if playlist_index is not None:
            opts["noplaylist"] = False
            opts["playliststart"] = playlist_index
            opts["playlistend"] = playlist_index

        def _run():
            with yt_dlp.YoutubeDL(opts) as ydl:
                if not task.title:
                    try:
                        info = ydl.extract_info(url, download=False)
                        task.title = info.get("title")
                        task.thumbnail = info.get("thumbnail")
                    except Exception:
                        pass
                ydl.download([url])

        try:
            await asyncio.to_thread(_run)
            if cancel.is_set():
                task.status = "cancelled"
                return
            if not task.filename:
                for f in os.listdir(download_dir):
                    if f.startswith(task_id):
                        task.filename = f
                        fpath = os.path.join(download_dir, f)
                        task.filesize_bytes = os.path.getsize(fpath)
                        break
            task.status = "done"
            logger.info(f"Task {task_id} complete: {task.filename}")
        except yt_dlp.utils.DownloadCancelled:
            task.status = "cancelled"
            logger.info(f"Task {task_id} cancelled.")
        except Exception as exc:
            task.status = "error"
            task.error = str(exc)
            logger.error(f"Task {task_id} failed: {exc}")
