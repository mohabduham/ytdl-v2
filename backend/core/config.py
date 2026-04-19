import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DOWNLOAD_DIR: str = "/tmp/ytdl_downloads"
    
    # Cleanup: More frequent for local to reduce disk usage
    MAX_FILE_AGE_SECONDS: int = 1800          # 30 min (reduced from 1hr)
    CLEANUP_INTERVAL_SECONDS: int = 300       # 5 min (reduced from 10min)
    
    # Download concurrency: Keep low for local to reduce memory/bandwidth spike
    MAX_CONCURRENT_DOWNLOADS: int = 2         # Reduced from 3
    
    # yt-dlp tuning: Balanced for local performance
    CONCURRENT_FRAGMENT_DOWNLOADS: int = 8    # Reduced from 16 (less memory)
    BUFFER_SIZE: int = 512 * 1024             # 512 KB (reduced from 1MB)
    
    ALLOWED_HOSTS: list[str] = ["*"]

    class Config:
        env_file = ".env"


settings = Settings()
