export interface ChatRequest {
  message: string;
  top_k?: number;
  similarity_threshold?: number;
}

export interface ChatSource {
  document_id: number;
  document_name: string;
  chunk_id: number;
  chunk_index: number;
  similarity: number;
}

export interface WebSource {
  title: string;
  url: string;
  snippet: string;
}

export interface CompanyAnswer {
  answer: string;
  sources: ChatSource[];
}

export interface CombinedAnswer {
  answer: string;
  source_type: string;
  company_sources: ChatSource[];
  web_sources: WebSource[];
}

export interface ChatResponse {
  question: string;
  company_answer: CompanyAnswer;
  combined_answer: CombinedAnswer;
}