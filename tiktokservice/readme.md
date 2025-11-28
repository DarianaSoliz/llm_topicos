# 🎬 TikTok Video Publisher - FastAPI

API REST para publicar videos en TikTok usando FastAPI y la TikTok Content Posting API v2.

## 🚀 Instalación

```bash
# Clonar repositorio
git clone <tu-repo>
cd tiktok-fastapi-publisher

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements. txt

# Crear carpetas
mkdir -p uploads/videos

# Configurar . env
cp .env.example .env
# Editar .env con tu TIKTOK_TOKEN
```

## ⚙️ Configuración

Edita `. env`:

```env
TIKTOK_TOKEN=act. tu_token_aqui
```

## 🏃 Ejecutar

```bash
# Desarrollo
python app/main.py

# Producción
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 📖 Uso

### 1. Subir video desde archivo

```bash
curl -X POST "http://localhost:8000/api/tiktok/upload" \
  -F "video=@mi_video.mp4" \
  -F "title=Mi primer video" \
  -F "privacy_level=SELF_ONLY" \
  -F "disable_comment=true"
```

### 2. Verificar estado

```bash
curl "http://localhost:8000/api/tiktok/status/v_pub_12345"
```

## 📚 Documentación

Swagger UI: http://localhost:8000/docs
ReDoc: http://localhost:8000/redoc