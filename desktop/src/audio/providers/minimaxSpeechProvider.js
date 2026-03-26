import { attachAudioElementPlaybackMonitor } from './audioElementPlayback';
import { createPlayableAudioSource } from './audioUrl';

export function createMiniMaxSpeechProvider(options = {}) {
  const apiBase = (options.apiBase || '').replace(/\/$/, '');
  let activeAudio = null;
  let activeRequestId = 0;
  let playbackMonitor = null;

  const isSupported = () => typeof window !== 'undefined' && typeof fetch !== 'undefined' && Boolean(apiBase);

  const listVoices = () => (
    isSupported()
      ? [{ name: 'minimax-default', lang: 'zh-CN', provider: 'minimax_speech' }]
      : []
  );

  const playChunk = ({ intent, chunk, onEnd, onError, onPlayback }) => {
    if (!isSupported()) {
      onError?.({ reason: 'speech_unavailable' });
      return false;
    }

    const requestId = ++activeRequestId;
    fetch(`${apiBase}/audio/providers/minimax/speak`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: chunk,
        voice_hint: {
          ...(intent.voiceHint || {}),
          ...(intent.meta || {}),
          ...(intent.voiceName ? { voice_id: intent.voiceName } : {}),
          rate: intent.rate,
          pitch: intent.pitch,
          volume: intent.volume,
          lang: intent.lang,
        },
      }),
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`minimax_proxy_${response.status}`);
        }
        return response.json();
      })
      .then(async (payload) => {
        if (requestId !== activeRequestId) {
          return;
        }
        if (!payload.configured || !payload.audio_data_url) {
          onError?.({ reason: 'minimax_not_configured' });
          return;
        }

        if (activeAudio) {
          playbackMonitor?.cleanup?.();
          activeAudio.pause();
          activeAudio = null;
        }

        const source = await createPlayableAudioSource(payload.audio_data_url);
        const audio = new Audio(source.src);
        activeAudio = audio;
        playbackMonitor = attachAudioElementPlaybackMonitor(audio, {
          onPlayback,
          metadata: {
            extraInfo: payload.extra_info || {},
            providerMeta: {
              traceId: payload.trace_id || '',
              provider: 'minimax_speech',
            },
          },
        });
        audio.onended = () => {
          if (activeAudio === audio) {
            activeAudio = null;
          }
          playbackMonitor?.cleanup?.();
          playbackMonitor = null;
          source.cleanup?.();
          onEnd?.();
        };
        audio.onerror = () => {
          if (activeAudio === audio) {
            activeAudio = null;
          }
          playbackMonitor?.cleanup?.();
          playbackMonitor = null;
          source.cleanup?.();
          onError?.({ reason: 'minimax_audio_playback_failed' });
        };
        audio.play().catch(() => {
          if (activeAudio === audio) {
            activeAudio = null;
          }
          source.cleanup?.();
          onError?.({ reason: 'minimax_audio_playback_failed' });
        });
      })
      .catch((error) => {
        onError?.({ reason: error.message || 'minimax_proxy_failed' });
      });

    return true;
  };

  const stopAll = () => {
    activeRequestId += 1;
    if (activeAudio) {
      playbackMonitor?.cleanup?.();
      playbackMonitor = null;
      activeAudio.pause();
      activeAudio.currentTime = 0;
      activeAudio = null;
    }
  };

  const primeVoices = (handler) => {
    handler?.(listVoices());
  };

  const dispose = () => {
    stopAll();
  };

  return {
    kind: 'minimax_speech',
    isSupported,
    listVoices,
    playChunk,
    stopAll,
    primeVoices,
    dispose,
  };
}
