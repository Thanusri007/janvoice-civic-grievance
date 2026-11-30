import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import HomePage from "@/app/page";

describe("JanVoice HomePage", () => {
  beforeEach(() => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        backend_ready: true,
        database_ready: true,
        speech_model: {
          model_name: "Systran/faster-whisper-small",
          model_dir: "models/faster-whisper-small",
          installed: false,
          loaded: false,
          loading: false,
          device: "cpu",
          compute_type: "int8",
          error: null,
        },
        supported_languages: {},
        categories: ["Drinking water", "Other"],
        demo_notice: "Demo only",
      }),
    }) as unknown as typeof fetch;
  });

  it("renders title, demo notice, and 5 language buttons", async () => {
    render(<HomePage />);
    expect(screen.getByText(/JanVoice — Your Voice, Your Grievance/i)).toBeTruthy();
    expect(screen.getByText(/Demonstration Prototype/i)).toBeTruthy();
    expect(screen.getByText("తెలుగు")).toBeTruthy();
    expect(screen.getByText("हिन्दी")).toBeTruthy();
    expect(screen.getByText("தமிழ்")).toBeTruthy();
    expect(screen.getByText("മലയാളം")).toBeTruthy();

    await waitFor(() => {
      expect(screen.getByText(/Local Speech Model Setup Required/i)).toBeTruthy();
    });
  });
});
