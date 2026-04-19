import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from models.schemas import DownloadRequest, DownloadStatus, PlaylistBatchRequest
from services import ytdlp_service
from core.config import settings

router = APIRouter()


@router.post("/start", response_model=DownloadStatus, summary="Queue a download")
async def start_download(req: DownloadRequest):
    task_id = ytdlp_service.create_task()
    await ytdlp_service.start_download(
        task_id=task_id,
        url=req.url,
        format_id=req.format_id,
        merge_audio=req.merge_audio,
        playlist_index=req.playlist_index,
        folder=req.folder,
    )
    return ytdlp_service.get_task(task_id)


@router.post("/batch/playlist", summary="Queue multiple playlist videos")
async def batch_playlist_download(req: PlaylistBatchRequest):
    """Download multiple videos from a playlist with specific indices"""
    task_ids = []
    for idx in req.indices:
        task_id = ytdlp_service.create_task()
        await ytdlp_service.start_download(
            task_id=task_id,
            url=req.url,
            format_id=req.format_id,
            merge_audio=req.merge_audio,
            playlist_index=idx,
            folder=req.folder,
        )
        task_ids.append(task_id)
    return {"task_ids": task_ids, "count": len(task_ids)}


@router.get("/status/{task_id}", response_model=DownloadStatus, summary="Poll download progress")
async def download_status(task_id: str):
    task = ytdlp_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/events/{task_id}", summary="SSE stream of download progress")
async def download_events(task_id: str):
    task = ytdlp_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return StreamingResponse(
        ytdlp_service.sse_progress(task_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.delete("/cancel/{task_id}", summary="Cancel a queued or in-progress download")
async def cancel_download(task_id: str):
    ok = ytdlp_service.cancel_task(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"cancelled": task_id}


@router.get("/queue", summary="List all tasks newest first")
async def list_queue():
    return ytdlp_service.list_tasks()


@router.delete("/queue/clear", summary="Remove done/error/cancelled tasks")
async def clear_queue():
    removed = ytdlp_service.clear_completed()
    return {"removed": removed}


@router.get("/file/{task_id}", summary="Stream the completed file")
async def download_file(task_id: str):
    task = ytdlp_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "done":
        raise HTTPException(status_code=400, detail=f"Task status: {task.status}")
    if not task.filename:
        raise HTTPException(status_code=500, detail="Filename unavailable")
    fpath = os.path.join(settings.DOWNLOAD_DIR, task.filename)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(path=fpath, filename=task.filename, media_type="application/octet-stream")
