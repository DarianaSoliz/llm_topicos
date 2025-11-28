from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router
from app.auth.routes import router as auth_router
from app.legal.routes import router as legal_router  # <--- NUEVO
from app.config import get_settings
from app.utils.logger import logger

settings = get_settings()

app = FastAPI(
    title="TikTok Video Publisher API",
    description="API con OAuth 2.0 para publicar en TikTok",
    version="1.0.0",
    terms_of_service="http://localhost:8001/terms",  # <--- NUEVO
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir rutas
app.include_router(api_router)
app.include_router(auth_router)
app.include_router(legal_router)  # <--- NUEVO


@app.get("/")
async def root():
    return {
        "message": "TikTok Video Publisher API",
        "auth": "/auth/tiktok/login",
        "docs": "/docs",
        "terms": "/terms",
        "privacy": "/privacy",
    }
