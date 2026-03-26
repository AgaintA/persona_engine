function getSpeechSynthesisInstance() {
  if (typeof window === 'undefined') {
    return null;
  }
  return window.speechSynthesis || null;
}

export function createBrowserSpeechProvider(options = {}) {
  const synth = getSpeechSynthesisInstance();
  const logger = options.logger || console;
  let voicesChangedHandler = null;
  let progressTimer = null;
  let activeUtterance = null;
  let lastElapsedMs = 0;

  const isSupported = () => Boolean(synth && typeof window.SpeechSynthesisUtterance !== 'undefined');

  const listVoices = () => {
    if (!isSupported()) {
      return [];
    }
    return synth.getVoices() || [];
  };

  const pickVoice = (intent) => {
    const voices = listVoices();
    if (!voices.length) {
      return null;
    }

    if (intent.voiceName) {
      const exact = voices.find((voice) => voice.name === intent.voiceName);
      if (exact) {
        return exact;
      }
    }

    const lang = String(intent.lang || '').toLowerCase();
    const langMatch = voices.find((voice) => voice.lang?.toLowerCase().startsWith(lang));
    if (langMatch) {
      return langMatch;
    }

    return voices[0] || null;
  };

  const clearProgressTimer = () => {
    if (progressTimer) {
      clearInterval(progressTimer);
      progressTimer = null;
    }
  };

  const playChunk = ({ intent, chunk, onEnd, onError, onPlayback }) => {
    if (!isSupported()) {
      onError?.({ reason: 'speech_unavailable' });
      return false;
    }

    const utterance = new window.SpeechSynthesisUtterance(chunk);
    activeUtterance = utterance;
    utterance.lang = intent.lang;
    utterance.rate = intent.rate;
    utterance.pitch = intent.pitch;
    utterance.volume = intent.volume;
    const estimatedDurationMs = Math.max(380, (chunk.length / Math.max(0.8, intent.rate || 1)) * 105);

    const voice = pickVoice(intent);
    if (voice) {
      utterance.voice = voice;
    }

    utterance.onboundary = (event) => {
      const charIndex = Number(event.charIndex || 0);
      const progress = chunk.length ? Math.min(1, charIndex / chunk.length) : 0;
      lastElapsedMs = estimatedDurationMs * progress;
      onPlayback?.({
        elapsedMs: lastElapsedMs,
        durationMs: estimatedDurationMs,
        progress,
        energy: 0.24 + (Math.max(0, Math.sin(progress * Math.PI * 8)) * 0.22),
        source: 'speech_synthesis',
      });
    };
    utterance.onend = () => {
      clearProgressTimer();
      activeUtterance = null;
      onPlayback?.({
        elapsedMs: estimatedDurationMs,
        durationMs: estimatedDurationMs,
        progress: 1,
        energy: 0,
        source: 'speech_synthesis',
      });
      onEnd?.();
    };
    utterance.onerror = (event) => {
      clearProgressTimer();
      activeUtterance = null;
      logger.warn('Speech synthesis failed:', event.error);
      onError?.({ reason: event.error || 'speech_error' });
    };

    lastElapsedMs = 0;
    onPlayback?.({
      elapsedMs: 0,
      durationMs: estimatedDurationMs,
      progress: 0,
      energy: 0,
      source: 'speech_synthesis',
    });
    clearProgressTimer();
    progressTimer = setInterval(() => {
      lastElapsedMs = Math.min(estimatedDurationMs, lastElapsedMs + 90);
      const progress = estimatedDurationMs ? Math.min(1, lastElapsedMs / estimatedDurationMs) : 0;
      onPlayback?.({
        elapsedMs: lastElapsedMs,
        durationMs: estimatedDurationMs,
        progress,
        energy: 0.18 + (Math.max(0, Math.sin(progress * Math.PI * 10)) * 0.16),
        source: 'speech_synthesis',
      });
    }, 90);

    synth.speak(utterance);
    return true;
  };

  const stopAll = () => {
    if (!isSupported()) {
      return;
    }
    clearProgressTimer();
    activeUtterance = null;
    synth.cancel();
  };

  const primeVoices = (handler) => {
    if (!isSupported()) {
      handler?.([]);
      return;
    }

    voicesChangedHandler = () => handler?.(listVoices());
    voicesChangedHandler();
    synth.onvoiceschanged = voicesChangedHandler;
  };

  const dispose = () => {
    stopAll();
    if (synth) {
      synth.onvoiceschanged = null;
    }
    voicesChangedHandler = null;
  };

  return {
    kind: 'browser_speech',
    isSupported,
    listVoices,
    playChunk,
    stopAll,
    primeVoices,
    dispose,
  };
}
