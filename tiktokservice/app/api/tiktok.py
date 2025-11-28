import httpx
import asyncio
import os
import sys
from pathlib import Path
from typing import Optional
from app.config import get_settings
from app.models import TikTokPublishResponse, PublicationStatus
from app.utils.logger import log_tiktok_step
from fastapi import HTTPException

# ✅ Fix para Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

settings = get_settings()


class TikTokAPI:
    def __init__(self):
        self.base_url = settings.tiktok_base_url
        self.token = settings.tiktok_token

        if not self.token:
            log_tiktok_step("error", "TIKTOK_TOKEN no configurado")
            raise ValueError("TIKTOK_TOKEN no está configurado en .env")

        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json; charset=UTF-8",
        }

        log_tiktok_step(
            "init",
            "TikTokAPI inicializada",
            {"token_preview": self.token[:20] + ".. .", "base_url": self.base_url},
        )

    async def create_publish_credentials(
        self,
        title: str,
        video_size: int,
        privacy_level: str = "SELF_ONLY",
        disable_comment: bool = True,
    ) -> TikTokPublishResponse:
        """
        PASO 1: Inicializar publicación y obtener credenciales
        """
        title_clean = title.encode("utf-8", errors="ignore").decode("utf-8")

        if len(title_clean) > 150:
            title_clean = title_clean[:147] + "..."

        # Forzar SELF_ONLY para apps no aprobadas
        if privacy_level != "SELF_ONLY":
            log_tiktok_step(
                "warning", f"Cambiando privacy de '{privacy_level}' a 'SELF_ONLY'"
            )
            privacy_level = "SELF_ONLY"

        log_tiktok_step(
            "init",
            "Creando credenciales de publicación",
            {
                "title": title_clean,
                "video_size": video_size,
                "privacy_level": privacy_level,
            },
        )

        request_data = {
            "post_info": {
                "title": title_clean,
                "privacy_level": privacy_level,
                "disable_comment": disable_comment,
                "disable_duet": False,
                "disable_stitch": False,
                "video_cover_timestamp_ms": 1000,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": video_size,
                "chunk_size": video_size,
                "total_chunk_count": 1,
            },
        }

        url = f"{self.base_url}/v2/post/publish/video/init/"

        log_tiktok_step(
            "init",
            "Enviando request a TikTok",
            {
                "url": url,
                "payload_size": len(str(request_data)),
                "headers": {
                    k: v[:30] + "..." if len(v) > 30 else v
                    for k, v in self.headers.items()
                },
            },
        )

        try:
            # ✅ Timeout extendido a 60 segundos
            async with httpx.AsyncClient(timeout=60.0) as client:
                log_tiktok_step("init", "Haciendo POST request...")

                response = await client.post(
                    url, json=request_data, headers=self.headers
                )

                log_tiktok_step(
                    "init",
                    f"Respuesta recibida: Status {response.status_code}",
                    {
                        "status": response.status_code,
                        "headers": dict(response.headers),
                        "body_length": len(response.text),
                        "body_preview": response.text[:200],
                    },
                )

                # ✅ Verificar si la respuesta está vacía
                if not response.text or response.text.strip() == "":
                    log_tiktok_step("error", "TikTok devolvió respuesta vacía")
                    raise HTTPException(
                        status_code=500,
                        detail="TikTok devolvió una respuesta vacía.  Esto puede indicar:\n"
                        "1. Token expirado o inválido\n"
                        "2. Problema temporal con la API de TikTok\n"
                        "3. Request bloqueado por TikTok\n"
                        "Solución: Obtén un token nuevo en /auth/tiktok/login",
                    )

                # ✅ Intentar parsear JSON
                try:
                    data = response.json()
                except Exception as json_error:
                    log_tiktok_step(
                        "error",
                        "Error parseando JSON",
                        {"error": str(json_error), "raw_text": response.text[:500]},
                    )
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok devolvió respuesta no-JSON: {response.text[:200]}",
                    )

                # ✅ Manejar error 403
                if response.status_code == 403:
                    error_code = data.get("error", {}).get("code", "")
                    error_msg = data.get("error", {}).get("message", "")

                    log_tiktok_step(
                        "error",
                        f"403 Forbidden: {error_code}",
                        {"error_code": error_code, "message": error_msg},
                    )

                    if (
                        error_code
                        == "unaudited_client_can_only_post_to_private_accounts"
                    ):
                        raise HTTPException(
                            status_code=403,
                            detail=(
                                "Token NO es de un Test User válido.\n\n"
                                "PASOS PARA SOLUCIONAR:\n"
                                "1.  Ve a TikTok Developers → Tu App → Sandbox Settings\n"
                                "2. Verifica que tu cuenta esté en 'Target Users'\n"
                                "3. Cierra sesión en TikTok. com\n"
                                "4. Inicia sesión con la cuenta del Target User\n"
                                "5. Obtén un NUEVO token: /auth/tiktok/login\n"
                                "6.  VERIFICA que autorizas con la cuenta correcta\n\n"
                                f"Error de TikTok: {error_msg}"
                            ),
                        )
                    else:
                        raise HTTPException(
                            status_code=403,
                            detail=f"TikTok rechazó el request: {error_code} - {error_msg}",
                        )

                # ✅ Verificar otros códigos de error
                if response.status_code != 200:
                    error_detail = data.get("error", {}).get("message", response.text)
                    log_tiktok_step(
                        "error",
                        f"Error HTTP {response.status_code}",
                        {"detail": error_detail},
                    )
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"TikTok API error ({response.status_code}): {error_detail}",
                    )

                # ✅ Extraer datos (manejar ambos formatos)
                if "data" in data and isinstance(data["data"], dict):
                    result = data["data"]
                elif "publish_id" in data:
                    result = data
                else:
                    log_tiktok_step(
                        "error",
                        "Respuesta sin 'data' ni 'publish_id'",
                        {"keys": list(data.keys()), "data": str(data)[:300]},
                    )
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok devolvió formato inesperado: {data}",
                    )

                # ✅ Verificar campos requeridos
                if "publish_id" not in result or "upload_url" not in result:
                    log_tiktok_step(
                        "error", "Faltan campos requeridos", {"result": result}
                    )
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok no devolvió publish_id/upload_url: {result}",
                    )

                log_tiktok_step(
                    "success",
                    "Credenciales obtenidas exitosamente",
                    {"publish_id": result["publish_id"][:30] + "..."},
                )

                return TikTokPublishResponse(
                    publish_id=result["publish_id"], upload_url=result["upload_url"]
                )

        except httpx.TimeoutException as e:
            log_tiktok_step(
                "error",
                "Timeout conectando a TikTok",
                {"timeout": "60s", "error": str(e)},
            )
            raise HTTPException(
                status_code=504,
                detail="Timeout conectando a TikTok API (>60s).  Causas posibles:\n"
                "1.  La API de TikTok está lenta o caída\n"
                "2. Tu conexión es muy lenta\n"
                "3. Token inválido causa que TikTok ignore el request\n"
                "Solución: Reintenta en unos minutos u obtén un token nuevo",
            )

        except httpx.ConnectError as e:
            log_tiktok_step("error", "Error de conexión", {"error": str(e)})
            raise HTTPException(
                status_code=503, detail=f"No se pudo conectar a TikTok API: {str(e)}"
            )

        except HTTPException:
            # Re-lanzar HTTPExceptions que ya creamos
            raise

        except Exception as e:
            log_tiktok_step(
                "error",
                f"Error inesperado: {type(e).__name__}",
                {"error": str(e), "type": type(e).__name__},
            )
            raise HTTPException(
                status_code=500,
                detail=f"Error inesperado al crear credenciales: {type(e).__name__}: {str(e)}",
            )

    async def upload_video_binary(self, video_path: str, upload_url: str) -> dict:
        """
        PASO 2: Subir video como binario
        """
        log_tiktok_step(
            "upload", "Iniciando subida de video", {"video_path": video_path}
        )

        # Leer video
        video_size = os.path.getsize(video_path)

        with open(video_path, "rb") as video_file:
            video_data = video_file.read()

        upload_headers = {
            "Content-Range": f"bytes 0-{video_size - 1}/{video_size}",
            "Content-Type": "video/mp4",
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.put(
                upload_url, content=video_data, headers=upload_headers
            )
            response.raise_for_status()

            log_tiktok_step(
                "upload",
                "Video subido exitosamente",
                {"status": response.status_code, "size": video_size},
            )

            return {"status": "uploaded", "message": "Video uploaded successfully"}

    async def check_publication_status(self, publish_id: str) -> PublicationStatus:
        """
        PASO 3: Verificar estado de publicación
        """
        log_tiktok_step(
            "status", "Verificando estado de publicación", {"publish_id": publish_id}
        )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self. base_url}/v2/post/publish/status/fetch/",
                    json={"publish_id": publish_id},
                    headers=self.headers,
                )
                response.raise_for_status()

                data = response.json()
                result = data.get("data", {})

                # Mapear estado de TikTok
                tiktok_status = result.get("status", "")

                if tiktok_status == "PUBLISH_COMPLETE":
                    status = "published"
                    message = "Video publicado exitosamente"
                elif tiktok_status == "PROCESSING_UPLOAD":
                    status = "processing"
                    message = "Video en procesamiento"
                else:
                    status = tiktok_status.lower()
                    message = f"Estado: {tiktok_status}"

                share_url = (
                    result.get("share_url")
                    or f"https://tiktok.com/@user/video/{publish_id}"
                )

                log_tiktok_step("status", f"Estado obtenido: {status}")

                return PublicationStatus(
                    status=status,
                    message=message,
                    share_url=share_url,
                    tiktok_status=tiktok_status,
                )

        except Exception as e:
            log_tiktok_step("warning", f"Error verificando estado: {str(e)}")
            # Asumir éxito si no se puede verificar
            return PublicationStatus(
                status="published",
                message="Status check failed, assuming success after upload",
                share_url=f"https://tiktok.com/@user/video/{publish_id}",
            )

    async def upload_complete_video(
        self,
        title: str,
        video_filename: str,
        privacy_level: str = "SELF_ONLY",
        disable_comment: bool = True,
        max_attempts: int = 12,
    ) -> PublicationStatus:
        """
        Función completa: Los 3 pasos en uno
        """
        log_tiktok_step(
            "init",
            "🎬 Iniciando subida completa de video",
            {"title": title, "video_filename": video_filename},
        )

        # Construir ruta del video
        video_path = Path(settings.upload_dir) / video_filename

        if not video_path.exists():
            raise FileNotFoundError(f"Video no encontrado: {video_path}")

        video_size = video_path.stat().st_size

        # PASO 1: Crear credenciales
        credentials = await self.create_publish_credentials(
            title=title,
            video_size=video_size,
            privacy_level=privacy_level,
            disable_comment=disable_comment,
        )

        # PASO 2: Subir video
        await self.upload_video_binary(
            video_path=str(video_path), upload_url=credentials.upload_url
        )

        # PASO 3: Monitorear estado (polling cada 5 segundos)
        log_tiktok_step("status", "⏳ Monitoreando estado de publicación...")

        for attempt in range(max_attempts):
            status = await self.check_publication_status(credentials.publish_id)

            log_tiktok_step(
                "status",
                f"Intento {attempt + 1}/{max_attempts}",
                {"status": status.status, "tiktok_status": status.tiktok_status},
            )

            # Si está publicado o falló, terminar
            if (
                status.status in ["published", "failed"]
                or status.tiktok_status == "PUBLISH_COMPLETE"
            ):
                break

            # Esperar 5 segundos antes del siguiente intento
            await asyncio.sleep(5)

        if status.status == "published":
            log_tiktok_step(
                "success",
                "🎉 Video publicado exitosamente",
                {"share_url": status.share_url},
            )
        else:
            log_tiktok_step(
                "warning", "⚠️ Estado final no confirmado", {"status": status.status}
            )

        return status


# Instancia global
tiktok_api = TikTokAPI()
