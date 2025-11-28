from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import aiofiles
import os
import sys
from app.api.tiktok import tiktok_api
from app.models import UploadResult, VideoUploadRequest
from app.config import get_settings
from app.utils.logger import log_tiktok_step

settings = get_settings()
router = APIRouter(prefix="/api/tiktok", tags=["TikTok"])

# ✅ Asegurar UTF-8 en Windows
if sys.platform == "win32":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")


@router.post("/upload", response_model=UploadResult)
async def upload_video_to_tiktok(
    video: UploadFile = File(..., description="Archivo de video MP4"),
    title: str = Form(..., description="Título del video"),
    privacy_level: str = Form(default="SELF_ONLY"),
    disable_comment: bool = Form(default=True),
):
    """
    Subir un video completo a TikTok

    - **video**: Archivo MP4 (max 100MB)
    - **title**: Título del video (max 150 caracteres)
    - **privacy_level**: PUBLIC_TO_EVERYONE | MUTUAL_FOLLOW_FRIENDS | SELF_ONLY
    - **disable_comment**: Deshabilitar comentarios
    """
    try:
        # ✅ Validar y sanitizar título (remover caracteres problemáticos)
        title_sanitized = title.encode("utf-8", errors="ignore").decode("utf-8")

        log_tiktok_step(
            "upload",
            f"Iniciando subida de video",
            {
                "filename": video.filename,
                "title": title_sanitized,
                "privacy": privacy_level,
            },
        )

        # Validar tipo de archivo
        if not video.content_type or not video.content_type.startswith("video/"):
            raise HTTPException(400, "El archivo debe ser un video")

        # Validar tamaño
        video.file.seek(0, 2)
        size = video.file.tell()
        video.file.seek(0)

        max_size = settings.max_video_size_mb * 1024 * 1024
        if size > max_size:
            raise HTTPException(
                400, f"Video muy grande (max {settings.max_video_size_mb}MB)"
            )

        # Crear directorio si no existe
        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)

        # ✅ Generar nombre de archivo seguro (sin caracteres especiales)
        import secrets

        safe_filename = f"{secrets.token_hex(8)}_{video.filename}"
        # Remover caracteres no-ASCII del nombre
        safe_filename = safe_filename.encode("ascii", errors="ignore").decode("ascii")
        # Si quedó vacío, usar nombre genérico
        if not safe_filename or safe_filename == "_":
            safe_filename = f"video_{secrets.token_hex(8)}. mp4"

        video_path = upload_dir / safe_filename

        log_tiktok_step("upload", f"Guardando video como: {safe_filename}")

        # Guardar video
        async with aiofiles.open(video_path, "wb") as f:
            content = await video.read()
            await f.write(content)

        log_tiktok_step("success", f"Video guardado: {video_path}")

        # ✅ Subir a TikTok con título sanitizado
        result = await tiktok_api.upload_complete_video(
            title=title_sanitized,
            video_filename=safe_filename,
            privacy_level=privacy_level,
            disable_comment=disable_comment,
        )

        return UploadResult(
            success=result.status == "published",
            publish_id=result.tiktok_status,
            share_url=result.share_url,
            status=result.status,
            error=None if result.status == "published" else result.message,
        )

    except FileNotFoundError as e:
        log_tiktok_step("error", str(e))
        raise HTTPException(404, str(e))
    except UnicodeEncodeError as e:
        log_tiktok_step("error", f"Error de encoding: {str(e)}")
        raise HTTPException(
            400,
            f"El título contiene caracteres no soportados.  Usa solo caracteres ASCII.  Error: {str(e)}",
        )
    except Exception as e:
        log_tiktok_step("error", f"Error inesperado: {str(e)}")
        raise HTTPException(500, f"Error al subir video: {str(e)}")


@router.post("/upload-by-filename", response_model=UploadResult)
async def upload_existing_video(request: VideoUploadRequest):
    """
    Subir un video que ya existe en uploads/videos/
    """
    try:
        # Sanitizar título
        title_sanitized = request.title.encode("utf-8", errors="ignore").decode("utf-8")

        result = await tiktok_api.upload_complete_video(
            title=title_sanitized,
            video_filename=request.title,  # Asume que filename está en title
            privacy_level=request.privacy_level,
            disable_comment=request.disable_comment,
        )

        return UploadResult(
            success=result.status == "published",
            share_url=result.share_url,
            status=result.status,
        )
    except UnicodeEncodeError as e:
        raise HTTPException(400, f"Error de encoding en título: {str(e)}")
    except Exception as e:
        log_tiktok_step("error", str(e))
        raise HTTPException(500, str(e))


@router.get("/status/{publish_id}")
async def check_video_status(publish_id: str):
    """
    Verificar el estado de un video por su publish_id
    """
    try:
        status = await tiktok_api.check_publication_status(publish_id)
        return status
    except Exception as e:
        raise HTTPException(500, f"Error al verificar estado: {str(e)}")


@router.get("/health")
async def health_check():
    """
    Verificar que la API de TikTok está configurada correctamente
    """
    return {
        "status": "ok",
        "tiktok_configured": bool(settings.tiktok_token),
        "upload_dir": settings.upload_dir,
        "base_url": settings.tiktok_base_url,
        "encoding": sys.getdefaultencoding(),
        "platform": sys.platform,
    }
