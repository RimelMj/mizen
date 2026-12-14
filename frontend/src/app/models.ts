/** Shapes of the JSON exchanged with the Mizen API (POST /ask). Keep in sync with backend/app/main.py. */
export interface Source {
  number: number;
  reference: string;
  doc_id: string;
  article: number;
  section: string | null;
  language: 'fr' | 'ar';
  score: number;
  text: string;
  cited: boolean;
}

export interface AskResponse {
  answer: string | null;
  sources: Source[];
}

export interface AskRequest {
  question: string;
  k?: number;
  language?: 'fr' | 'ar';
}