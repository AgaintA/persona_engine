function createRecognition() {
  if (typeof window === 'undefined') {
    return null;
  }

  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    return null;
  }

  return new Recognition();
}

export function createBrowserTranscriptionProvider(options = {}) {
  const logger = options.logger || console;
  let recognition = null;
  let active = false;
  let stopReason = 'manual_stop';

  const isSupported = () => Boolean(createRecognition());

  const ensureRecognition = () => {
    if (recognition) {
      return recognition;
    }
    recognition = createRecognition();
    return recognition;
  };

  const start = (config = {}, handlers = {}) => {
    const instance = ensureRecognition();
    if (!instance) {
      handlers.onError?.({ reason: 'recognition_unsupported' });
      return false;
    }

    if (active) {
      return true;
    }

    instance.lang = config.lang || 'zh-CN';
    instance.continuous = Boolean(config.continuous ?? false);
    instance.interimResults = true;
    instance.maxAlternatives = 1;

    instance.onstart = () => {
      active = true;
      handlers.onStart?.({
        lang: instance.lang,
        provider: 'browser_transcription',
        deviceId: config.deviceId || '',
      });
    };

    instance.onresult = (event) => {
      handlers.onResult?.(event);
    };

    instance.onerror = (event) => {
      logger.warn('Speech recognition failed:', event.error);
      active = false;
      handlers.onError?.({ reason: event.error || 'recognition_error' });
    };

    instance.onend = () => {
      active = false;
      handlers.onEnd?.({ reason: stopReason, provider: 'browser_transcription' });
      stopReason = 'manual_stop';
    };

    try {
      instance.start();
      return true;
    } catch (error) {
      logger.warn('Speech recognition start failed:', error);
      handlers.onError?.({ reason: 'recognition_start_failed' });
      return false;
    }
  };

  const stop = (reason = 'manual_stop') => {
    if (!recognition || !active) {
      return;
    }
    stopReason = reason;
    try {
      recognition.stop();
    } catch (error) {
      logger.warn('Speech recognition stop failed:', error);
    }
  };

  const dispose = () => {
    if (recognition) {
      recognition.onstart = null;
      recognition.onresult = null;
      recognition.onerror = null;
      recognition.onend = null;
    }
    stop();
    recognition = null;
    active = false;
  };

  return {
    kind: 'browser_transcription',
    isSupported,
    start,
    stop,
    dispose,
  };
}
