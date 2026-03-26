import { createTranscriptionProvider } from './providers';

export function createTranscriptionRuntime(options = {}) {
  const logger = options.logger || console;
  const provider = createTranscriptionProvider(options);
  const listeners = {
    start: () => {},
    interim: () => {},
    final: () => {},
    end: () => {},
    error: () => {},
    silence: () => {},
    level: () => {},
    statechange: () => {},
  };

  let active = false;
  let lastFinalText = '';
  let silenceTimer = null;
  let silenceMs = 1400;
  let stopReason = 'manual_stop';
  let activeProvider = '';
  let startedAt = 0;

  const emit = (name, payload) => {
    listeners[name]?.(payload);
  };

  const emitState = (state, payload = {}) => {
    emit('statechange', {
      state,
      provider: activeProvider || provider.kind || '',
      active,
      ...payload,
    });
  };

  const clearSilenceTimer = () => {
    if (silenceTimer) {
      clearTimeout(silenceTimer);
      silenceTimer = null;
    }
  };

  const armSilenceTimer = () => {
    clearSilenceTimer();
    if (!active || !silenceMs || provider.usesNativeSilence) {
      return;
    }

    silenceTimer = setTimeout(() => {
      silenceTimer = null;
      if (!active) {
        return;
      }
      stopReason = 'silence_commit';
      emit('silence', { reason: stopReason, ms: silenceMs });
      provider.stop(stopReason);
    }, silenceMs);
  };

  const handleProviderResult = (event) => {
    let interimText = '';
    let finalText = lastFinalText;

    armSilenceTimer();

    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const result = event.results[index];
      const text = result[0]?.transcript?.trim() || '';
      if (!text) {
        continue;
      }

      if (result.isFinal) {
        finalText = [lastFinalText, text].filter(Boolean).join(' ').trim();
      } else {
        interimText = [finalText, text].filter(Boolean).join(' ').trim();
      }
    }

    if (interimText) {
      emit('interim', { text: interimText });
    }

    if (finalText && finalText !== lastFinalText) {
      lastFinalText = finalText;
      emit('final', { text: finalText });
    }
  };

  const start = (config = {}) => {
    if (!provider.isSupported()) {
      emit('error', { reason: 'recognition_unsupported' });
      return false;
    }

    if (active) {
      return true;
    }

    lastFinalText = '';
    silenceMs = Number(config.silenceMs || 1400);
    stopReason = 'manual_start';

    return provider.start(config, {
      onStart: ({ lang, provider: providerKey, deviceId }) => {
        active = true;
        activeProvider = providerKey || provider.kind || options.providerName || '';
        startedAt = performance.now();
        emit('start', {
          lang,
          provider: activeProvider,
          deviceId: deviceId || '',
        });
        emitState('listening', {
          lang,
          deviceId: deviceId || '',
          startedAt,
        });
        armSilenceTimer();
      },
      onResult: handleProviderResult,
      onInterim: ({ text }) => {
        if (!text) {
          return;
        }
        armSilenceTimer();
        emit('interim', { text });
      },
      onFinal: ({ text, ...meta }) => {
        const nextText = String(text || '').trim();
        if (!nextText) {
          return;
        }
        lastFinalText = nextText;
        emit('final', {
          text: nextText,
          provider: meta.provider || activeProvider,
          traceId: meta.traceId || '',
          utterances: meta.utterances || [],
          latencyMs: Math.max(0, Math.round(performance.now() - startedAt)),
        });
      },
      onLevel: (payload = {}) => {
        emit('level', {
          rms: Number(payload.rms || 0),
          peak: Number(payload.peak || payload.rms || 0),
          speaking: Boolean(payload.speaking),
          provider: payload.provider || activeProvider,
          elapsedMs: Number(payload.elapsedMs || 0),
        });
      },
      onSilence: ({ reason, ms }) => {
        emit('silence', { reason: reason || 'silence_commit', ms: ms || silenceMs });
        emitState('silence_commit', {
          reason: reason || 'silence_commit',
          silenceMs: ms || silenceMs,
        });
      },
      onError: ({ reason }) => {
        logger.warn('Speech recognition failed:', reason);
        active = false;
        clearSilenceTimer();
        emit('error', { reason: reason || 'recognition_error' });
        emitState('error', {
          reason: reason || 'recognition_error',
        });
      },
      onEnd: ({ provider: providerKey } = {}) => {
        active = false;
        clearSilenceTimer();
        emit('end', {
          text: lastFinalText,
          reason: stopReason,
          provider: providerKey || activeProvider,
          durationMs: startedAt ? Math.max(0, Math.round(performance.now() - startedAt)) : 0,
        });
        emitState('idle', {
          reason: stopReason,
          durationMs: startedAt ? Math.max(0, Math.round(performance.now() - startedAt)) : 0,
        });
        activeProvider = '';
        startedAt = 0;
        stopReason = 'manual_stop';
      },
    });
  };

  const stop = (reason = 'manual_stop') => {
    if (!active) {
      return;
    }

    stopReason = reason;
    clearSilenceTimer();
    provider.stop(reason);
  };

  const on = (name, handler) => {
    listeners[name] = handler;
  };

  const dispose = () => {
    clearSilenceTimer();
    provider.dispose();
    active = false;
    lastFinalText = '';
    stopReason = 'manual_stop';
  };

  return {
    isSupported: () => provider.isSupported(),
    start,
    stop,
    on,
    getState: () => ({
      active,
      provider: activeProvider,
      lastFinalText,
      silenceMs,
    }),
    dispose,
  };
}
