import { chunkSpeechText } from './speechChunker';
import { createSpeechProviders } from './providers';
import {
  buildSpeechVisemeTimeline,
  extractProviderSpeechMarkers,
  resolveSpeechVisemeFrame,
} from './visemeEstimator';

function createIntentId() {
  return `speech-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

function sanitizeSpeechText(input) {
  return String(input || '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\[[^\]\n]{1,48}\]/g, ' ')
    .replace(/[\(\[\{<\uFF08\u3010\u300C\u300E\u300A][^)\]\}>\uFF09\u3011\u300D\u300F\u300B\n]{0,48}[\)\]\}>\uFF09\u3011\u300D\u300F\u300B]/g, ' ')
    .replace(/(?:\*{1,2}|_{1,2}|~{1,2})[^*_~\n]{1,48}(?:\*{1,2}|_{1,2}|~{1,2})/g, ' ')
    .replace(/[\u{1F300}-\u{1FAFF}\u2600-\u26FF\u2700-\u27BF]/gu, ' ')
    .replace(/(?:(?<=\s)|(?<=[\u3002\uff0c\uff01\uff1f,.!?]))(?:[:;=8xX]-?[)(DPpOo/\\|]+|[><^][._-]?[><^]|T[_-]?T|Q[_-]?Q|XD|xD|qwq|QwQ|QAQ|qaq|ovo|OvO|\^_\^|>_<)(?=\s|$|[\u3002\uff0c\uff01\uff1f,.!?])/g, ' ')
    .replace(/[`^]+/g, '')
    .replace(/(哈哈|呵呵|呜呜|嘿嘿|嘻嘻|哼哼){3,}/g, '$1')
    .replace(/[!！?？~～]{2,}/g, '。')
    .replace(/\s+/g, ' ')
    .trim();
}

function normalizeRequest(request) {
  const text = sanitizeSpeechText(request?.text || '');
  const chunking = request?.chunking || {};
  const voiceHint = request?.voice_hint || {};
  const chunks = chunkSpeechText(text, {
    softLimit: chunking.soft_limit,
    hardLimit: chunking.hard_limit,
  });

  return {
    id: request?.id || createIntentId(),
    provider: request?.provider || 'browser_speech',
    text,
    chunks,
    behavior: request?.behavior || 'replace',
    ownerId: request?.owner_id || 'assistant',
    priority: Number(request?.priority || 1),
    lang: request?.lang || 'zh-CN',
    rate: Number(voiceHint.rate || 1),
    pitch: Number(voiceHint.pitch || 1),
    volume: Number(voiceHint.volume || 1),
    voiceName: voiceHint.voice_name || '',
    voiceHint,
    meta: request?.metadata || {},
  };
}

function resolveProviderVisemeFrame({ extraInfo = {}, elapsedMs = 0, durationMs = 0 }) {
  const timeline = Array.isArray(extraInfo?.viseme_timeline) ? extraInfo.viseme_timeline : [];
  if (!timeline.length) {
    return null;
  }

  const boundedElapsedMs = Math.min(
    Math.max(Number(elapsedMs || 0), 0),
    Math.max(Number(durationMs || 0), timeline[timeline.length - 1]?.end_time || 0),
  );
  const frame = timeline.find((item) => (
    boundedElapsedMs >= Number(item.start_time || 0)
    && boundedElapsedMs <= Number(item.end_time || 0)
  )) || timeline[timeline.length - 1];
  if (!frame) {
    return null;
  }

  const nextIndex = Math.min(timeline.length - 1, timeline.indexOf(frame) + 1);
  const nextFrame = timeline[nextIndex] || frame;
  const localDuration = Math.max(1, Number(frame.duration_ms || (frame.end_time - frame.start_time) || 1));
  const transition = Math.min(
    1,
    Math.max(0, (boundedElapsedMs - Number(frame.start_time || 0)) / localDuration),
  );

  return {
    visemeId: Number(frame.viseme_id || 0),
    visemeLabel: frame.viseme_label || 'rest',
    visemeNextId: Number(nextFrame.viseme_id || frame.viseme_id || 0),
    visemeTransition: transition,
    visemeOpenness: Number(frame.mouth_open || 0),
    visemeForm: Number(frame.mouth_form || 0),
  };
}

function resolveProviderBlendFrame({ extraInfo = {}, elapsedMs = 0, durationMs = 0 }) {
  const timeline = Array.isArray(extraInfo?.blend_shape_timeline) ? extraInfo.blend_shape_timeline : [];
  if (!timeline.length) {
    return null;
  }

  const boundedElapsedMs = Math.min(
    Math.max(Number(elapsedMs || 0), 0),
    Math.max(Number(durationMs || 0), timeline[timeline.length - 1]?.end_time || 0),
  );

  return timeline.find((item) => (
    boundedElapsedMs >= Number(item.start_time || 0)
    && boundedElapsedMs <= Number(item.end_time || 0)
  )) || timeline[timeline.length - 1];
}

export function createSpeechRuntime(options = {}) {
  const providers = createSpeechProviders(options);
  const fallbackProviderKey = options.providerName || 'browser_speech';
  const listeners = {
    start: () => {},
    end: () => {},
    interrupt: () => {},
    error: () => {},
    voices: () => {},
    chunkstart: () => {},
    chunkend: () => {},
    playbackupdate: () => {},
    queuechange: () => {},
  };

  let activeIntent = null;
  let activeProviderKey = '';
  let queue = [];

  const emit = (name, payload) => {
    listeners[name]?.(payload);
  };

  const resolveProvider = (providerKey) => (
    providers[providerKey]
    || providers[fallbackProviderKey]
    || providers.browser_speech
  );

  const resolveProviderKey = (providerKey) => (
    providers[providerKey] ? providerKey : (providers[fallbackProviderKey] ? fallbackProviderKey : 'browser_speech')
  );

  const emitQueueState = () => {
    emit('queuechange', {
      queueDepth: queue.length,
      activeIntentId: activeIntent?.id || '',
      activeProvider: activeProviderKey,
      speaking: Boolean(activeIntent),
    });
  };

  const sortQueue = () => {
    queue = queue
      .slice()
      .sort((left, right) => (right.priority - left.priority) || left.id.localeCompare(right.id));
  };

  const playNext = () => {
    if (activeIntent || !queue.length) {
      emitQueueState();
      return;
    }
    sortQueue();
    const next = queue.shift();
    emitQueueState();
    if (next) {
      playIntent(next);
    }
  };

  const playIntent = (intent) => {
    const providerKey = resolveProviderKey(intent.provider);
    const provider = resolveProvider(providerKey);
    if (!provider.isSupported() || !intent.chunks.length) {
      emit('error', { reason: 'speech_unavailable', intent });
      activeIntent = null;
      activeProviderKey = '';
      emitQueueState();
      return;
    }

    activeIntent = intent;
    activeProviderKey = providerKey;
    emit('start', {
      ...intent,
      provider: providerKey,
      totalChunks: intent.chunks.length,
    });
    emitQueueState();

    const speakChunk = (index) => {
      if (!activeIntent || activeIntent.id !== intent.id) {
        return;
      }

      const chunk = intent.chunks[index];
      let chunkVisemeTimeline = [];
      let alignmentMode = 'generated_timeline';
      if (!chunk) {
        activeIntent = null;
        activeProviderKey = '';
        emit('end', {
          ...intent,
          provider: providerKey,
          totalChunks: intent.chunks.length,
        });
        emitQueueState();
        playNext();
        return;
      }

      emit('chunkstart', {
        intentId: intent.id,
        provider: providerKey,
        text: chunk,
        chunkIndex: index + 1,
        totalChunks: intent.chunks.length,
        progress: (index + 1) / intent.chunks.length,
      });

      const started = provider.playChunk({
        intent,
        chunk,
        onPlayback: (playback) => {
          const providerViseme = resolveProviderVisemeFrame({
            extraInfo: playback.extraInfo || {},
            elapsedMs: playback.elapsedMs || 0,
            durationMs: playback.durationMs || 0,
          });
          const providerBlend = resolveProviderBlendFrame({
            extraInfo: playback.extraInfo || {},
            elapsedMs: playback.elapsedMs || 0,
            durationMs: playback.durationMs || 0,
          });
          if ((!chunkVisemeTimeline.length) && playback.durationMs > 0) {
            const providerMarkers = extractProviderSpeechMarkers({
              extraInfo: playback.extraInfo || {},
              durationMs: playback.durationMs,
            });
            if (providerMarkers.length) {
              chunkVisemeTimeline = providerMarkers;
              alignmentMode = 'provider_markers';
            } else {
              chunkVisemeTimeline = buildSpeechVisemeTimeline({
                text: chunk,
                durationMs: playback.durationMs,
              });
              alignmentMode = 'generated_timeline';
            }
          }
          const viseme = resolveSpeechVisemeFrame({
            timeline: chunkVisemeTimeline,
            elapsedMs: playback.elapsedMs || 0,
            durationMs: playback.durationMs || 0,
            energy: playback.energy || 0,
          });
          emit('playbackupdate', {
            intentId: intent.id,
            provider: providerKey,
            text: chunk,
            chunkIndex: index + 1,
            totalChunks: intent.chunks.length,
            elapsedMs: playback.elapsedMs || 0,
            durationMs: playback.durationMs || 0,
            progress: playback.progress || 0,
            energy: playback.energy || 0,
            source: playback.source || providerKey,
            visemeId: providerViseme?.visemeId ?? null,
            visemeLabel: providerViseme?.visemeLabel || viseme.label || 'rest',
            visemeSymbol: viseme.symbol || '',
            visemeNextSymbol: viseme.nextSymbol || '',
            visemeNextId: providerViseme?.visemeNextId ?? null,
            visemeTransition: providerViseme?.visemeTransition ?? viseme.transition ?? 0,
            visemeOpenness: providerBlend?.mouth_open ?? providerViseme?.visemeOpenness ?? viseme.openness ?? 0,
            visemeForm: providerBlend?.mouth_form ?? providerViseme?.visemeForm ?? viseme.form ?? 0,
            visemeBlink: providerBlend?.blink ?? null,
            visemeExpressionBias: providerBlend?.expression_bias ?? null,
            visemeSmile: providerBlend?.smile ?? null,
            visemeFrown: providerBlend?.frown ?? null,
            visemeBrowUp: providerBlend?.brow_up ?? null,
            visemeBrowDown: providerBlend?.brow_down ?? null,
            visemeBrowExpression: providerBlend?.brow_expression ?? null,
            alignmentMode: providerBlend ? 'azure_blend_timeline' : (providerViseme ? 'azure_viseme_timeline' : alignmentMode),
          });
        },
        onEnd: () => {
          emit('chunkend', {
            intentId: intent.id,
            provider: providerKey,
            text: chunk,
            chunkIndex: index + 1,
            totalChunks: intent.chunks.length,
          });
          speakChunk(index + 1);
        },
        onError: ({ reason }) => {
          emit('error', { reason: reason || 'speech_error', intent });
          activeIntent = null;
          activeProviderKey = '';
          emitQueueState();
          playNext();
        },
      });

      if (!started) {
        emit('error', { reason: 'speech_unavailable', intent });
        activeIntent = null;
        activeProviderKey = '';
        emitQueueState();
        playNext();
      }
    };

    speakChunk(0);
  };

  const interruptActive = (reason) => {
    if (!activeIntent) {
      return;
    }

    const provider = resolveProvider(activeProviderKey);
    if (!provider.isSupported()) {
      return;
    }

    const interrupted = activeIntent;
    activeIntent = null;
    provider.stopAll(reason);
    activeProviderKey = '';
    emit('interrupt', { reason, intent: interrupted });
    emitQueueState();
  };

  const speak = (request) => {
    const intent = normalizeRequest(request);
    if (!intent.text) {
      return false;
    }

    const provider = resolveProvider(intent.provider);
    if (!provider.isSupported()) {
      emit('error', { reason: 'speech_unsupported', intent });
      return false;
    }

    if (!activeIntent) {
      playIntent(intent);
      return true;
    }

    if (intent.behavior === 'replace') {
      queue = [];
      emitQueueState();
      interruptActive('replace');
      playIntent(intent);
      return true;
    }

    if (intent.behavior === 'interrupt' && intent.priority >= activeIntent.priority) {
      interruptActive('interrupt');
      playIntent(intent);
      return true;
    }

    queue.push(intent);
    sortQueue();
    emitQueueState();
    return true;
  };

  const stopAll = (reason = 'manual_stop') => {
    queue = [];
    emitQueueState();
    Object.values(providers).forEach((provider) => {
      if (provider?.stopAll) {
        provider.stopAll(reason);
      }
    });
    if (activeIntent) {
      emit('interrupt', { reason, intent: activeIntent });
    }
    activeIntent = null;
    activeProviderKey = '';
    emitQueueState();
  };

  const on = (name, handler) => {
    listeners[name] = handler;
  };

  const primeVoices = () => {
    Object.entries(providers).forEach(([providerKey, provider]) => {
      if (!provider.isSupported()) {
        return;
      }
      provider.primeVoices((voices) => emit('voices', voices.map((voice) => ({
        ...voice,
        provider: voice.provider || providerKey,
      }))));
    });
  };

  const dispose = () => {
    stopAll('dispose');
    Object.values(providers).forEach((provider) => provider.dispose?.());
  };

  return {
    speak,
    stopAll,
    on,
    listVoices: () => Object.entries(providers).flatMap(([providerKey, provider]) => (
      provider.listVoices().map((voice) => ({
        ...voice,
        provider: voice.provider || providerKey,
      }))
    )),
    primeVoices,
    dispose,
    isSupported: () => Object.values(providers).some((provider) => provider.isSupported()),
  };
}
