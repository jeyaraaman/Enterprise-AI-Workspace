
const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  is_active: boolean;
}

export interface ChatRequest {
  message: string;
  conversation_id?: number;
  top_k?: number;
  similarity_threshold?: number;
}

export interface ChatSource {
  document_id: number;
  document_name: string;
  chunk_id: number;
  chunk_index: number;
  similarity: number;
  content: string;
}

export interface WebSource {
  title: string;
  url: string;
  snippet: string;
}

export interface ChatResponse {
  question: string;
  conversation_id: number;
  company_answer: {
    answer: string;
    sources: ChatSource[];
  };
  combined_answer: {
    answer: string;
    source_type: string;
    company_sources: ChatSource[];
    web_sources: WebSource[];
  };
}

/**
 * Conversation
 */
export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationMessage {
  id: number;
  role: string;
  content: string;
  source_metadata?: {
    company_sources: ChatSource[];
    web_sources: WebSource[];
  } | null;
  created_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: ConversationMessage[];
}

/**
 * Document
 */
export interface Document {
  id: number;
  owner_id: number;
  filename: string;
  original_filename?: string;
  file_path: string;
  file_type: string;
  file_size: number;
  status?: string;
  created_at: string;
  updated_at?: string;
}

/**
 * Document search
 */
export interface DocumentSearchResult {
  document_id: number;
  document_name: string;
  chunk_id: number;
  chunk_index: number;
  content: string;
  similarity: number;
}

export interface DocumentSearchResponse {
  query: string;
  results: DocumentSearchResult[];
}

/**
 * Login
 */
export async function login(
  email: string,
  password: string
): Promise<LoginResponse> {
  const response = await fetch(`${API_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Invalid email or password");
  }

  return data;
}

/**
 * Register
 */
export async function register(
  fullName: string,
  email: string,
  password: string
): Promise<User> {
  const response = await fetch(`${API_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      full_name: fullName,
      email,
      password,
    }),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Registration failed");
  }

  return data;
}

/**
 * Get current logged-in user
 */
export async function getCurrentUser(
  token: string
): Promise<User> {
  const response = await fetch(`${API_URL}/api/v1/auth/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Authentication failed");
  }

  return data;
}

/**
 * Send chat message
 */
export async function sendChat(
  request: ChatRequest,
  token: string
): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/api/v1/chat/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(request),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to send chat message");
  }

  return data;
}

/**
 * Create conversation
 */
export async function createConversation(
  title: string,
  token: string
): Promise<Conversation> {
  const response = await fetch(
    `${API_URL}/api/v1/conversations/`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ title }),
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to create conversation");
  }

  return data;
}

/**
 * Get all conversations
 */
export async function getConversations(
  token: string
): Promise<Conversation[]> {
  const response = await fetch(
    `${API_URL}/api/v1/conversations/`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to fetch conversations");
  }

  return data;
}

/**
 * Get conversation with messages
 */
export async function getConversation(
  conversationId: number,
  token: string
): Promise<ConversationDetail> {
  const response = await fetch(
    `${API_URL}/api/v1/conversations/${conversationId}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to fetch conversation");
  }

  return data;
}

/**
 * Delete conversation
 */
export async function deleteConversation(
  conversationId: number,
  token: string
): Promise<void> {
  const response = await fetch(
    `${API_URL}/api/v1/conversations/${conversationId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      data?.detail || "Failed to delete conversation"
    );
  }
}

/**
 * Get all documents belonging to current user
 */
export async function getDocuments(
  token: string
): Promise<Document[]> {
  const response = await fetch(`${API_URL}/api/v1/documents/`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to fetch documents");
  }

  return data;
}

/**
 * Get one document
 */
export async function getDocument(
  documentId: number,
  token: string
): Promise<Document> {
  const response = await fetch(
    `${API_URL}/api/v1/documents/${documentId}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Failed to fetch document");
  }

  return data;
}

/**
 * Upload and process a document
 */
export async function uploadDocument(
  file: File,
  token: string
): Promise<Document> {
  const allowedExtensions = /\.(pdf|docx|txt)$/i;

  if (!allowedExtensions.test(file.name)) {
    throw new Error("Only PDF, DOCX, and TXT files are supported.");
  }

  if (file.size === 0) {
    throw new Error("The selected file is empty.");
  }

  if (file.size > 20 * 1024 * 1024) {
    throw new Error("Maximum file size is 20 MB.");
  }

  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(
    `${API_URL}/api/v1/documents/upload`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || `Document upload failed (${response.status}).`
    );
  }

  return data as Document;
}

/**
 * Delete document
 */
export async function deleteDocument(
  documentId: number,
  token: string
): Promise<void> {
  const response = await fetch(
    `${API_URL}/api/v1/documents/${documentId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      data?.detail || "Failed to delete document"
    );
  }
}

/**
 * Search documents semantically
 */
export async function searchDocuments(
  query: string,
  token: string,
  topK: number = 10
): Promise<DocumentSearchResponse> {
  const response = await fetch(
    `${API_URL}/api/v1/documents/search`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        query,
        top_k: topK,
      }),
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data?.detail || "Document search failed");
  }

  return data;
}

/**
 * Default API object
 */
const api = {
  login,
  register,
  getCurrentUser,
  sendChat,
  createConversation,
  getConversations,
  getConversation,
  deleteConversation,
  getDocuments,
  getDocument,
  uploadDocument,
  deleteDocument,
  searchDocuments,
};

export default api;
