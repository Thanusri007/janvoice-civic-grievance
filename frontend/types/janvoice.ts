export type LanguageCode = "te" | "en" | "hi" | "ta" | "ml";

export interface LanguageInfo {
  code: LanguageCode;
  name: string;
  native_name: string;
  bcp47: string;
}

export interface ModelStatus {
  model_name: string;
  model_dir: string;
  installed: boolean;
  loaded: boolean;
  loading: boolean;
  device: string;
  compute_type: string;
  error: string | null;
}

export interface SystemStatus {
  backend_ready: boolean;
  database_ready: boolean;
  speech_model: ModelStatus;
  supported_languages: Record<string, LanguageInfo>;
  categories: string[];
  demo_notice: string;
}

export interface TranscriptionResult {
  transcript: string;
  language: string;
  language_probability: number;
  duration_seconds: number;
  low_confidence: boolean;
}

export interface GrievanceDraft {
  complaint: string | null;
  category: string | null;
  state: string | null;
  district: string | null;
  village: string | null;
  citizen_name: string | null;
  department: string | null;
  contact_number: string | null;
}

export interface AgentTurnResponse {
  session_id: string;
  language: LanguageCode;
  state: string;
  agent_message: string;
  draft: GrievanceDraft;
  missing_fields: string[];
  suggested_categories: string[];
  ready_for_confirmation: boolean;
  reference_id: string | null;
  saved_grievance: GrievanceRecord | null;
}

export interface GrievanceRecord {
  reference_id: string;
  session_id: string;
  language: string;
  complaint: string;
  category: string;
  state: string;
  district: string;
  village: string;
  citizen_name: string | null;
  department: string | null;
  contact_number: string | null;
  status: string;
  created_at: string;
  demo_disclaimer?: string;
}

export interface ApiErrorDetail {
  error_code: string;
  message: string;
  recoverable: boolean;
  action?: string | null;
}
