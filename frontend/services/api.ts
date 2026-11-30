import type {
  AgentTurnResponse,
  ApiErrorDetail,
  GrievanceRecord,
  LanguageCode,
  SystemStatus,
  TranscriptionResult,
} from "@/types/janvoice";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export class JanVoiceApiError extends Error {
  code: string;
  recoverable: boolean;
  action?: string | null;

  constructor(detail: ApiErrorDetail) {
    super(detail.message);
    this.code = detail.error_code;
    this.recoverable = detail.recoverable;
    this.action = detail.action;
  }
}

async function parseResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    try {
      const body = await res.json();
      if (body?.detail?.error_code) {
        throw new JanVoiceApiError(body.detail as ApiErrorDetail);
      }
      throw new JanVoiceApiError({
        error_code: `HTTP_${res.status}`,
        message: body?.detail || `Request failed with status ${res.status}`,
        recoverable: true,
      });
    } catch (err) {
      if (err instanceof JanVoiceApiError) throw err;
      throw new JanVoiceApiError({
        error_code: `HTTP_${res.status}`,
        message: `Server returned status ${res.status}.`,
        recoverable: true,
      });
    }
  }
  return (await res.json()) as T;
}

export async function fetchSystemStatus(): Promise<SystemStatus> {
  const res = await fetch(`${API_BASE}/api/system/status`, { cache: "no-store" });
  return parseResponse<SystemStatus>(res);
}

export async function transcribeAudioBlob(
  blob: Blob,
  language: LanguageCode
): Promise<TranscriptionResult> {
  const formData = new FormData();
  const ext = blob.type.includes("ogg")
    ? "ogg"
    : blob.type.includes("wav")
    ? "wav"
    : blob.type.includes("mp4")
    ? "mp4"
    : "webm";
  formData.append("audio", blob, `recording.${ext}`);
  formData.append("language", language);

  const res = await fetch(`${API_BASE}/api/speech/transcribe`, {
    method: "POST",
    body: formData,
  });
  return parseResponse<TranscriptionResult>(res);
}

export async function sendAgentTurn(payload: {
  session_id?: string | null;
  language: LanguageCode;
  action: "start" | "message" | "update_field" | "confirm";
  user_input?: string;
  field_name?: string;
  field_value?: string;
}): Promise<AgentTurnResponse> {
  const res = await fetch(`${API_BASE}/api/agent/turn`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseResponse<AgentTurnResponse>(res);
}

export async function trackGrievanceById(referenceId: string): Promise<GrievanceRecord> {
  const cleanId = encodeURIComponent(referenceId.trim());
  const res = await fetch(`${API_BASE}/api/grievances/${cleanId}`, {
    cache: "no-store",
  });
  return parseResponse<GrievanceRecord>(res);
}

export async function synthesizeSpeechAudio(
  text: string,
  language: LanguageCode
): Promise<Blob> {
  const res = await fetch(`${API_BASE}/api/speech/tts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, language }),
  });
  if (!res.ok) {
    await parseResponse(res);
  }
  return await res.blob();
}
