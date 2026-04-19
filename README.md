# ytdl

A clean, minimal YouTube (and 1000+ site) downloader with a modern web interface.

**Backend**: FastAPI + yt-dlp + APScheduler  
**Frontend**: Vanilla HTML + Tailwind (zero JS frameworks)  
**Deployment**: Docker + Docker Compose  

---

## Features

✨ **Clean UI** — Dark theme, responsive design with scan-line aesthetic  
⚡ **Fast** — Parallel fragment downloads, concurrent download support  
📋 **Queue System** — Async downloads with real-time progress tracking  
🧹 **Auto Cleanup** — Scheduled removal of old downloads  
🔌 **Simple API** — RESTful endpoints + interactive Swagger docs  
📱 **No Dependencies** — Frontend is pure HTML + Tailwind CDN  

---

## Stack

| Component | Technology |
|-----------|------------|
| Backend   | Python 3.12 + FastAPI 0.111+ |
| Download  | yt-dlp 2024.5+ |
| Scheduling | APScheduler 3.10+ |
| Frontend  | Vanilla HTML + Tailwind CSS |
| Container | Docker + FFmpeg |

---

## Quick Start

### Docker (Recommended)

```bash
docker-compose up --build
# Open http://localhost:8000
```

**Environment Variables** (in docker-compose.yml):
- `DOWNLOAD_DIR`: `/tmp/ytdl_downloads` (mount point for downloads)
- `MAX_CONCURRENT_DOWNLOADS`: `3` (limit parallel downloads)
- `CONCURRENT_FRAGMENT_DOWNLOADS`: `16` (parallel fragment fetching)
- `MAX_FILE_AGE_SECONDS`: `3600` (cleanup files older than 1 hour)

### Local Development

```bash
# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run server
uvicorn main:app --reload --port 8000
```

**Access:**
- API: `http://localhost:8000`
- Frontend: `http://localhost:8000` (served by FastAPI)
- Docs: `http://localhost:8000/docs`

---

## API Reference

### Video Information
```
GET /api/video/info?url=<URL>
```
Fetch metadata, formats, and thumbnails for a video or playlist.

**Response:**
```json
{
  "id": "video_id",
  "title": "Video Title",
  "uploader": "Channel",
  "duration": 3600,
  "thumbnail": "https://...",
  "is_playlist": false,
  "formats": [
    {
      "format_id": "22",
      "resolution": "1280x720",
      "fps": 30,
      "ext": "mp4",
      "quality_label": "720p"
    }
  ]
}
```

### Start Download
```
POST /api/download/start
Content-Type: application/json

{
  "url": "https://youtube.com/watch?v=...",
  "format_id": "22",
  "merge_audio": true,
  "playlist_index": null
}
```

**Response:** `{ "task_id": "uuid", "status": "queued", "progress": 0 }`

### Poll Progress
```
GET /api/download/status/{task_id}
```

**Response:**
```json
{
  "task_id": "uuid",
  "status": "downloading",
  "progress": 45.5,
  "speed": "2.5MB/s",
  "eta": "00:15:30",
  "filename": "video.mp4"
}
```

### Download File
```
GET /api/download/file/{task_id}
```
Streams the completed file. Returns `400` if task is not done, `404` if file not found.

### Queue Management
```
GET /api/download/queue          # List all tasks (newest first)
DELETE /api/download/queue/clear # Remove done/error/cancelled tasks
DELETE /api/download/cancel/{task_id} # Cancel a pending/downloading task
```

**Interactive API docs:** Open `http://localhost:8000/docs`

---

## Architecture

```
┌─ Frontend (index.html)
│  └─ Vanilla HTML + Tailwind CSS
│
├─ FastAPI Server (main.py)
│  ├─ CORS middleware
│  ├─ Static file serving
│  └─ Lifespan management (startup/shutdown)
│
├─ Routers
│  ├─ video.py → /api/video/*
│  └─ download.py → /api/download/*
│
├─ Services
│  └─ ytdlp_service.py
│     ├─ Task management
│     ├─ Download queue
│     ├─ Progress tracking
│     └─ yt-dlp integration
│
└─ Core
   ├─ config.py → Settings from environment
   └─ cleanup.py → Scheduled file cleanup
```

---

## Configuration

Edit `backend/core/config.py` to customize:

```python
class Settings(BaseSettings):
    DOWNLOAD_DIR = "/tmp/ytdl_downloads"  # Where to save files
    MAX_FILE_AGE_SECONDS = 3600            # Auto-delete files older than this
    CLEANUP_INTERVAL_SECONDS = 600         # Run cleanup every 10 minutes
    MAX_CONCURRENT_DOWNLOADS = 3           # Parallel downloads limit
    CONCURRENT_FRAGMENT_DOWNLOADS = 16     # Parallel fragments per download
    BUFFER_SIZE = 1024 * 1024              # 1MB buffer
```

---

## Local Deployment Optimization

The app has been optimized for **low-resource local deployment**:

### Memory & CPU Usage
- **Multi-stage Docker build** → Smaller final image
- **Single worker** → Reduced overhead (still handles multiple downloads)
- **Resource limits** → Max 512MB memory, 1 CPU per container
- **Lower concurrent downloads** → 2 instead of 3 (less memory spike)

### Optimizations Applied
```python
# Config
MAX_CONCURRENT_DOWNLOADS = 2          # Reduced from 3
CONCURRENT_FRAGMENT_DOWNLOADS = 8     # Reduced from 16 (less memory)
BUFFER_SIZE = 512 * 1024              # Reduced from 1MB
MAX_FILE_AGE_SECONDS = 1800           # 30 min cleanup (less disk usage)
CLEANUP_INTERVAL_SECONDS = 300        # 5 min cleanup frequency

# Docker
- Multi-stage build (strips build dependencies)
- Compiled Python packages (--compile flag)
- Single uvicorn worker
- uvloop event loop (faster than standard asyncio)
```

### Estimated Resource Usage
- **Idle:** ~100-150 MB memory
- **Active (1 download):** ~200-300 MB memory
- **Active (2 downloads):** ~350-500 MB memory

### Tips to Reduce Further
1. **Disable cleanup scheduler** (if running short-term):
   ```python
   # In main.py, comment out start_cleanup_scheduler()
   ```
2. **Increase MAX_FILE_AGE_SECONDS** to clean up less often
3. **Reduce CONCURRENT_FRAGMENT_DOWNLOADS** if memory is tight (impacts speed)
4. **Use local filesystem** instead of Docker volume for faster I/O

---

```
ytdl-v2/
├── backend/
│   ├── main.py                   # FastAPI app + lifespan
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── core/
│   │   ├── config.py             # Settings
│   │   └── cleanup.py            # Auto cleanup scheduler
│   ├── models/
│   │   └── schemas.py            # Pydantic models
│   ├── routers/
│   │   ├── video.py              # /api/video/*
│   │   └── download.py           # /api/download/*
│   └── services/
│       └── ytdlp_service.py      # Download logic
├── frontend/
│   └── index.html                # Full web UI
├── docker-compose.yml
└── README.md
```

### Adding Features

1. **New endpoint**: Create in `routers/`
2. **New schema**: Add to `models/schemas.py`
3. **New service**: Create in `services/`
4. **Configuration**: Update `core/config.py`

---

## Troubleshooting

### "Frontend not found"
Ensure `frontend/` exists at project root. If running in Docker, check volume mounts in `docker-compose.yml`.

### Downloads failing silently
Check logs: `docker logs ytdl-v2-ytdl-1` or run locally with verbose output.

### Port 8000 already in use
Change port in `docker-compose.yml`:
```yaml
ports:
  - "8080:8000"  # Maps 8080 → container 8000
```

### Memory issues with large downloads
Adjust `CONCURRENT_FRAGMENT_DOWNLOADS` and `MAX_CONCURRENT_DOWNLOADS` in environment variables.

---

## License

Open source. Use freely.

---

## Design decisions

### Speed
- **16 concurrent fragment downloads** via `concurrent_fragment_downloads`  
- **10 MB http chunks** to reduce round-trips  
- **1 MB buffer** to reduce syscall overhead  
- ffmpeg stream-copy (`-c copy`) — no re-encode, near-instant mux

### No bloat
- No thumbnails, descriptions, subtitles, or JSON sidecars written to disk  
- Downloaded files auto-deleted after **1 hour** (configurable via `MAX_FILE_AGE_SECONDS`)  
- Max **3 concurrent downloads** (configurable) to avoid memory spikes  

### Format selection
- Formats are deduplicated by quality label (no 10 identical 1080p entries)  
- Video + audio streams sorted first; audio-only at the bottom  
- "Merge audio" checkbox merges best m4a audio track using ffmpeg stream-copy  

---

## Config (env vars / .env)

| Variable | Default | Description |
|----------|---------|-------------|
| `DOWNLOAD_DIR` | `/tmp/ytdl_downloads` | Where files land |
| `MAX_FILE_AGE_SECONDS` | `3600` | Auto-cleanup age |
| `CLEANUP_INTERVAL_SECONDS` | `600` | Cleanup job frequency |
| `MAX_CONCURRENT_DOWNLOADS` | `3` | Semaphore limit |
| `CONCURRENT_FRAGMENT_DOWNLOADS` | `16` | yt-dlp fragment parallelism |
| `BUFFER_SIZE` | `1048576` | yt-dlp download buffer |
