import httpx
import secrets
import hashlib
import base64
from urllib.parse import urlencode
from fastapi import HTTPException
from typing import Optional, Dict
from datetime import datetime, timedelta
from app.config import get_settings

settings = get_settings()


class TikTokOAuth:
    """
    Maneja el flujo OAuth 2.0 de TikTok con PKCE
    """

    OAUTH_BASE_URL = "https://www.tiktok.com/v2/auth/authorize/"
    TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
    REVOKE_URL = "https://open.tiktokapis.com/v2/oauth/revoke/"

    SCOPES = ["user.info.basic", "video.upload", "video.publish"]

    def __init__(self):
        self.client_key = settings.tiktok_client_key
        self.client_secret = settings.tiktok_client_secret
        self.redirect_uri = settings.tiktok_redirect_uri
        self.verifiers: Dict[str, str] = {}

    def generate_code_verifier(self) -> str:
        """Genera un code_verifier aleatorio según RFC 7636"""
        verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8")
        verifier = verifier.replace("=", "").replace("+", "-").replace("/", "_")
        return verifier

    def generate_code_challenge(self, verifier: str) -> str:
        """Genera el code_challenge a partir del verifier"""
        digest = hashlib.sha256(verifier.encode("utf-8")).digest()
        challenge = base64.urlsafe_b64encode(digest).decode("utf-8")
        challenge = challenge.replace("=", "")
        return challenge

    def get_authorization_url(self, state: Optional[str] = None) -> tuple[str, str]:
        """Genera la URL de autorización de TikTok con PKCE"""
        if not state:
            state = secrets.token_urlsafe(32)

        code_verifier = self.generate_code_verifier()
        code_challenge = self.generate_code_challenge(code_verifier)

        self.verifiers[state] = code_verifier

        params = {
            "client_key": self.client_key,
            "scope": ",".join(self.SCOPES),
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }

        auth_url = f"{self.OAUTH_BASE_URL}?{urlencode(params)}"
        return auth_url, state

    async def exchange_code_for_token(self, code: str, state: str) -> dict:
        """
        Intercambia el código de autorización por un access token usando PKCE
        """
        from app.utils.logger import log_tiktok_step

        code_verifier = self.verifiers.get(state)
        if not code_verifier:
            raise HTTPException(
                status_code=400, detail="Code verifier no encontrado - sesión expirada"
            )

        del self.verifiers[state]

        payload = {
            "client_key": self.client_key,
            "client_secret": self.client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": self.redirect_uri,
            "code_verifier": code_verifier,
        }

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Cache-Control": "no-cache",
        }

        log_tiktok_step("auth", "Enviando request a TikTok")

        limits = httpx.Limits(
            max_keepalive_connections=5, max_connections=10, keepalive_expiry=30.0
        )

        transport = httpx.AsyncHTTPTransport(retries=3, limits=limits)

        try:
            async with httpx.AsyncClient(
                timeout=60.0, transport=transport, verify=True, follow_redirects=True
            ) as client:
                response = await client.post(
                    self.TOKEN_URL, data=payload, headers=headers
                )

                log_tiktok_step(
                    "auth", f"Respuesta recibida: Status {response.status_code}"
                )

                if response.status_code != 200:
                    raise HTTPException(
                        status_code=response.status_code,
                        detail=f"TikTok API error (HTTP {response.status_code}): {response.text}",
                    )

                # Parsear JSON
                try:
                    data = response.json()
                except Exception as json_error:
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok devolvió respuesta inválida: {response.text[:200]}",
                    )

                # ✅ CAMBIO CLAVE: Manejar ambos formatos de respuesta
                # Formato 1: {"data": {"access_token": ... }}  (documentación)
                # Formato 2: {"access_token": ...}  (tu caso real)

                if "error" in data:
                    error_msg = data.get(
                        "error_description", data.get("error", "Unknown error")
                    )
                    raise HTTPException(
                        status_code=400, detail=f"TikTok OAuth Error: {error_msg}"
                    )

                # ✅ Intentar extraer de "data" primero, si no existe usar la respuesta directa
                if "data" in data and isinstance(data["data"], dict):
                    token_data = data["data"]
                    log_tiktok_step("auth", "Usando formato con campo 'data'")
                elif "access_token" in data:
                    # TikTok devolvió los tokens directamente (tu caso)
                    token_data = data
                    log_tiktok_step("auth", "Usando formato directo (sin 'data')")
                else:
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok devolvió respuesta en formato desconocido: {data}",
                    )

                # Verificar que access_token existe
                if "access_token" not in token_data:
                    raise HTTPException(
                        status_code=500,
                        detail=f"TikTok no devolvió access_token.  Data: {token_data}",
                    )

                # Construir resultado
                result = {
                    "access_token": token_data.get("access_token"),
                    "refresh_token": token_data.get("refresh_token", ""),
                    "expires_in": token_data.get("expires_in", 86400),
                    "token_type": token_data.get("token_type", "Bearer"),
                    "scope": token_data.get("scope", ""),
                    "open_id": token_data.get("open_id", ""),
                    "refresh_expires_in": token_data.get("refresh_expires_in", 0),
                    "expires_at": datetime.utcnow()
                    + timedelta(seconds=token_data.get("expires_in", 86400)),
                }

                log_tiktok_step(
                    "success",
                    "Tokens obtenidos correctamente",
                    {
                        "access_token": result["access_token"][:20] + "...",
                        "expires_in": result["expires_in"],
                        "scope": result["scope"],
                        "open_id": result["open_id"],
                    },
                )

                return result

        except httpx.ConnectError as e:
            log_tiktok_step("error", f"Error de conexión: {e}")
            raise HTTPException(
                status_code=503,
                detail=f"No se pudo conectar a TikTok API.  Error: {str(e)}",
            )
        except httpx.TimeoutException as e:
            log_tiktok_step("error", f"Timeout: {e}")
            raise HTTPException(
                status_code=504,
                detail=f"Timeout conectando a TikTok API. Error: {str(e)}",
            )
        except HTTPException:
            raise
        except Exception as e:
            log_tiktok_step("error", f"Error inesperado: {type(e).__name__}: {e}")
            raise HTTPException(status_code=500, detail=f"Error inesperado: {str(e)}")

        async def refresh_access_token(self, refresh_token: str) -> dict:
            """
            Renueva un access token usando el refresh token
            """
            from app.utils.logger import log_tiktok_step

            payload = {
                "client_key": self.client_key,
                "client_secret": self.client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            }

            headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "Cache-Control": "no-cache",
            }

            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        self.TOKEN_URL, data=payload, headers=headers
                    )

                    if response.status_code != 200:
                        raise HTTPException(
                            status_code=response.status_code,
                            detail=f"Error renovando token: {response.text}",
                        )

                    data = response.json()

                    # ✅ Manejar ambos formatos
                    if "data" in data and isinstance(data["data"], dict):
                        token_data = data["data"]
                    elif "access_token" in data:
                        token_data = data
                    else:
                        raise HTTPException(
                            status_code=500,
                            detail=f"TikTok devolvió respuesta inesperada: {data}",
                        )

                    result = {
                        "access_token": token_data.get("access_token"),
                        "refresh_token": token_data.get("refresh_token", refresh_token),
                        "expires_in": token_data.get("expires_in", 86400),
                        "expires_at": datetime.utcnow()
                        + timedelta(seconds=token_data.get("expires_in", 86400)),
                    }

                    log_tiktok_step("success", "Token renovado exitosamente")

                    return result

            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(
                    status_code=500, detail=f"Error renovando token: {str(e)}"
                )

    async def revoke_token(self, token: str) -> bool:
        """Revoca un access token"""
        payload = {
            "client_key": self.client_key,
            "client_secret": self.client_secret,
            "token": token,
        }

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(self.REVOKE_URL, data=payload, headers=headers)

            return response.status_code == 200


# Instancia global
tiktok_oauth = TikTokOAuth()
