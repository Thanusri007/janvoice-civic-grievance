"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { JanVoiceApiError, synthesizeSpeechAudio } from "@/services/api";
import type { LanguageCode } from "@/types/janvoice";

const BACKEND_TTS_LANGUAGES = new Set<LanguageCode>(["te", "ml"]);

interface PlaybackState {
  url: string | null;
  audio: HTMLAudioElement | null;
}

export function useSpeechSynthesis() {
  const [muted, setMuted] = useState(false);
  const [supported, setSupported] = useState(false);
  const [autoplayBlocked, setAutoplayBlocked] = useState(false);
  const [ttsError, setTtsError] = useState<string | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);

  const lastSpokenRef = useRef<string>("");
  // Keep playback state in a single ref to avoid URL revocation races
  const playbackRef = useRef<PlaybackState>({ url: null, audio: null });

  useEffect(() => {
    setSupported(true);
    return () => {
      // Only revoke on unmount, never during active playback
      _stopAudio();
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function _stopAudio() {
    const { audio, url } = playbackRef.current;
    if (audio) {
      audio.pause();
      audio.onended = null;
      audio.onerror = null;
    }
    if (url) {
      URL.revokeObjectURL(url);
    }
    playbackRef.current = { url: null, audio: null };
    setIsPlaying(false);
  }

  const stop = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    _stopAudio();
    setAutoplayBlocked(false);
  }, []);

  const retryPlay = useCallback(async () => {
    const { audio } = playbackRef.current;
    if (!audio) return;
    try {
      await audio.play();
      setAutoplayBlocked(false);
      setTtsError(null);
    } catch {
      setAutoplayBlocked(true);
    }
  }, []);

  const speak = useCallback(
    async (text: string, bcp47: string, language?: LanguageCode) => {
      if (muted || !text.trim()) return;

      // Deduplicate: don't re-request the same utterance twice in a row
      const cacheKey = `${language || bcp47}:${text}`;
      if (lastSpokenRef.current === cacheKey) return;
      lastSpokenRef.current = cacheKey;

      setTtsError(null);
      setAutoplayBlocked(false);

      if (language && BACKEND_TTS_LANGUAGES.has(language)) {
        // Stop previous audio and revoke its URL before fetching the new one
        _stopAudio();

        try {
          const wavBlob = await synthesizeSpeechAudio(text, language);
          const url = URL.createObjectURL(wavBlob);
          const audio = new Audio(url);

          // Attach the new playback state *before* calling play() so that
          // retryPlay() and stop() always find the current audio element.
          playbackRef.current = { url, audio };

          audio.onended = () => {
            setIsPlaying(false);
          };
          audio.onerror = () => {
            setIsPlaying(false);
            setTtsError("Audio playback failed. Try the Play Response button.");
          };

          try {
            await audio.play();
            setIsPlaying(true);
          } catch {
            // Autoplay was blocked by the browser — keep the URL alive so
            // the user can press "Play Response" to start playback manually.
            setAutoplayBlocked(true);
            setIsPlaying(false);
          }
        } catch (err) {
          setTtsError(
            err instanceof JanVoiceApiError
              ? `${err.code}: ${err.message}`
              : "Could not generate local voice response."
          );
        }
        return;
      }

      if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
      try {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = bcp47;
        const voices = window.speechSynthesis.getVoices();
        const match = voices.find((v) =>
          v.lang.toLowerCase().startsWith(bcp47.split("-")[0].toLowerCase())
        );
        if (match) utterance.voice = match;
        window.speechSynthesis.speak(utterance);
      } catch {
        // Optional browser TTS: never crash if unavailable
      }
    },
    // stop is stable (useCallback with no deps), muted and _stopAudio are stable
    [muted, stop]
  );

  const toggleMute = useCallback(() => {
    setMuted((prev) => {
      const next = !prev;
      if (next) stop();
      return next;
    });
  }, [stop]);

  return {
    supported,
    muted,
    isPlaying,
    autoplayBlocked,
    ttsError,
    toggleMute,
    speak,
    retryPlay,
    stop,
  };
}
