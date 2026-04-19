"""
Playlist Manager: Stores and manages user-created playlists locally as JSON
"""

import json
import uuid
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Use a dedicated playlists directory
PLAYLISTS_DIR = Path.home() / ".ytdl" / "playlists"
PLAYLISTS_FILE = PLAYLISTS_DIR / "playlists.json"


def _ensure_dir():
    """Create playlists directory if it doesn't exist"""
    PLAYLISTS_DIR.mkdir(parents=True, exist_ok=True)


def _load_playlists() -> dict:
    """Load playlists from JSON file"""
    _ensure_dir()
    if PLAYLISTS_FILE.exists():
        try:
            with open(PLAYLISTS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load playlists: {e}")
            return {}
    return {}


def _save_playlists(data: dict):
    """Save playlists to JSON file"""
    _ensure_dir()
    try:
        with open(PLAYLISTS_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save playlists: {e}")


# ── Playlist Operations ───────────────────────────────────────────────────────

def create_playlist(
    name: str,
    folder: Optional[str] = None,
    tags: Optional[list[str]] = None,
) -> dict:
    """Create a new playlist"""
    playlists = _load_playlists()
    
    playlist_id = str(uuid.uuid4())
    playlist = {
        "id": playlist_id,
        "name": name,
        "folder": folder or name.lower().replace(" ", "_"),
        "tags": tags or [],
        "videos": [],
        "groups": [],
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
    }
    
    playlists[playlist_id] = playlist
    _save_playlists(playlists)
    logger.info(f"Created playlist: {name}")
    return playlist


def get_playlists() -> list[dict]:
    """Get all playlists"""
    playlists = _load_playlists()
    return sorted(playlists.values(), key=lambda p: p["updated_at"], reverse=True)


def get_playlist(playlist_id: str) -> Optional[dict]:
    """Get a specific playlist"""
    playlists = _load_playlists()
    return playlists.get(playlist_id)


def update_playlist(
    playlist_id: str,
    name: Optional[str] = None,
    folder: Optional[str] = None,
    tags: Optional[list[str]] = None,
) -> Optional[dict]:
    """Update playlist metadata"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return None
    
    playlist = playlists[playlist_id]
    if name:
        playlist["name"] = name
    if folder:
        playlist["folder"] = folder
    if tags is not None:
        playlist["tags"] = tags
    playlist["updated_at"] = datetime.now().isoformat()
    
    _save_playlists(playlists)
    logger.info(f"Updated playlist: {playlist_id}")
    return playlist


def delete_playlist(playlist_id: str) -> bool:
    """Delete a playlist"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return False
    
    del playlists[playlist_id]
    _save_playlists(playlists)
    logger.info(f"Deleted playlist: {playlist_id}")
    return True


def add_video_to_playlist(
    playlist_id: str,
    video_url: str,
    video_title: Optional[str] = None,
    video_id: Optional[str] = None,
) -> Optional[dict]:
    """Add a video to a playlist"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return None
    
    playlist = playlists[playlist_id]
    
    # Avoid duplicates
    if any(v["url"] == video_url for v in playlist["videos"]):
        logger.warning(f"Video already in playlist: {video_url}")
        return playlist
    
    video = {
        "id": video_id or str(uuid.uuid4()),
        "url": video_url,
        "title": video_title or "Unknown",
        "added_at": datetime.now().isoformat(),
    }
    
    playlist["videos"].append(video)
    playlist["updated_at"] = datetime.now().isoformat()
    
    _save_playlists(playlists)
    logger.info(f"Added video to playlist {playlist_id}: {video_title}")
    return playlist


def import_playlist(
    name: str,
    folder: Optional[str],
    tags: Optional[list[str]],
    videos: list[dict],
) -> dict:
    """Create a playlist with a batch of videos"""
    playlist = create_playlist(name=name, folder=folder, tags=tags)
    playlists = _load_playlists()
    stored = playlists[playlist["id"]]
    stored_videos = []
    for video in videos:
        stored_videos.append({
            "id": video.get("id") or str(uuid.uuid4()),
            "url": video["url"],
            "title": video.get("title") or "Unknown",
            "added_at": datetime.now().isoformat(),
        })
    stored["videos"] = stored_videos
    stored["updated_at"] = datetime.now().isoformat()
    _save_playlists(playlists)
    return stored


def create_playlist_group(
    playlist_id: str,
    name: str,
    indices: list[int],
) -> Optional[dict]:
    """Create a named chunk/group for a saved playlist"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return None
    playlist = playlists[playlist_id]
    group_id = str(uuid.uuid4())
    group = {
        "id": group_id,
        "name": name,
        "indices": sorted(set(indices)),
        "created_at": datetime.now().isoformat(),
    }
    playlist.setdefault("groups", []).append(group)
    playlist["updated_at"] = datetime.now().isoformat()
    _save_playlists(playlists)
    return playlists[playlist_id]


def delete_playlist_group(playlist_id: str, group_id: str) -> Optional[dict]:
    """Remove a saved playlist group"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return None
    playlist = playlists[playlist_id]
    playlist["groups"] = [g for g in playlist.get("groups", []) if g["id"] != group_id]
    playlist["updated_at"] = datetime.now().isoformat()
    _save_playlists(playlists)
    return playlist


def remove_video_from_playlist(playlist_id: str, video_url: str) -> Optional[dict]:
    """Remove a video from a playlist"""
    playlists = _load_playlists()
    if playlist_id not in playlists:
        return None
    
    playlist = playlists[playlist_id]
    playlist["videos"] = [v for v in playlist["videos"] if v["url"] != video_url]
    playlist["updated_at"] = datetime.now().isoformat()
    
    _save_playlists(playlists)
    logger.info(f"Removed video from playlist {playlist_id}")
    return playlist


def get_playlists_by_tag(tag: str) -> list[dict]:
    """Get all playlists with a specific tag"""
    playlists = _load_playlists()
    return [p for p in playlists.values() if tag in p.get("tags", [])]


def search_playlists(query: str) -> list[dict]:
    """Search playlists by name"""
    playlists = _load_playlists()
    query_lower = query.lower()
    return [p for p in playlists.values() if query_lower in p["name"].lower()]
