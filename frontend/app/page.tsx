"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  fetchSystemStatus,
  JanVoiceApiError,
  sendAgentTurn,
  trackGrievanceById,
  transcribeAudioBlob,
} from "@/services/api";
import { useSpeechSynthesis } from "@/hooks/useSpeechSynthesis";
import { useVoiceRecorder } from "@/hooks/useVoiceRecorder";
import type {
  AgentTurnResponse,
  GrievanceRecord,
  LanguageCode,
  SystemStatus,
} from "@/types/janvoice";

const LANGUAGES: Array<{ code: LanguageCode; name: string; native: string; bcp47: string }> = [
  { code: "te", name: "Telugu", native: "తెలుగు", bcp47: "te-IN" },
  { code: "en", name: "English", native: "English", bcp47: "en-IN" },
  { code: "hi", name: "Hindi", native: "हिन्दी", bcp47: "hi-IN" },
  { code: "ta", name: "Tamil", native: "தமிழ்", bcp47: "ta-IN" },
  { code: "ml", name: "Malayalam", native: "മലയാളം", bcp47: "ml-IN" },
];

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<"file" | "track">("file");
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);

  const [language, setLanguage] = useState<LanguageCode>("en");
  const [agentState, setAgentState] = useState<AgentTurnResponse | null>(null);
  const [transcriptText, setTranscriptText] = useState("");
  const [lowConfidence, setLowConfidence] = useState(false);

  const [busy, setBusy] = useState(false);
  const [busyLabel, setBusyLabel] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Tracking state
  const [trackId, setTrackId] = useState("");
  const [trackedRecord, setTrackedRecord] = useState<GrievanceRecord | null>(null);
  const [trackError, setTrackError] = useState<string | null>(null);

  const recorder = useVoiceRecorder();
  const tts = useSpeechSynthesis();

  const loadStatus = useCallback(async () => {
    try {
      const status = await fetchSystemStatus();
      setSystemStatus(status);
      setStatusError(null);
    } catch (err) {
      setStatusError(
        err instanceof Error
          ? err.message
          : "Cannot reach JanVoice backend at http://127.0.0.1:8000."
      );
    }
  }, []);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  const currentLangObj = LANGUAGES.find((l) => l.code === language) || LANGUAGES[1];

  const handleStartSession = async (selectedLang: LanguageCode) => {
    setLanguage(selectedLang);
    setErrorMsg(null);
    setTranscriptText("");
    setLowConfidence(false);
    setBusy(true);
    setBusyLabel("Starting session...");
    try {
      const res = await sendAgentTurn({ language: selectedLang, action: "start" });
      setAgentState(res);
      const langInfo = LANGUAGES.find((l) => l.code === selectedLang) || LANGUAGES[1];
      tts.speak(res.agent_message, langInfo.bcp47, selectedLang);
    } catch (err) {
      setErrorMsg(err instanceof JanVoiceApiError ? err.message : "Failed to start session.");
    } finally {
      setBusy(false);
      setBusyLabel("");
    }
  };

  const handleStopAndTranscribe = async () => {
    setErrorMsg(null);
    const blob = await recorder.stopRecording();
    if (!blob) return;

    setBusy(true);
    setBusyLabel("Transcribing speech locally...");
    try {
      const result = await transcribeAudioBlob(blob, language);
      setTranscriptText(result.transcript);
      setLowConfidence(result.low_confidence);
    } catch (err) {
      setErrorMsg(
        err instanceof JanVoiceApiError
          ? `${err.code}: ${err.message}`
          : "Speech transcription failed. You can type your response below."
      );
    } finally {
      setBusy(false);
      setBusyLabel("");
    }
  };

  const handleSendResponse = async (overrideText?: string) => {
    if (!agentState) return;
    const textToSend = (overrideText ?? transcriptText).trim();
    if (!textToSend) {
      setErrorMsg("Please record your voice or type your response before continuing.");
      return;
    }

    setErrorMsg(null);
    setBusy(true);
    setBusyLabel("Processing your response...");
    try {
      const res = await sendAgentTurn({
        session_id: agentState.session_id,
        language,
        action: "message",
        user_input: textToSend,
      });
      setAgentState(res);
      setTranscriptText("");
      setLowConfidence(false);
      tts.speak(res.agent_message, currentLangObj.bcp47, language);
    } catch (err) {
      setErrorMsg(err instanceof JanVoiceApiError ? err.message : "Could not process response.");
    } finally {
      setBusy(false);
      setBusyLabel("");
    }
  };

  const handleUpdateField = async (fieldName: string, fieldValue: string) => {
    if (!agentState) return;
    setErrorMsg(null);
    setBusy(true);
    setBusyLabel("Updating summary...");
    try {
      const res = await sendAgentTurn({
        session_id: agentState.session_id,
        language,
        action: "update_field",
        field_name: fieldName,
        field_value: fieldValue,
      });
      setAgentState(res);
    } catch (err) {
      setErrorMsg(err instanceof JanVoiceApiError ? err.message : "Failed to update field.");
    } finally {
      setBusy(false);
      setBusyLabel("");
    }
  };

  const handleConfirmSave = async () => {
    if (!agentState) return;
    setErrorMsg(null);
    setBusy(true);
    setBusyLabel("Saving grievance...");
    try {
      const res = await sendAgentTurn({
        session_id: agentState.session_id,
        language,
        action: "confirm",
      });
      setAgentState(res);
      tts.speak(res.agent_message, currentLangObj.bcp47, language);
    } catch (err) {
      setErrorMsg(err instanceof JanVoiceApiError ? err.message : "Failed to save grievance.");
    } finally {
      setBusy(false);
      setBusyLabel("");
    }
  };

  const handleTrackSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setTrackError(null);
    setTrackedRecord(null);
    if (!trackId.trim()) {
      setTrackError("Please enter your JanVoice Reference ID.");
      return;
    }
    try {
      const record = await trackGrievanceById(trackId);
      setTrackedRecord(record);
    } catch (err) {
      setTrackError(
        err instanceof JanVoiceApiError ? err.message : "Could not find that reference ID."
      );
    }
  };

  return (
    <main className="container">
      <header className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "12px" }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.6rem", color: "var(--primary)" }}>
            JanVoice — Your Voice, Your Grievance
          </h1>
          <p style={{ margin: "4px 0 0", color: "var(--muted)", fontSize: "0.95rem" }}>
            100% Local &amp; Free Civic Grievance Assistant
          </p>
        </div>
        <div style={{ display: "flex", gap: "8px" }}>
          <button
            type="button"
            className={`btn ${activeTab === "file" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setActiveTab("file")}
          >
            File Grievance
          </button>
          <button
            type="button"
            className={`btn ${activeTab === "track" ? "btn-primary" : "btn-secondary"}`}
            onClick={() => setActiveTab("track")}
          >
            Track Status
          </button>
        </div>
      </header>

      <div className="alert alert-warning" role="note">
        <strong>Demonstration Prototype:</strong> Complaints are saved in the local JanVoice
        SQLite database for demonstration only. They are not submitted to any government portal.
      </div>

      {statusError && (
        <div className="alert alert-error" role="alert">
          <strong>Backend Offline:</strong> {statusError}
        </div>
      )}

      {systemStatus && !systemStatus.speech_model.installed && (
        <div className="alert alert-warning" role="status">
          <strong>Local Speech Model Setup Required:</strong>{" "}
          <code>{systemStatus.speech_model.model_name}</code> is not installed yet. Run{" "}
          <code>python scripts/download_model.py</code> to enable offline voice transcription. You
          can still type your grievance below.
        </div>
      )}

      {activeTab === "track" ? (
        <section className="card" aria-label="Track Grievance">
          <h2 style={{ marginTop: 0 }}>Track Your Demonstration Grievance</h2>
          <form onSubmit={handleTrackSearch} style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
            <input
              type="text"
              className="input"
              placeholder="Enter Reference ID (e.g. JV-20261129-A1B2C3)"
              value={trackId}
              onChange={(e) => setTrackId(e.target.value)}
              aria-label="JanVoice Reference ID"
              style={{ flex: "1 1 260px" }}
            />
            <button type="submit" className="btn btn-primary">
              Search
            </button>
          </form>

          {trackError && (
            <div className="alert alert-error" role="alert" style={{ marginTop: "16px" }}>
              {trackError}
            </div>
          )}

          {trackedRecord && (
            <div className="alert alert-success" style={{ marginTop: "16px" }}>
              <p style={{ margin: "0 0 8px" }}>
                <strong>Reference ID:</strong> {trackedRecord.reference_id}
              </p>
              <p style={{ margin: "0 0 8px" }}>
                <strong>Status:</strong> {trackedRecord.status}
              </p>
              <p style={{ margin: "0 0 8px" }}>
                <strong>Category:</strong> {trackedRecord.category}
              </p>
              <p style={{ margin: "0 0 8px" }}>
                <strong>Location:</strong> {trackedRecord.village}, {trackedRecord.district},{" "}
                {trackedRecord.state}
              </p>
              <p style={{ margin: 0 }}>
                <strong>Complaint:</strong> {trackedRecord.complaint}
              </p>
            </div>
          )}
        </section>
      ) : (
        <>
          {!agentState && (
            <section className="card" aria-label="Select Language">
              <h2 style={{ marginTop: 0 }}>1. Choose Your Language</h2>
              <p style={{ color: "var(--muted)" }}>
                Select the language you want to speak or type in:
              </p>
              <div className="lang-grid">
                {LANGUAGES.map((lang) => (
                  <button
                    key={lang.code}
                    type="button"
                    className={`btn lang-btn ${language === lang.code ? "active" : ""}`}
                    onClick={() => handleStartSession(lang.code)}
                    disabled={busy}
                  >
                    <span style={{ fontSize: "1.2rem" }}>{lang.native}</span>
                    <span style={{ fontSize: "0.85rem", color: "var(--muted)" }}>{lang.name}</span>
                  </button>
                ))}
              </div>
            </section>
          )}

          {agentState && agentState.state !== "SAVED" && (
            <>
              <section className="card" aria-live="polite">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                  <span className="badge">
                    Language: {currentLangObj.native} ({currentLangObj.name})
                  </span>
                  <div style={{ display: "flex", gap: "8px" }}>
                    {tts.supported && (
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ minHeight: "42px", padding: "6px 12px", fontSize: "15px" }}
                        onClick={tts.toggleMute}
                      >
                        {tts.muted ? "Unmute Voice" : "Mute Voice"}
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ minHeight: "42px", padding: "6px 12px", fontSize: "15px" }}
                      onClick={() => {
                        tts.stop();
                        recorder.cancelRecording();
                        setAgentState(null);
                      }}
                    >
                      Start Over
                    </button>
                  </div>
                </div>

                <h2 style={{ marginTop: "16px", marginBottom: "8px", color: "var(--primary)" }}>
                  {agentState.agent_message}
                </h2>
                {tts.autoplayBlocked && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ marginTop: "8px", minHeight: "44px" }}
                    onClick={tts.retryPlay}
                  >
                    Play Response
                  </button>
                )}
                {tts.ttsError && (
                  <div className="alert alert-warning" role="status" style={{ marginTop: "10px", marginBottom: 0 }}>
                    {tts.ttsError}
                  </div>
                )}
              </section>

              {!agentState.ready_for_confirmation ? (
                <section className="card" aria-label="Voice and Text Input">
                  {errorMsg && (
                    <div className="alert alert-error" role="alert">
                      {errorMsg}
                    </div>
                  )}
                  {recorder.error && (
                    <div className="alert alert-error" role="alert">
                      {recorder.error.message}
                    </div>
                  )}

                  {agentState.state === "CLASSIFYING_CATEGORY" && (
                    <div style={{ marginBottom: "16px" }}>
                      <p style={{ margin: "0 0 8px", fontWeight: 600 }}>Quick Category Select:</p>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                        {agentState.suggested_categories.map((cat) => (
                          <button
                            key={cat}
                            type="button"
                            className="btn btn-secondary"
                            style={{ minHeight: "48px", fontSize: "16px" }}
                            onClick={() => handleSendResponse(cat)}
                            disabled={busy}
                          >
                            {cat}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", marginBottom: "16px" }}>
                    {recorder.status !== "recording" ? (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => {
                          tts.stop();
                          recorder.startRecording();
                        }}
                        disabled={busy || recorder.status === "requesting_permission"}
                        style={{ flex: "1 1 220px" }}
                      >
                        {recorder.status === "requesting_permission"
                          ? "Requesting Mic..."
                          : "Start Speaking"}
                      </button>
                    ) : (
                      <>
                        <button
                          type="button"
                          className="btn btn-danger"
                          onClick={handleStopAndTranscribe}
                          style={{ flex: "1 1 180px" }}
                        >
                          Stop &amp; Transcribe ({recorder.durationSeconds}s)
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary"
                          onClick={recorder.cancelRecording}
                        >
                          Cancel
                        </button>
                      </>
                    )}
                  </div>

                  {busy && (
                    <p role="status" style={{ color: "var(--primary)", fontWeight: 600 }}>
                      {busyLabel}
                    </p>
                  )}

                  {lowConfidence && (
                    <div className="alert alert-warning" role="status">
                      Speech recognition confidence was low. Please check and edit the text below if
                      needed.
                    </div>
                  )}

                  <label htmlFor="transcript-box" style={{ display: "block", fontWeight: 600, marginBottom: "6px" }}>
                    Your Response (Edit if needed):
                  </label>
                  <textarea
                    id="transcript-box"
                    className="textarea"
                    rows={3}
                    value={transcriptText}
                    onChange={(e) => setTranscriptText(e.target.value)}
                    placeholder="Your spoken words will appear here, or you can type..."
                  />

                  <div style={{ marginTop: "14px" }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => handleSendResponse()}
                      disabled={busy || !transcriptText.trim()}
                      style={{ width: "100%" }}
                    >
                      Continue
                    </button>
                  </div>
                </section>
              ) : (
                <section className="card" aria-label="Review and Confirm">
                  <h3 style={{ marginTop: 0 }}>Review Your Grievance</h3>
                  {errorMsg && (
                    <div className="alert alert-error" role="alert">
                      {errorMsg}
                    </div>
                  )}

                  <div style={{ display: "grid", gap: "12px" }}>
                    <div>
                      <label htmlFor="edit-complaint" style={{ fontWeight: 600 }}>Complaint</label>
                      <textarea
                        id="edit-complaint"
                        className="textarea"
                        rows={3}
                        defaultValue={agentState.draft.complaint || ""}
                        onBlur={(e) => handleUpdateField("complaint", e.target.value)}
                      />
                    </div>
                    <div>
                      <label htmlFor="edit-category" style={{ fontWeight: 600 }}>Category</label>
                      <select
                        id="edit-category"
                        className="select"
                        value={agentState.draft.category || "Other"}
                        onChange={(e) => handleUpdateField("category", e.target.value)}
                      >
                        {(systemStatus?.categories || ["Drinking water", "Roads and potholes", "Streetlights", "Electricity", "Garbage and sanitation", "Drainage", "Public infrastructure", "Other"]).map((cat) => (
                          <option key={cat} value={cat}>
                            {cat}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label htmlFor="edit-state" style={{ fontWeight: 600 }}>State</label>
                      <input
                        id="edit-state"
                        className="input"
                        defaultValue={agentState.draft.state || ""}
                        onBlur={(e) => handleUpdateField("state", e.target.value)}
                      />
                    </div>
                    <div>
                      <label htmlFor="edit-district" style={{ fontWeight: 600 }}>District</label>
                      <input
                        id="edit-district"
                        className="input"
                        defaultValue={agentState.draft.district || ""}
                        onBlur={(e) => handleUpdateField("district", e.target.value)}
                      />
                    </div>
                    <div>
                      <label htmlFor="edit-village" style={{ fontWeight: 600 }}>Village / Town / Ward</label>
                      <input
                        id="edit-village"
                        className="input"
                        defaultValue={agentState.draft.village || ""}
                        onBlur={(e) => handleUpdateField("village", e.target.value)}
                      />
                    </div>
                  </div>

                  <button
                    type="button"
                    className="btn btn-success"
                    onClick={handleConfirmSave}
                    disabled={busy}
                    style={{ width: "100%", marginTop: "20px" }}
                  >
                    Confirm &amp; Save Complaint
                  </button>
                </section>
              )}
            </>
          )}

          {agentState && agentState.state === "SAVED" && (
            <section className="card" aria-label="Grievance Saved">
              <div className="alert alert-success">
                <h2 style={{ marginTop: 0 }}>Grievance Saved (Local Demo)</h2>
                <p>{agentState.agent_message}</p>
                <p style={{ fontSize: "1.2rem", fontWeight: 700 }}>
                  Reference ID: <code>{agentState.reference_id}</code>
                </p>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => {
                  setAgentState(null);
                  setTranscriptText("");
                }}
              >
                File Another Grievance
              </button>
            </section>
          )}
        </>
      )}
    </main>
  );
}
