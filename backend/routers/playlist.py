from fastapi import APIRouter, HTTPException, Query
from models.schemas import (
    SavedPlaylist,
    CreatePlaylistRequest,
    UpdatePlaylistRequest,
    AddVideoToPlaylistRequest,
    ImportPlaylistRequest,
    CreatePlaylistGroupRequest,
)
from services import playlist_manager

router = APIRouter()


@router.get("/", response_model=list[SavedPlaylist], summary="Get all saved playlists")
async def get_playlists():
    """List all user playlists (sorted by most recently updated)"""
    return playlist_manager.get_playlists()


@router.post("/create", response_model=SavedPlaylist, summary="Create a new playlist")
async def create_playlist(req: CreatePlaylistRequest):
    """Create a new playlist for organizing videos"""
    return playlist_manager.create_playlist(
        name=req.name,
        folder=req.folder,
        tags=req.tags,
    )


@router.get("/{playlist_id}", response_model=SavedPlaylist, summary="Get a playlist")
async def get_playlist(playlist_id: str):
    """Get a specific playlist with all videos"""
    playlist = playlist_manager.get_playlist(playlist_id)
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.put("/{playlist_id}", response_model=SavedPlaylist, summary="Update playlist")
async def update_playlist(playlist_id: str, req: UpdatePlaylistRequest):
    """Update playlist name, folder, or tags"""
    playlist = playlist_manager.update_playlist(
        playlist_id=playlist_id,
        name=req.name,
        folder=req.folder,
        tags=req.tags,
    )
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.delete("/{playlist_id}", summary="Delete a playlist")
async def delete_playlist(playlist_id: str):
    """Delete a playlist and all its videos"""
    ok = playlist_manager.delete_playlist(playlist_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return {"deleted": playlist_id}


@router.post("/import", response_model=SavedPlaylist, summary="Import a playlist with videos")
async def import_playlist(req: ImportPlaylistRequest):
    """Import a playlist structure from fetched items"""
    return playlist_manager.import_playlist(
        name=req.name,
        folder=req.folder,
        tags=req.tags,
        videos=[v.model_dump() for v in req.videos],
    )


@router.post("/{playlist_id}/groups", response_model=SavedPlaylist, summary="Create a saved playlist chunk/group")
async def create_playlist_group(playlist_id: str, req: CreatePlaylistGroupRequest):
    """Create a named chunk/subfolder for a saved playlist"""
    playlist = playlist_manager.create_playlist_group(
        playlist_id=playlist_id,
        name=req.name,
        indices=req.indices,
    )
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.delete("/{playlist_id}/groups/{group_id}", response_model=SavedPlaylist, summary="Delete a saved playlist chunk/group")
async def delete_playlist_group(playlist_id: str, group_id: str):
    """Delete a saved playlist chunk/subfolder group"""
    playlist = playlist_manager.delete_playlist_group(playlist_id=playlist_id, group_id=group_id)
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.post("/{playlist_id}/add-video", response_model=SavedPlaylist, summary="Add video to playlist")
async def add_video(playlist_id: str, req: AddVideoToPlaylistRequest):
    """Add a video to a playlist"""
    playlist = playlist_manager.add_video_to_playlist(
        playlist_id=playlist_id,
        video_url=req.video_url,
        video_title=req.video_title,
        video_id=req.video_id,
    )
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.delete("/{playlist_id}/videos/{video_url}", response_model=SavedPlaylist, summary="Remove video from playlist")
async def remove_video(playlist_id: str, video_url: str):
    """Remove a video from a playlist"""
    playlist = playlist_manager.remove_video_from_playlist(
        playlist_id=playlist_id,
        video_url=video_url.replace("__slash__", "/"),  # URL decode workaround
    )
    if not playlist:
        raise HTTPException(status_code=404, detail="Playlist not found")
    return playlist


@router.get("/search/by-tag", response_model=list[SavedPlaylist], summary="Search playlists by tag")
async def get_by_tag(tag: str = Query(..., description="Tag to search for")):
    """Get all playlists with a specific tag"""
    return playlist_manager.get_playlists_by_tag(tag)


@router.get("/search/query", response_model=list[SavedPlaylist], summary="Search playlists by name")
async def search_playlists(query: str = Query(..., description="Search query")):
    """Search playlists by name"""
    return playlist_manager.search_playlists(query)
