"""
Rutas de API para Posts
"""
import os
import uuid
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.database import get_db
from src.api.controllers.posts_controller import PostsController


router = APIRouter(prefix="/api/posts", tags=["Posts"])
controller = PostsController()


# -------------------------
# MODELOS PYDANTIC
# -------------------------

class CreatePostRequest(BaseModel):
    """Modelo para crear un post"""
    title: str
    content: str


class AdaptContentRequest(BaseModel):
    """Modelo para adaptar contenido"""
    networks: Optional[List[str]] = ["facebook", "instagram", "linkedin", "whatsapp"]
    preview_only: Optional[bool] = False


class PublishRequest(BaseModel):
    """Modelo para publicar en redes"""
    image_url: Optional[str] = None


# -------------------------
# ENDPOINTS
# -------------------------

@router.post("")
def create_post(
    request: CreatePostRequest,
    db: Session = Depends(get_db)
):
    """
    POST /api/posts - Crear nuevo post
    
    Crea un post en estado 'draft' que puede ser adaptado y publicado posteriormente.
    
    Args:
        request: Datos del post (title, content)
        
    Returns:
        Post creado con su ID
    """
    try:
        post = controller.create_post(db, request.title, request.content)
        return {
            "success": True,
            "message": "Post creado exitosamente",
            "data": post
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("")
def list_posts(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    GET /api/posts - Listar posts
    
    Lista todos los posts con paginación y filtro opcional por estado.
    
    Query params:
        - skip: Número de posts a omitir (default: 0)
        - limit: Máximo de posts a retornar (default: 100)
        - status: Filtrar por estado (draft, processing, published, failed)
        
    Returns:
        Lista de posts
    """
    try:
        posts = controller.get_posts(db, skip, limit, status)
        return {
            "success": True,
            "count": len(posts),
            "data": posts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{post_id}")
def get_post_details(
    post_id: UUID,
    db: Session = Depends(get_db)
):
    """
    GET /api/posts/:id - Ver detalles de un post
    
    Obtiene los detalles completos de un post incluyendo todas sus publicaciones.
    
    Args:
        post_id: UUID del post
        
    Returns:
        Detalles del post con sus publicaciones
    """
    try:
        post = controller.get_post_details(db, post_id)
        if not post:
            raise HTTPException(status_code=404, detail="Post no encontrado")
        
        return {
            "success": True,
            "data": post
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{post_id}/adapt")
def adapt_content(
    post_id: UUID,
    request: AdaptContentRequest = AdaptContentRequest(),
    db: Session = Depends(get_db)
):
    """
    POST /api/posts/:id/adapt - Adaptar contenido con LLM
    
    Adapta el contenido del post para diferentes redes sociales usando IA.
    Crea registros de Publication en estado 'pending' para cada red.
    
    Args:
        post_id: UUID del post
        request: Configuración de adaptación
            - networks: Lista de redes (default: todas las soportadas)
              Opciones: ["facebook", "instagram", "linkedin", "tiktok", "whatsapp"]
            - preview_only: Si es true, solo muestra preview sin guardar (default: false)
        
    Examples:
        # Adaptar para todas las redes (default)
        POST /api/posts/{id}/adapt
        {}
        
        # Adaptar solo para Facebook e Instagram
        POST /api/posts/{id}/adapt
        {"networks": ["facebook", "instagram"]}
        
        # Vista previa para LinkedIn
        POST /api/posts/{id}/adapt
        {"networks": ["linkedin"], "preview_only": true}
        
    Returns:
        Contenido adaptado para cada red social
    """
    try:
        # Validar redes soportadas
        valid_networks = ["facebook", "instagram", "linkedin", "tiktok", "whatsapp"]
        invalid_networks = [n for n in request.networks if n not in valid_networks]
        
        if invalid_networks:
            raise HTTPException(
                status_code=400,
                detail=f"Redes no soportadas: {invalid_networks}. Válidas: {valid_networks}"
            )
        
        result = controller.adapt_content(
            db,
            post_id,
            request.networks,
            request.preview_only
        )
        
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        
        return {
            "success": True,
            "message": "Contenido adaptado exitosamente" if not request.preview_only else "Vista previa generada",
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{post_id}/publish")
def publish_to_networks(
    post_id: UUID,
    request: PublishRequest,
    db: Session = Depends(get_db)
):
    """
    POST /api/posts/:id/publish - Publicar en redes sociales
    
    Publica el contenido adaptado en todas las redes sociales configuradas.
    Las publicaciones se procesan de forma asíncrona usando Celery.
    
    Args:
        post_id: UUID del post
        request: Configuración de publicación
            - image_url: URL de imagen a usar (opcional)
        
    Returns:
        Estado de las tareas de publicación encoladas
    """
    try:
        result = controller.publish_to_networks(db, post_id, request.image_url)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "message": "Publicaciones encoladas para procesamiento",
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{post_id}/status")
def get_publication_status(
    post_id: UUID,
    db: Session = Depends(get_db)
):
    """
    GET /api/posts/:id/status - Ver estado de publicaciones
    
    Obtiene el estado actual de todas las publicaciones de un post.
    Útil para verificar el progreso después de publicar.
    
    Args:
        post_id: UUID del post
        
    Returns:
        Estado detallado de todas las publicaciones
    """
    try:
        status = controller.get_publication_status(db, post_id)
        
        if "error" in status:
            raise HTTPException(status_code=404, detail=status["error"])
        
        return {
            "success": True,
            "data": status
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    """
    POST /api/posts/upload-image - Subir imagen local
    
    Recibe un archivo de imagen y lo guarda en el servidor,
    devolviendo la URL pública para usar en publicaciones.
    
    Args:
        file: Archivo de imagen a subir
        
    Returns:
        URL pública de la imagen subida
    """
    try:
        # Validar tipo de archivo
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail="El archivo debe ser una imagen"
            )
        
        # Crear directorio si no existe
        upload_dir = "temp_images"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generar nombre único para el archivo
        file_extension = os.path.splitext(file.filename)[1] if file.filename else '.jpg'
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        # Guardar archivo
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        # Construir URL pública (ajustar según tu configuración)
        # Para desarrollo local, usar ruta del servidor
        base_url = os.getenv("BASE_URL", "http://localhost:8000")
        public_url = f"{base_url}/{file_path}"
        
        return {
            "success": True,
            "data": {
                "url": public_url,
                "filename": unique_filename,
                "path": file_path
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir imagen: {str(e)}")


# Router para publicaciones individuales
publications_router = APIRouter(prefix="/api/publications", tags=["Publications"])


@publications_router.post("/{publication_id}/retry")
def retry_publication(
    publication_id: UUID,
    db: Session = Depends(get_db)
):
    """
    POST /api/publications/:id/retry - Reintentar publicación fallida
    
    Reintenta una publicación que falló anteriormente.
    
    Args:
        publication_id: UUID de la publicación a reintentar
        
    Returns:
        Estado actualizado de la publicación
    """
    try:
        from src.api.services.publication_service import PublicationService
        from src.database.models import PublicationStatus
        from src.queue.tasks import publish_to_network_task
        
        pub_service = PublicationService()
        
        # Obtener la publicación
        pub = pub_service.get_publication(db, publication_id)
        if not pub:
            raise HTTPException(status_code=404, detail="Publicación no encontrada")
        
        # Solo reintentar si está fallida o pendiente
        if pub.status not in [PublicationStatus.FAILED, PublicationStatus.PENDING]:
            raise HTTPException(
                status_code=400,
                detail=f"No se puede reintentar una publicación en estado '{pub.status.value}'"
            )
        
        # Encolar nuevamente la tarea
        task = publish_to_network_task.delay(
            str(pub.id),
            pub.network.value,
            pub.adapted_content,
            pub.extra_data.get('image_url') if pub.extra_data else None
        )
        
        # Actualizar estado a processing
        pub_service.update_publication_status(
            db,
            pub.id,
            PublicationStatus.PROCESSING,
            metadata={"task_id": task.id, "retry": True}
        )
        
        return {
            "success": True,
            "message": "Publicación reencolada para procesamiento",
            "data": {
                "publication_id": str(pub.id),
                "network": pub.network.value,
                "status": "processing",
                "task_id": task.id
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GenerateImageRequest(BaseModel):
    """Modelo para generar imagen con IA"""
    post_id: str
    network: str


@router.post("/generate-image")
async def generate_image_with_ai(request: GenerateImageRequest, db: Session = Depends(get_db)):
    """
    POST /api/posts/generate-image - Generar imagen con DALL-E
    
    Genera una imagen usando DALL-E basada en el image_suggestion del preview.
    
    Args:
        request: Post ID y red social
        db: Sesión de base de datos
        
    Returns:
        URL de la imagen generada
    """
    try:
        from src.services.intelligent_publisher import IntelligentPublisher
        from src.api.services.adaptation_service import AdaptationService
        
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not openai_api_key:
            raise HTTPException(
                status_code=500,
                detail="OpenAI API key no configurada"
            )
        
        # Obtener el post
        post = controller.get_post_details(db, UUID(request.post_id))
        if not post:
            raise HTTPException(status_code=404, detail="Post no encontrado")
        
        # Generar preview para obtener image_suggestion
        adaptation_service = AdaptationService(openai_api_key)
        previews = adaptation_service.preview_adaptations(
            post["title"],
            post["content"],
            [request.network]
        )
        
        image_suggestion = previews.get(request.network, {}).get("image_suggestion", "")
        
        if not image_suggestion:
            # Fallback al título y contenido
            image_suggestion = f"Crear una imagen profesional para redes sociales sobre: {post['title']}"
        
        publisher = IntelligentPublisher(openai_api_key)
        
        # Generar imagen usando el método simplificado sin subir a Facebook
        image_url = publisher._generate_and_save_image(image_suggestion)
        
        if not image_url:
            raise HTTPException(
                status_code=500,
                detail="No se pudo generar la imagen"
            )
        
        return {
            "success": True,
            "data": {
                "url": image_url,
                "prompt": image_suggestion
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando imagen: {str(e)}")

