import { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import { postsApi } from '../api/client';

interface AdaptationPreview {
  adapted_text: string;
  hashtags: string[];
  image_suggestion: string;
  character_count: number;
  tone: string;
}

const NETWORK_ICONS: Record<string, string> = {
  facebook: '📘',
  instagram: '📷',
  linkedin: '💼',
  whatsapp: '💬',
  tiktok: '🎵',
};

export default function Preview() {
  const { postId } = useParams<{ postId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const { networks, imageUrl } = location.state || {};

  const [previews, setPreviews] = useState<Record<string, AdaptationPreview>>({});
  const [editedContent, setEditedContent] = useState<Record<string, string>>({});
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({});
  const [localImages, setLocalImages] = useState<Record<string, File>>({});
  const [imagePreviewUrls, setImagePreviewUrls] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [publishing, setPublishing] = useState(false);
  const [generatingImage, setGeneratingImage] = useState<Record<string, boolean>>({});
  const [error, setError] = useState('');

  useEffect(() => {
    loadPreviews();
  }, [postId]);

  const loadPreviews = async () => {
    if (!postId) return;

    try {
      setLoading(true);
      
      const result = await postsApi.adaptContent(
        postId,
        networks || ['facebook'],
        true
      );
      setPreviews(result.data.preview);
      
      // Inicializar contenido editable con el texto adaptado
      const initialContent: Record<string, string> = {};
      const initialImages: Record<string, string> = {};
      Object.entries(result.data.preview).forEach(([network, preview]) => {
        initialContent[network] = (preview as AdaptationPreview).adapted_text;
        initialImages[network] = imageUrl || '';
      });
      setEditedContent(initialContent);
      setImageUrls(initialImages);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al cargar previews');
    } finally {
      setLoading(false);
    }
  };

  const handleContentEdit = (network: string, newContent: string) => {
    setEditedContent(prev => ({
      ...prev,
      [network]: newContent
    }));
  };

  const handleImageUrlChange = (network: string, url: string) => {
    setImageUrls(prev => ({
      ...prev,
      [network]: url
    }));
    // Limpiar archivo local si se ingresa URL
    if (url && localImages[network]) {
      setLocalImages(prev => {
        const newImages = { ...prev };
        delete newImages[network];
        return newImages;
      });
      if (imagePreviewUrls[network]) {
        URL.revokeObjectURL(imagePreviewUrls[network]);
        setImagePreviewUrls(prev => {
          const newPreviews = { ...prev };
          delete newPreviews[network];
          return newPreviews;
        });
      }
    }
  };

  const handleGenerateImageAI = async (network: string) => {
    if (!postId) {
      setError('No se encontró el ID del post');
      return;
    }

    setGeneratingImage(prev => ({ ...prev, [network]: true }));
    setError('');

    try {
      const result = await postsApi.generateImage(postId, network);
      const generatedUrl = result.data.url;
      
      // Establecer la URL generada
      setImageUrls(prev => ({
        ...prev,
        [network]: generatedUrl
      }));

      // Limpiar imagen local si existe
      if (localImages[network]) {
        setLocalImages(prev => {
          const newImages = { ...prev };
          delete newImages[network];
          return newImages;
        });
        if (imagePreviewUrls[network]) {
          URL.revokeObjectURL(imagePreviewUrls[network]);
          setImagePreviewUrls(prev => {
            const newPreviews = { ...prev };
            delete newPreviews[network];
            return newPreviews;
          });
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error generando imagen con IA');
    } finally {
      setGeneratingImage(prev => ({ ...prev, [network]: false }));
    }
  };

  const handleLocalImageChange = (network: string, file: File | null) => {
    if (!file) {
      // Remover imagen local
      setLocalImages(prev => {
        const newImages = { ...prev };
        delete newImages[network];
        return newImages;
      });
      if (imagePreviewUrls[network]) {
        URL.revokeObjectURL(imagePreviewUrls[network]);
        setImagePreviewUrls(prev => {
          const newPreviews = { ...prev };
          delete newPreviews[network];
          return newPreviews;
        });
      }
      return;
    }

    // Validar tipo de archivo
    if (!file.type.startsWith('image/')) {
      setError(`El archivo para ${network} debe ser una imagen`);
      return;
    }

    // Validar tamaño (máximo 5MB)
    if (file.size > 5 * 1024 * 1024) {
      setError(`La imagen para ${network} debe ser menor a 5MB`);
      return;
    }

    // Guardar archivo y crear preview
    setLocalImages(prev => ({
      ...prev,
      [network]: file
    }));

    // Crear URL para preview
    const previewUrl = URL.createObjectURL(file);
    setImagePreviewUrls(prev => ({
      ...prev,
      [network]: previewUrl
    }));

    // Limpiar URL de imagen si hay archivo local
    if (imageUrls[network]) {
      setImageUrls(prev => ({
        ...prev,
        [network]: ''
      }));
    }
  };

  const handlePublish = async () => {
    if (!postId) return;

    setPublishing(true);
    setError('');

    try {
      // Adaptar contenido usando el contenido editado
      await postsApi.adaptContent(postId, networks || ['facebook'], false);

      // Subir todas las imágenes locales primero
      const uploadedUrls: Record<string, string> = {};
      for (const network of networks || ['facebook']) {
        if (localImages[network]) {
          try {
            const uploadResult = await postsApi.uploadImage(localImages[network]);
            uploadedUrls[network] = uploadResult.data.url;
          } catch (err) {
            console.error(`Error subiendo imagen para ${network}:`, err);
            setError(`Error subiendo imagen para ${network}`);
            setPublishing(false);
            return;
          }
        }
      }

      // Publicar cada red con su imagen específica
      for (const network of networks || ['facebook']) {
        const finalImageUrl = uploadedUrls[network] || imageUrls[network] || imageUrl;
        await postsApi.publish(postId, finalImageUrl || undefined);
      }

      // Navegar a dashboard
      navigate('/dashboard', { replace: true });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error al publicar');
    } finally {
      setPublishing(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Generando adaptaciones...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-6xl mx-auto px-4">
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Preview de Adaptaciones
          </h1>
          <p className="text-gray-600">
            Revisa cómo se verá tu contenido en cada red social
          </p>
        </div>

        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-md">
            <p className="text-red-800">{error}</p>
          </div>
        )}

        {/* Grid de Previews */}
        <div className="grid md:grid-cols-2 gap-6 mb-6">
          {Object.entries(previews).map(([network, preview]) => (
            <div
              key={network}
              className="bg-white rounded-lg shadow-md p-6 border-t-4 border-blue-500"
            >
              <div className="flex items-center mb-4">
                <span className="text-3xl mr-3">
                  {NETWORK_ICONS[network] || '📱'}
                </span>
                <div>
                  <h3 className="text-xl font-bold capitalize">{network}</h3>
                  <p className="text-sm text-gray-500">
                    {editedContent[network]?.length || 0} caracteres
                  </p>
                </div>
              </div>

              {/* Texto Adaptado - EDITABLE */}
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Texto Adaptado (editable)
                </label>
                <textarea
                  value={editedContent[network] || preview.adapted_text}
                  onChange={(e) => handleContentEdit(network, e.target.value)}
                  className="w-full px-4 py-3 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
                  rows={6}
                  placeholder="Edita el contenido adaptado..."
                />
              </div>

              {/* URL de Imagen - EDITABLE */}
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  URL de Imagen (opcional)
                </label>
                <input
                  type="url"
                  value={imageUrls[network] || ''}
                  onChange={(e) => handleImageUrlChange(network, e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="https://ejemplo.com/imagen.jpg"
                  disabled={!!localImages[network]}
                />
                {imageUrls[network] && (
                  <button
                    onClick={() => handleImageUrlChange(network, '')}
                    className="mt-2 text-sm text-red-600 hover:text-red-800"
                  >
                    ✕ Quitar imagen URL
                  </button>
                )}
              </div>

              {/* Generar Imagen con IA */}
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  O generar imagen con IA
                </label>
                <button
                  onClick={() => handleGenerateImageAI(network)}
                  disabled={generatingImage[network] || !!localImages[network]}
                  className="w-full px-4 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-md hover:from-purple-700 hover:to-blue-700 disabled:from-gray-400 disabled:to-gray-400 disabled:cursor-not-allowed transition-all font-medium flex items-center justify-center gap-2"
                >
                  {generatingImage[network] ? (
                    <>
                      <span className="animate-spin">🎨</span>
                      <span>Generando imagen con DALL-E...</span>
                    </>
                  ) : (
                    <>
                      <span>✨</span>
                      <span>Generar imagen con IA</span>
                    </>
                  )}
                </button>
                <p className="text-xs text-gray-500 mt-2">
                  Genera una imagen única basada en el título y contenido del post
                </p>
              </div>

              {/* Subir Imagen Local */}
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  O subir imagen desde tu computadora
                </label>
                <div className="flex items-center gap-3">
                  <label className="flex-1 cursor-pointer">
                    <div className="border-2 border-dashed border-gray-300 rounded-md p-4 hover:border-blue-500 transition-colors text-center">
                      <input
                        type="file"
                        accept="image/*"
                        onChange={(e) => {
                          const file = e.target.files?.[0] || null;
                          handleLocalImageChange(network, file);
                        }}
                        className="hidden"
                        disabled={!!imageUrls[network]}
                      />
                      <span className="text-sm text-gray-600">
                        {localImages[network]
                          ? `✅ ${localImages[network].name}`
                          : '📎 Seleccionar imagen'}
                      </span>
                    </div>
                  </label>
                  {localImages[network] && (
                    <button
                      onClick={() => handleLocalImageChange(network, null)}
                      className="px-3 py-2 text-sm text-red-600 hover:text-red-800 border border-red-300 rounded-md hover:bg-red-50"
                    >
                      ✕ Quitar
                    </button>
                  )}
                </div>
                {imagePreviewUrls[network] && (
                  <div className="mt-3">
                    <img
                      src={imagePreviewUrls[network]}
                      alt={`Preview ${network}`}
                      className="w-full h-48 object-cover rounded-md border border-gray-300"
                    />
                  </div>
                )}
                {imageUrls[network] && (
                  <div className="mt-3">
                    <img
                      src={imageUrls[network]}
                      alt={`Preview ${network}`}
                      className="w-full h-48 object-cover rounded-md border border-gray-300"
                      onError={(e) => {
                        (e.target as HTMLImageElement).style.display = 'none';
                      }}
                    />
                  </div>
                )}
              </div>

              {/* Hashtags */}
              {preview.hashtags && preview.hashtags.length > 0 && (
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Hashtags Sugeridos
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {preview.hashtags.map((tag, idx) => (
                      <button
                        key={idx}
                        onClick={() => {
                          const currentText = editedContent[network] || preview.adapted_text;
                          if (!currentText.includes(tag)) {
                            handleContentEdit(network, currentText + ' ' + tag);
                          }
                        }}
                        className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm hover:bg-blue-200 cursor-pointer transition-colors"
                      >
                        {tag}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Tono */}
              {preview.tone && (
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Tono
                  </label>
                  <p className="text-gray-600 text-sm">{preview.tone}</p>
                </div>
              )}

              {/* Sugerencia de Imagen */}
              {preview.image_suggestion && !imageUrls[network] && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    💡 Sugerencia de Imagen IA
                  </label>
                  <p className="text-gray-600 text-sm italic bg-yellow-50 p-3 rounded-md border border-yellow-200">
                    {preview.image_suggestion}
                  </p>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Botones de Acción */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="flex gap-4">
            <button
              onClick={() => navigate('/create')}
              className="flex-1 px-6 py-3 bg-gray-600 text-white rounded-md hover:bg-gray-700 transition-colors font-medium"
            >
              ← Volver a Editar
            </button>
            <button
              onClick={handlePublish}
              disabled={publishing}
              className="flex-1 px-6 py-3 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:bg-green-400 disabled:cursor-not-allowed transition-colors font-medium"
            >
              {publishing ? 'Publicando...' : '✅ Confirmar y Publicar'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
