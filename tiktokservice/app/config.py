from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # TikTok OAuth
    tiktok_client_key: str
    tiktok_client_secret: str
    tiktok_redirect_uri: str = "http://localhost:8001/auth/tiktok/callback"

    # TikTok API
    tiktok_token: str = ""  # Se llenará después del OAuth
    tiktok_refresh_token: str = ""
    tiktok_base_url: str = "https://open. tiktokapis.com"

    # Server
    host: str = "0.0. 0.0"
    port: int = 8001
    debug: bool = True

    # Upload
    upload_dir: str = "uploads/videos"
    max_video_size_mb: int = 100

    # Security
    secret_key: str = "change-this-to-a-random-secret-key"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings():
    return Settings()
