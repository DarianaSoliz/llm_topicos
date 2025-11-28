from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime

router = APIRouter(tags=["Legal"])

templates = Jinja2Templates(directory="app/templates")

# Configuración personalizada (edita estos valores)
CONFIG = {
    "app_name": "TikTok Video Publisher",
    "email_contacto": "soporte@tudominio.com",  # ← CAMBIAR
    "responsable_datos": "Tu Nombre o Empresa",  # ← CAMBIAR
    "año_actual": datetime.now().year,
    "fecha_actual": datetime.now().strftime("%d de %B de %Y"),
}


@router.get("/terms/tiktok{verification_code}.txt", response_class=PlainTextResponse)
async def tiktok_verification(verification_code: str):
    """
    Endpoint para verificación de dominio de TikTok

    TikTok buscará: /terms/tiktokXXXXXXXXXXXXXX.txt
    Debes reemplazar el contenido con tu código real
    """
    # ⚠️ REEMPLAZA CON TU CÓDIGO DE VERIFICACIÓN REAL
    return f"tiktok-developers-site-verification={verification_code}"


# Ruta alternativa en la raíz (por si TikTok busca ahí)
@router.get("/tiktok{verification_code}.txt", response_class=PlainTextResponse)
async def tiktok_verification_root(verification_code: str):
    """
    Verificación en raíz del dominio
    """
    return f"tiktok-developers-site-verification={verification_code}"


@router.get("/terms", response_class=HTMLResponse)
async def terms_of_service(request: Request):
    """
    Términos de Servicio
    """
    return templates.TemplateResponse("terms.html", {"request": request, **CONFIG})


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_policy(request: Request):
    """
    Política de Privacidad
    """
    return templates.TemplateResponse("privacy.html", {"request": request, **CONFIG})


@router.get("/terminos", response_class=HTMLResponse)
async def terminos_servicio(request: Request):
    """
    Alias en español para términos
    """
    return templates.TemplateResponse("terms.html", {"request": request, **CONFIG})


@router.get("/privacidad", response_class=HTMLResponse)
async def politica_privacidad(request: Request):
    """
    Alias en español para privacidad
    """
    return templates.TemplateResponse("privacy.html", {"request": request, **CONFIG})
