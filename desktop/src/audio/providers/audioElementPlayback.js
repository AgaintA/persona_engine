function getSharedAudioContext() {
  if (typeof window === 'undefined') {
    return null;
  }

  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) {
    return null;
  }

  if (!window.__personaEngineAudioContext) {
    window.__personaEngineAudioContext = new AudioContextClass();
  }

  return window.__personaEngineAudioContext;
}

export function attachAudioElementPlaybackMonitor(audio, callbacks = {}) {
  const context = getSharedAudioContext();
  const staticMetadata = callbacks.metadata || {};
  let analyser = null;
  let source = null;
  let animationFrame = 0;
  let closed = false;
  let durationMs = 0;

  const stopLoop = () => {
    if (animationFrame) {
      cancelAnimationFrame(animationFrame);
      animationFrame = 0;
    }
  };

  const cleanup = () => {
    if (closed) {
      return;
    }
    closed = true;
    stopLoop();
    try {
      source?.disconnect();
    } catch {
      // ignore
    }
    try {
      analyser?.disconnect();
    } catch {
      // ignore
    }
    source = null;
    analyser = null;
  };

  if (context) {
    try {
      source = context.createMediaElementSource(audio);
      analyser = context.createAnalyser();
      analyser.fftSize = 1024;
      analyser.smoothingTimeConstant = 0.72;
      source.connect(analyser);
      analyser.connect(context.destination);
    } catch {
      source = null;
      analyser = null;
    }
  }

  const tick = () => {
    if (closed) {
      return;
    }

    let energy = 0;
    if (analyser) {
      const data = new Uint8Array(analyser.fftSize);
      analyser.getByteTimeDomainData(data);
      let sum = 0;
      for (let index = 0; index < data.length; index += 1) {
        const normalized = (data[index] - 128) / 128;
        sum += normalized * normalized;
      }
      energy = Math.min(1, Math.sqrt(sum / data.length) * 2.8);
    }

    const elapsedMs = Math.max(0, (audio.currentTime || 0) * 1000);
    callbacks.onPlayback?.({
      elapsedMs,
      durationMs,
      progress: durationMs > 0 ? Math.min(1, elapsedMs / durationMs) : 0,
      energy,
      source: 'audio_element',
      ...staticMetadata,
    });

    if (!audio.paused && !audio.ended) {
      animationFrame = requestAnimationFrame(tick);
    }
  };

  audio.addEventListener('loadedmetadata', () => {
    durationMs = Number.isFinite(audio.duration) ? audio.duration * 1000 : 0;
    callbacks.onPlayback?.({
      elapsedMs: 0,
      durationMs,
      progress: 0,
      energy: 0,
      source: 'audio_element',
      ...staticMetadata,
    });
  });

  audio.addEventListener('play', async () => {
    if (context?.state === 'suspended') {
      try {
        await context.resume();
      } catch {
        // ignore
      }
    }
    stopLoop();
    animationFrame = requestAnimationFrame(tick);
  });

  audio.addEventListener('pause', () => {
    stopLoop();
  });

  audio.addEventListener('ended', () => {
    callbacks.onPlayback?.({
      elapsedMs: durationMs,
      durationMs,
      progress: 1,
      energy: 0,
      source: 'audio_element',
      ...staticMetadata,
    });
    cleanup();
  });

  audio.addEventListener('error', () => {
    cleanup();
  });

  return {
    cleanup,
  };
}
