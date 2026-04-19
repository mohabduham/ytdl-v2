import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DOWNLOAD_DIR: str = "/tmp/ytdl_downloads"
    MAX_FILE_AGE_SECONDS: int = 3600          # 1 hour
    CLEANUP_INTERVAL_SECONDS: int = 600       # 10 min
    MAX_CONCURRENT_DOWNLOADS: int = 3
    ALLOWED_HOSTS: list[str] = ["*"]

    # yt-dlp tuning
    CONCURRENT_FRAGMENT_DOWNLOADS: int = 16   # parallel fragment fetching
    BUFFER_SIZE: int = 1024 * 1024            # 1 MB

    class Config:
        env_file = ".env"


settings = Settings()
