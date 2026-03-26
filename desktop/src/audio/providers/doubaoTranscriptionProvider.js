import { createBrowserTranscriptionProvider } from './browserTranscriptionProvider';

function concatFloat32(chunks) {
  const totalLength = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  const result = new Float32Array(totalLength);
  let offset = 0;
  chunks.forEach((chunk) => {
    result.set(chunk, offset);
    offset += chunk.length;
  });
  return result;
}

function downsampleBuffer(buffer, inputSampleRate, outputSampleRate) {
  if (outputSampleRate >= inputSampleRate) {
    return buffer;
  }

  const ratio = inputSampleRate / outputSampleRate;
  const newLength = Math.round(buffer.length / ratio);
  const result = new Float32Array(newLength);
  let offsetResult = 0;
  let offsetBuffer = 0;

  while (offsetResult < result.length) {
    const nextOffsetBuffer = Math.round((offsetResult + 1) * ratio);
    let accum = 0;
    let count = 0;
    for (let index = offsetBuffer; index < nextOffsetBuffer && index < buffer.length; index += 1) {
      accum += buffer[index];
      count += 1;
    }
    result[offsetResult] = count > 0 ? (accum / count) : 0;
    offsetResult += 1;
    offsetBuffer = nextOffsetBuffer;
  }

  return result;
}

function encodeWav(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + (samples.length * 2));
  const view = new DataView(buffer);

  const writeString = (offset, string) => {
    for (let index = 0; index < string.length; index += 1) {
      view.setUint8(offset + index, string.charCodeAt(index));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + (samples.length * 2), true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeString(36, 'data');
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  samples.forEach((sample) => {
    const clamped = Math.max(-1, Math.min(1, sample));
    view.setInt16(offset, clamped < 0 ? clamped * 0x8000 : clamped * 0x7FFF, true);
    offset += 2;
  });

  return new Blob([buffer], { type: 'audio/wav' });
}

function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      const result = String(reader.result || '');
      const base64 = result.split(',')[1] || '';
      resolve(base64);
    };
    reader.onerror = () => reject(new Error('file_read_failed'));
    reader.readAsDataURL(blob);
  });
}

export function createDoubaoTranscriptionProvider(options = {}) {
  const apiBase = (options.apiBase || '').replace(/\/$/, '');
  const logger = options.logger || console;
  const browserFallback = createBrowserTranscriptionProvider(options);
  const fallbackSupport = () => browserFallback.isSupported();
  let active = false;
  let usingFallback = false;
  let availabilityPromise = null;
  let doubaoConfigured = null;
  let stream = null;
  let audioContext = null;
  let sourceNode = null;
  let processorNode = null;
  let sinkNode = null;
  let pcmChunks = [];
  let captureConfig = { lang: 'zh-CN', silenceMs: 1400 };
  let currentHandlers = {};
  let lastVoiceAt = 0;
  let captureStartedAt = 0;
  let speechStartedAt = 0;
  let hasVoice = false;
  let stopping = false;

  const isSupported = () => (
    typeof window !== 'undefined'
    && typeof navigator !== 'undefined'
    && typeof navigator.mediaDevices?.getUserMedia === 'function'
    && typeof window.AudioContext !== 'undefined'
    && Boolean(apiBase)
  ) || fallbackSupport();

  const cleanupCapture = async () => {
    if (processorNode) {
      processorNode.disconnect();
      processorNode.onaudioprocess = null;
    }
    if (sourceNode) {
      sourceNode.disconnect();
    }
    if (sinkNode) {
      sinkNode.disconnect();
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
    if (audioContext) {
      try {
        await audioContext.close();
      } catch {
        logger.warn('audio context close failed');
      }
    }

    processorNode = null;
    sourceNode = null;
    sinkNode = null;
    stream = null;
    audioContext = null;
  };

  const ensureAvailability = async () => {
    if (doubaoConfigured != null) {
      return doubaoConfigured;
    }
    if (availabilityPromise) {
      return availabilityPromise;
    }

    availabilityPromise = fetch(`${apiBase}/audio/providers/status`)
      .then((response) => response.ok ? response.json() : null)
      .then((payload) => {
        doubaoConfigured = Boolean(payload?.providers?.doubao_transcription?.configured);
        return doubaoConfigured;
      })
      .catch(() => {
        doubaoConfigured = false;
        return false;
      })
      .finally(() => {
        availabilityPromise = null;
      });

    return availabilityPromise;
  };

  const finalizeCapture = async (reason = 'manual_stop') => {
    if (stopping) {
      return;
    }
    stopping = true;
    active = false;

    await cleanupCapture();

    try {
      const merged = concatFloat32(pcmChunks);
      pcmChunks = [];
      if (!merged.length) {
        currentHandlers.onEnd?.({ reason });
        return;
      }

      const downsampled = downsampleBuffer(merged, 48000, 16000);
      const wavBlob = encodeWav(downsampled, 16000);
      const audioBase64 = await blobToBase64(wavBlob);
      const response = await fetch(`${apiBase}/audio/providers/doubao/transcribe`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          audio_base64: audioBase64,
          audio_format: 'wav',
          language: captureConfig.lang || 'zh-CN',
          sample_rate: 16000,
        }),
      });

      if (!response.ok) {
        throw new Error(`doubao_transcribe_${response.status}`);
      }

      const payload = await response.json();
      if (!payload.configured) {
        throw new Error('doubao_transcription_not_configured');
      }

      const text = String(payload.text || '').trim();
      if (text) {
        currentHandlers.onFinal?.({
          text,
          provider: 'doubao_transcription',
          utterances: payload.utterances || [],
          traceId: payload.trace_id || '',
        });
      }
      currentHandlers.onEnd?.({ reason, provider: 'doubao_transcription' });
    } catch (error) {
      logger.warn('Doubao transcription failed:', error);
      currentHandlers.onError?.({ reason: error.message || 'doubao_transcription_failed' });
      currentHandlers.onEnd?.({ reason, provider: 'doubao_transcription' });
    } finally {
      stopping = false;
      hasVoice = false;
      lastVoiceAt = 0;
      captureStartedAt = 0;
      speechStartedAt = 0;
    }
  };

  const startDoubaoCapture = async (config = {}, handlers = {}) => {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        ...(config.deviceId ? { deviceId: { exact: config.deviceId } } : {}),
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });

    pcmChunks = [];
    captureConfig = {
      lang: config.lang || 'zh-CN',
      silenceMs: Number(config.silenceMs || 1400),
    };
    currentHandlers = handlers;
    captureStartedAt = performance.now();
    speechStartedAt = 0;
    audioContext = new window.AudioContext();
    sourceNode = audioContext.createMediaStreamSource(stream);
    processorNode = audioContext.createScriptProcessor(4096, 1, 1);
    sinkNode = audioContext.createGain();
    sinkNode.gain.value = 0;

    processorNode.onaudioprocess = (event) => {
      if (!active) {
        return;
      }

      const input = event.inputBuffer.getChannelData(0);
      pcmChunks.push(new Float32Array(input));
      const energy = Math.sqrt(input.reduce((sum, sample) => sum + (sample * sample), 0) / input.length);
      const peak = input.reduce((max, sample) => Math.max(max, Math.abs(sample)), 0);
      const now = performance.now();
      const startThreshold = Number(config.vadStartThreshold || 0.015);
      const stopThreshold = Number(config.vadStopThreshold || 0.008);
      const minSpeechMs = Number(config.minSpeechMs || 280);
      const maxCaptureMs = Number(config.maxCaptureMs || 15000);

      currentHandlers.onLevel?.({
        rms: energy,
        peak,
        speaking: hasVoice || energy >= startThreshold,
        provider: 'doubao_transcription',
        elapsedMs: Math.max(0, Math.round(now - captureStartedAt)),
      });

      if (energy >= startThreshold) {
        hasVoice = true;
        lastVoiceAt = now;
        if (!speechStartedAt) {
          speechStartedAt = now;
        }
      } else if (hasVoice && energy >= stopThreshold) {
        lastVoiceAt = now;
      } else if (
        hasVoice
        && captureConfig.silenceMs
        && (now - lastVoiceAt) >= captureConfig.silenceMs
        && (speechStartedAt ? (now - speechStartedAt) >= minSpeechMs : true)
      ) {
        hasVoice = false;
        currentHandlers.onSilence?.({ reason: 'silence_commit', ms: captureConfig.silenceMs });
        finalizeCapture('silence_commit');
      } else if (maxCaptureMs && (now - captureStartedAt) >= maxCaptureMs) {
        finalizeCapture('max_duration');
      }
    };

    sourceNode.connect(processorNode);
    processorNode.connect(sinkNode);
    sinkNode.connect(audioContext.destination);
    active = true;
    usingFallback = false;
    handlers.onStart?.({
      lang: captureConfig.lang,
      provider: 'doubao_transcription',
      deviceId: config.deviceId || '',
    });
  };

  const start = (config = {}, handlers = {}) => {
    if (active) {
      return true;
    }

    ensureAvailability()
      .then((configured) => {
        if (!configured) {
          usingFallback = true;
          browserFallback.start(config, handlers);
          return;
        }

        return startDoubaoCapture(config, handlers);
      })
      .catch((error) => {
        logger.warn('Doubao transcription provider bootstrap failed:', error);
        usingFallback = true;
        browserFallback.start(config, handlers);
      });

    return true;
  };

  const stop = (reason = 'manual_stop') => {
    if (usingFallback) {
      browserFallback.stop(reason);
      return;
    }

    if (!active) {
      return;
    }

    finalizeCapture(reason);
  };

  const dispose = () => {
    browserFallback.dispose();
    stop('dispose');
  };

  return {
    kind: 'doubao_transcription',
    usesNativeSilence: true,
    isSupported,
    start,
    stop,
    dispose,
  };
}
