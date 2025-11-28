from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


class PostInfo(BaseModel):
    title: str = Field(..., max_length=150, description="Título del video")
    privacy_level: Literal[
        "PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "SELF_ONLY"
    ] = "SELF_ONLY"
    disable_duet: bool = False
    disable_comment: bool = True
    disable_stitch: bool = False
    video_cover_timestamp_ms: int = 1000


class SourceInfo(BaseModel):
    source: str = "FILE_UPLOAD"
    video_size: int
    chunk_size: int
    total_chunk_count: int = 1


class TikTokPublishRequest(BaseModel):
    post_info: PostInfo
    source_info: SourceInfo


class TikTokPublishResponse(BaseModel):
    publish_id: str
    upload_url: str


class VideoUploadRequest(BaseModel):
    title: str = Field(..., description="Título del video para TikTok")
    privacy_level: str = Field(default="SELF_ONLY", description="Nivel de privacidad")
    disable_comment: bool = Field(default=True, description="Deshabilitar comentarios")


class PublicationStatus(BaseModel):
    status: str
    message: Optional[str] = None
    share_url: Optional[str] = None
    tiktok_status: Optional[str] = None


class UploadResult(BaseModel):
    success: bool
    publish_id: Optional[str] = None
    share_url: Optional[str] = None
    status: Optional[str] = None
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
