from fastapi import APIRouter, HTTPException, Query
from models.schemas import VideoInfo
from services import ytdlp_service

router = APIRouter()


@router.get("/info", response_model=VideoInfo, summary="Fetch video metadata and available formats")
async def get_video_info(url: str = Query(..., description="YouTube video URL")):
    try:
        info = await ytdlp_service.fetch_video_info(url)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return info
