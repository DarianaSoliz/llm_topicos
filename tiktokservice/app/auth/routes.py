from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from app.auth.tiktok_oauth import tiktok_oauth
from app.utils.logger import log_tiktok_step
import os
from pathlib import Path

router = APIRouter(prefix="/auth/tiktok", tags=["Authentication"])

# Almacenamiento temporal del state
oauth_states = {}


@router.get("/login", response_class=HTMLResponse)
async def tiktok_login():
    """
    Paso 1: Redirige al usuario a TikTok para autorización
    """
    from app.config import get_settings

    settings = get_settings()

    if not settings.tiktok_client_key:
        raise HTTPException(400, "TIKTOK_CLIENT_KEY no configurado en .env")

    if not settings.tiktok_client_key.startswith("aw"):
        log_tiktok_step(
            "warning",
            f"client_key no empieza con 'aw': {settings.tiktok_client_key[:5]}",
        )

    auth_url, state = tiktok_oauth.get_authorization_url()

    oauth_states[state] = True

    log_tiktok_step(
        "auth", "Generando URL de autorización con PKCE", {"state": state[:10] + "..."}
    )

    return f"""
    <html>
        <head>
            <title>Autorizando TikTok... </title>
            <meta http-equiv="refresh" content="2;url={auth_url}">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                }}
                .container {{
                    background: white;
                    color: #333;
                    padding: 40px;
                    border-radius: 10px;
                    max-width: 600px;
                    margin: 0 auto;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.3);
                }}
                .spinner {{
                    border: 4px solid #f3f3f3;
                    border-top: 4px solid #667eea;
                    border-radius: 50%;
                    width: 40px;
                    height: 40px;
                    animation: spin 1s linear infinite;
                    margin: 20px auto;
                }}
                @keyframes spin {{
                    0% {{ transform: rotate(0deg); }}
                    100% {{ transform: rotate(360deg); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎵 Autorizando TikTok</h1>
                <div class="spinner"></div>
                <p>Redirigiendo a TikTok...</p>
                <p><small>Si no se redirige, <a href="{auth_url}">haz clic aquí</a></small></p>
            </div>
        </body>
    </html>
    """


@router.get("/callback", response_class=HTMLResponse)
async def tiktok_callback(
    code: str = Query(..., description="Código de autorización de TikTok"),
    state: str = Query(..., description="State para validación"),
    scopes: str = Query(None, description="Scopes otorgados"),
    error: str = Query(None, description="Error de TikTok"),
    error_description: str = Query(None, description="Descripción del error"),
):
    """
    Paso 2: TikTok redirige aquí después de la autorización
    """
    if error:
        log_tiktok_step("error", f"Error en OAuth: {error}")
        return HTMLResponse(
            f"""
        <html>
            <head><title>Error de Autorización</title></head>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1 style="color: red;">❌ Error de Autorización</h1>
                <p><strong>{error}</strong></p>
                <p>{error_description or 'Sin descripción'}</p>
                <p><a href="/auth/tiktok/login">Intentar nuevamente</a></p>
            </body>
        </html>
        """,
            status_code=400,
        )

    if state not in oauth_states:
        return HTMLResponse(
            """
        <html>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1 style="color: red;">❌ State Inválido</h1>
                <p>Posible ataque CSRF detectado</p>
                <p><a href="/auth/tiktok/login">Iniciar sesión nuevamente</a></p>
            </body>
        </html>
        """,
            status_code=400,
        )

    del oauth_states[state]

    try:
        log_tiktok_step("auth", "Intercambiando código por access token con PKCE...")
        tokens = await tiktok_oauth.exchange_code_for_token(code, state)

        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]

        log_tiktok_step(
            "success",
            "Tokens obtenidos exitosamente",
            {
                "expires_in": tokens["expires_in"],
                "scope": tokens["scope"],
                "open_id": tokens.get("open_id", "N/A"),
            },
        )

        # ✅ Actualizar .env
        env_updated = update_env_file(access_token, refresh_token)

        return HTMLResponse(
            f"""
        <html>
            <head>
                <title>TikTok Autorizado ✅</title>
                <style>
                    body {{
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        padding: 20px;
                        margin: 0;
                    }}
                    .container {{
                        background: white;
                        max-width: 800px;
                        margin: 50px auto;
                        padding: 40px;
                        border-radius: 15px;
                        box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    }}
                    h1 {{ color: #10b981; text-align: center; }}
                    .success-icon {{ 
                        text-align: center; 
                        font-size: 80px;
                        margin: 20px 0;
                    }}
                    .token-box {{
                        background: #f9fafb;
                        border-left: 4px solid #667eea;
                        padding: 20px;
                        margin: 20px 0;
                        border-radius: 5px;
                    }}
                    .token-box h3 {{ 
                        margin-top: 0; 
                        color: #667eea;
                    }}
                    .token-box code {{
                        background: #e5e7eb;
                        padding: 10px;
                        display: block;
                        word-break: break-all;
                        border-radius: 5px;
                        font-size: 12px;
                    }}
                    .info {{ 
                        text-align: center;
                        color: #6b7280;
                        margin-top: 30px;
                    }}
                    .badge {{
                        display: inline-block;
                        background: #10b981;
                        color: white;
                        padding: 5px 15px;
                        border-radius: 20px;
                        font-size: 12px;
                        margin: 5px;
                    }}
                    .warning {{
                        background: #fef3c7;
                        border-left: 4px solid #f59e0b;
                        padding: 15px;
                        margin: 20px 0;
                        border-radius: 5px;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="success-icon">✅</div>
                    <h1>¡Autorización Exitosa!</h1>
                    <p style="text-align: center; font-size: 18px;">
                        Tu aplicación ahora puede publicar videos en TikTok
                    </p>
                    
                    <div style="text-align: center; margin: 20px 0;">
                        <span class="badge">video. upload</span>
                        <span class="badge">video.publish</span>
                        <span class="badge">user.info. basic</span>
                    </div>
                    
                    <div class="token-box">
                        <h3>🔑 Access Token</h3>
                        <code>{access_token}</code>
                        <p style="margin: 10px 0 0 0; font-size: 14px; color: #6b7280;">
                            ⏰ Expira en: {tokens['expires_in']} segundos 
                            ({tokens['expires_in'] // 3600} horas)
                        </p>
                    </div>
                    
                    <div class="token-box">
                        <h3>🔄 Refresh Token</h3>
                        <code>{refresh_token}</code>
                        <p style="margin: 10px 0 0 0; font-size: 14px; color: #6b7280;">
                            Válido por {tokens. get('refresh_expires_in', 31536000) // 86400} días
                        </p>
                    </div>
                    
                    {f'''
                    <div class="token-box">
                        <h3>👤 Open ID (Usuario TikTok)</h3>
                        <code>{tokens.get("open_id", "N/A")}</code>
                    </div>
                    ''' if tokens.get("open_id") else ''}
                    
                    {'<div class="warning"><strong>⚠️ Advertencia:</strong> No se pudo actualizar el archivo .env automáticamente.  Copia los tokens manualmente.</div>' if not env_updated else '<div class="token-box" style="border-left-color: #10b981;"><h3>✅ Tokens Guardados</h3><p>Los tokens se guardaron automáticamente en . env</p></div>'}
                    
                    <div class="info">
                        <p><strong>📋 SIGUIENTE PASO:</strong></p>
                        <p>Copia estos valores a tu archivo <code>.env</code>:</p>
                        <pre style="background: #f0f0f0; padding: 15px; text-align: left; border-radius: 5px; overflow-x: auto;">
TIKTOK_TOKEN={access_token}
TIKTOK_REFRESH_TOKEN={refresh_token}</pre>
                        
                        <p style="margin-top: 30px;">
                            <a href="/docs" style="color: #667eea; text-decoration: none; font-weight: bold;">
                                📚 Ver Documentación de la API →
                            </a>
                        </p>
                        
                        <p style="margin-top: 20px;">
                            <a href="/api/tiktok/health" style="color: #667eea; text-decoration: none;">
                                🔍 Verificar configuración →
                            </a>
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        )

    except Exception as e:
        log_tiktok_step("error", f"Error intercambiando código: {str(e)}")
        return HTMLResponse(
            f"""
        <html>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1 style="color: red;">❌ Error</h1>
                <p><strong>Error obteniendo tokens:</strong></p>
                <pre style="background: #f0f0f0; padding: 15px; text-align: left; max-width: 600px; margin: 20px auto; overflow-x: auto;">
{str(e)}
                </pre>
                <p><a href="/auth/tiktok/login">Intentar nuevamente</a></p>
            </body>
        </html>
        """,
            status_code=500,
        )


def update_env_file(access_token: str, refresh_token: str) -> bool:
    """
    Actualiza el archivo .env con los nuevos tokens

    Returns:
        bool: True si se actualizó correctamente, False si hubo error
    """
    try:
        env_path = Path(". env")

        log_tiktok_step(
            "info", f"Intentando actualizar .env en: {env_path. absolute()}"
        )

        if not env_path.exists():
            log_tiktok_step("warning", ". env no existe, creando nuevo archivo")
            # Crear . env si no existe
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(f"TIKTOK_TOKEN={access_token}\n")
                f.write(f"TIKTOK_REFRESH_TOKEN={refresh_token}\n")
            log_tiktok_step("success", "Archivo .env creado con tokens")
            return True

        # Leer . env existente
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Actualizar o agregar tokens
        token_found = False
        refresh_found = False
        new_lines = []

        for line in lines:
            if line.strip().startswith("TIKTOK_TOKEN="):
                new_lines.append(f"TIKTOK_TOKEN={access_token}\n")
                token_found = True
            elif line.strip().startswith("TIKTOK_REFRESH_TOKEN="):
                new_lines.append(f"TIKTOK_REFRESH_TOKEN={refresh_token}\n")
                refresh_found = True
            else:
                new_lines.append(line)

        # Agregar si no existían
        if not token_found:
            new_lines.append(f"\nTIKTOK_TOKEN={access_token}\n")
        if not refresh_found:
            new_lines.append(f"TIKTOK_REFRESH_TOKEN={refresh_token}\n")

        # Escribir archivo actualizado
        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

        log_tiktok_step("success", "Archivo .env actualizado correctamente")

        # Verificar que se escribió correctamente
        with open(env_path, "r", encoding="utf-8") as f:
            content = f.read()
            if access_token in content and refresh_token in content:
                log_tiktok_step("success", "Tokens verificados en .env")
                return True
            else:
                log_tiktok_step(
                    "error", "Tokens no se encuentran en .env después de escribir"
                )
                return False

    except PermissionError as e:
        log_tiktok_step("error", f"Sin permisos para escribir . env: {e}")
        return False
    except Exception as e:
        log_tiktok_step("error", f"Error actualizando .env: {type(e).__name__}: {e}")
        return False


@router.post("/refresh")
async def refresh_token(refresh_token: str):
    """
    Renovar el access token usando el refresh token
    """
    try:
        tokens = await tiktok_oauth.refresh_access_token(refresh_token)

        # Actualizar . env
        update_env_file(tokens["access_token"], tokens["refresh_token"])

        return {
            "success": True,
            "access_token": tokens["access_token"],
            "expires_in": tokens["expires_in"],
            "expires_at": tokens["expires_at"].isoformat(),
        }
    except Exception as e:
        raise HTTPException(500, f"Error renovando token: {str(e)}")


@router.post("/revoke")
async def revoke_token(token: str):
    """
    Revocar un access token
    """
    success = await tiktok_oauth.revoke_token(token)
    return {
        "success": success,
        "message": "Token revocado" if success else "Error revocando token",
    }


@router.get("/debug")
async def debug_oauth_config():
    """
    Muestra la configuración actual de OAuth
    """
    from app.config import get_settings
    from app.auth.tiktok_oauth import tiktok_oauth
    from urllib.parse import urlencode

    settings = get_settings()

    test_params = {
        "client_key": settings.tiktok_client_key,
        "scope": ",".join(tiktok_oauth.SCOPES),
        "response_type": "code",
        "redirect_uri": settings.tiktok_redirect_uri,
        "state": "debug_state",
    }

    test_url = f"{tiktok_oauth.OAUTH_BASE_URL}?{urlencode(test_params)}"

    # Verificar si . env existe
    env_path = Path(".env")
    env_exists = env_path.exists()
    env_writable = (
        os.access(env_path, os.W_OK) if env_exists else os.access(Path(". "), os.W_OK)
    )

    return {
        "client_key": settings.tiktok_client_key[:10] + "***",
        "client_key_valid": settings.tiktok_client_key.startswith("aw"),
        "redirect_uri": settings.tiktok_redirect_uri,
        "redirect_uri_valid": not settings.tiktok_redirect_uri.endswith("/"),
        "scopes": tiktok_oauth.SCOPES,
        "scope_string": ",".join(tiktok_oauth.SCOPES),
        "token_configured": bool(settings.tiktok_token),
        "refresh_token_configured": bool(settings.tiktok_refresh_token),
        "env_file_exists": env_exists,
        "env_file_writable": env_writable,
        "env_file_path": str(env_path.absolute()),
        "test_authorization_url": test_url,
    }


@router.get("/test")
async def test_tokens():
    """
    Probar si los tokens actuales funcionan
    """
    from app.config import get_settings

    settings = get_settings()

    if not settings.tiktok_token:
        raise HTTPException(
            400, "No hay token configurado.  Ejecuta /auth/tiktok/login primero"
        )

    return {
        "token_configured": True,
        "token_preview": settings.tiktok_token[:20] + ".. .",
        "refresh_token_configured": bool(settings.tiktok_refresh_token),
        "message": "Token configurado correctamente.  Puedes usar /api/tiktok/upload",
    }
