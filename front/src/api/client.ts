import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Tipos
export interface Post {
  id: string;
  title: string;
  content: string;
  status: 'draft' | 'processing' | 'published' | 'failed';
  created_at: string;
  updated_at: string;
  publications_count: number;
}

export interface Publication {
  id: string;
  network: string;
  status: 'pending' | 'processing' | 'published' | 'failed';
  adapted_content: string;
  published_at: string | null;
  error_message: string | null;
  metadata: any;
}

export interface AdaptationPreview {
  adapted_text: string;
  hashtags: string[];
  image_suggestion: string;
  character_count: number;
  tone: string;
}

// API Functions
export const postsApi = {
  // Crear post
  createPost: async (title: string, content: string) => {
    const response = await apiClient.post('/api/posts', { title, content });
    return response.data;
  },

  // Listar posts
  listPosts: async (skip = 0, limit = 100, status?: string) => {
    const response = await apiClient.get('/api/posts', {
      params: { skip, limit, status },
    });
    return response.data;
  },

  // Obtener post
  getPost: async (postId: string) => {
    const response = await apiClient.get(`/api/posts/${postId}`);
    return response.data;
  },

  // Adaptar contenido
  adaptContent: async (
    postId: string,
    networks: string[],
    previewOnly: boolean = false
  ) => {
    const response = await apiClient.post(`/api/posts/${postId}/adapt`, {
      networks,
      preview_only: previewOnly,
    });
    return response.data;
  },

  // Publicar
  publish: async (postId: string, imageUrl?: string) => {
    const response = await apiClient.post(`/api/posts/${postId}/publish`, {
      image_url: imageUrl,
    });
    return response.data;
  },

  // Obtener estado
  getStatus: async (postId: string) => {
    const response = await apiClient.get(`/api/posts/${postId}/status`);
    return response.data;
  },

  // Subir imagen
  uploadImage: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post('/api/posts/upload-image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  // Reintentar publicación
  retryPublication: async (publicationId: string) => {
    const response = await apiClient.post(`/api/publications/${publicationId}/retry`);
    return response.data;
  },

  // Generar imagen con IA
  generateImage: async (postId: string, network: string) => {
    const response = await apiClient.post('/api/posts/generate-image', {
      post_id: postId,
      network,
    });
    return response.data;
  },
};
