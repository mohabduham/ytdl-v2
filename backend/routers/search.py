from fastapi import APIRouter, HTTPException, Query
from models.schemas import SearchRequest, SearchResult, PlaylistItem
from services import ytdlp_service

router = APIRouter()


@router.get("/search", summary="Search YouTube videos")
async def search_videos(
    query: str = Query(..., description="Search keywords"),
    max_results: int = Query(20, ge=1, le=50, description="Max videos to return"),
    duration: str = Query(None, description="'short' | 'medium' | 'long' | null"),
    sort_by: str = Query("relevance", description="'relevance' | 'upload_date' | 'view_count' | 'rating'"),
):
    """Search YouTube videos with optional duration/sorting filters"""
    try:
        results = await ytdlp_service.search_youtube(
            query=query,
            max_results=max_results,
            duration=duration,
            sort_by=sort_by,
        )
        return results
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/playlist/items", summary="Fetch all videos in a playlist")
async def get_playlist_items(url: str = Query(..., description="Playlist URL")):
    """Get all videos in a playlist with metadata"""
    try:
        items = await ytdlp_service.fetch_playlist_items(url)
        return items
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
