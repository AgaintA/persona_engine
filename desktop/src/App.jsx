import React, { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { createSpeechRuntime } from './audio/speechRuntime';
import { createTranscriptionRuntime } from './audio/transcriptionRuntime';
import ChatPanel from './components/ChatPanel';
import PersonaCardModal from './components/PersonaCardModal';
import { SPEECH_PROVIDER_OPTIONS, VOICE_PRESETS } from './constants/audioOptions';
import { createTranslator, getInitialLanguage } from './i18n';
import {
  clearImportedLive2DModels,
  fetchModelCatalogWithSummary,
  importLive2DModelZip,
  resetLive2DAssetRegistry,
} from './live2d/modelLoader';
import { DEFAULT_MODEL_URL, DEFAULT_STAGE_SCALE, MAX_STAGE_SCALE, MIN_STAGE_SCALE } from './live2d/sceneStore';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8001';
const Live2DViewer = lazy(() => import('./components/Live2DViewer'));
const AUDIO_PROVIDER_FALLBACK_ORDER = ['azure_speech', 'minimax_speech', 'doubao_speech', 'browser_speech'];
const CLIENT_PREFERENCES_KEY = 'persona_engine_client_preferences_v2';

const REPLAY_SCENARIOS = {
  ritual: {
    label: 'Ritual',
    steps: [
      { kind: 'interaction', atMs: 0, payload: { interactionType: 'tap', target: 'head', intensity: 0.72, durationMs: 120 } },
      { kind: 'interaction', atMs: 300, payload: { interactionType: 'tap', target: 'head', intensity: 0.74, durationMs: 110 } },
      { kind: 'interaction', atMs: 600, payload: { interactionType: 'tap', target: 'head', intensity: 0.73, durationMs: 125 } },
      { kind: 'message', atMs: 1300, text: 'This small rhythm feels like it is becoming one of our habits.' },
    ],
  },
  memory: {
    label: 'Memory',
    steps: [
      { kind: 'message', atMs: 0, text: 'I liked the calm way you held that moment just now.' },
      { kind: 'message', atMs: 1200, text: 'It leaves behind a stable feeling that is easy to remember.' },
    ],
  },
  overload: {
    label: 'Cooldown',
    steps: [
      { kind: 'message', atMs: 0, text: 'It feels like we are starting to form a rhythm.' },
      { kind: 'message', atMs: 250, text: 'And the feeling keeps building.' },
      { kind: 'message', atMs: 500, text: 'I can tell you are storing pieces of this.' },
      { kind: 'message', atMs: 750, text: 'Now let us see whether the stage feedback stays paced.' },
    ],
  },
};

function resolveCueLevel(salience) {
  const value = Number(salience || 0);
  if (value >= 0.82) {
    return 'high';
  }
  if (value >= 0.58) {
    return 'medium';
  }
  return 'low';
}

function resolveCueDuration(level) {
  return {
    high: 5200,
    medium: 3600,
    low: 2200,
  }[level] || 3000;
}

function buildCue(base) {
  const level = resolveCueLevel(base.salience);
  return {
    ...base,
    level,
    durationMs: resolveCueDuration(level),
  };
}

function clampSpeechRate(value) {
  return Math.min(1.15, Math.max(0.1, Number(value || 1)));
}

function clampStageScale(value) {
  return Math.min(MAX_STAGE_SCALE, Math.max(MIN_STAGE_SCALE, Number(value || DEFAULT_STAGE_SCALE)));
}

function clampVadThreshold(value, fallback) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return fallback;
  }
  return Math.min(0.08, Math.max(0.001, numeric));
}

function clampCaptureMs(value, fallback, min, max) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return fallback;
  }
  return Math.min(max, Math.max(min, Math.round(numeric)));
}

async function enumerateAudioInputDevices() {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices?.enumerateDevices) {
    return [];
  }

  const devices = await navigator.mediaDevices.enumerateDevices();
  return devices
    .filter((device) => device.kind === 'audioinput')
    .map((device, index) => ({
      deviceId: device.deviceId,
      label: device.label || `Microphone ${index + 1}`,
      groupId: device.groupId || '',
    }));
}

function readClientPreferences() {
  if (typeof window === 'undefined') {
    return {};
  }

  try {
    const raw = window.localStorage.getItem(CLIENT_PREFERENCES_KEY);
    if (!raw) {
      return {};
    }
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeClientPreferences(prefs) {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.setItem(CLIENT_PREFERENCES_KEY, JSON.stringify(prefs));
}

function buildPersonaCardDraft(profile) {
  return {
    displayName: profile?.display_name || '\u5c0f\u4e00',
    age: profile?.persona_card?.age == null ? '' : String(profile.persona_card.age),
    occupation: profile?.persona_card?.occupation || '',
  };
}

function shouldOpenPersonaOnboarding(profile) {
  return !profile?.persona_card?.is_customized;
}

function derivePresentationCue(debug) {
  if (!debug) {
    return null;
  }

  const events = debug.events || [];
  const latestByType = (eventType) => events.filter((event) => event.event_type === eventType).slice(-1)[0] || null;
  const behaviorPolicy = debug.behavior_policy || {};

  const latestRepair = latestByType('repair');
  if (latestRepair) {
    return buildCue({
      id: `event-${latestRepair.event_id || latestRepair.created_at || Date.now()}`,
      type: 'relationship',
      intent: 'repair',
      label: latestRepair.title || 'Repair',
      summary: latestRepair.summary || '',
      salience: Math.max(0.62, Number(latestRepair.salience || 0)),
      createdAt: latestRepair.created_at || new Date().toISOString(),
      source: 'event',
    });
  }

  const ritualEvents = (debug.events || []).filter((event) => event.event_type === 'ritual_formation');
  const latestRitualEvent = ritualEvents[ritualEvents.length - 1];
  if (latestRitualEvent) {
    return buildCue({
      id: `event-${latestRitualEvent.event_id || latestRitualEvent.created_at || Date.now()}`,
      type: 'relationship',
      intent: 'ritual',
      label: latestRitualEvent.title || 'Ritual Formation',
      summary: latestRitualEvent.summary || '',
      salience: latestRitualEvent.salience || 0,
      createdAt: latestRitualEvent.created_at || new Date().toISOString(),
      source: 'event',
    });
  }

  const newRelationshipMemories = (debug.new_memories || []).filter(
    (memory) => memory.type === 'relationship_memory',
  );
  const latestMemory = newRelationshipMemories[0];
  if (latestMemory) {
    return buildCue({
      id: `memory-${latestMemory.memory_id || latestMemory.created_at || Date.now()}`,
      type: 'relationship',
      intent: 'memory',
      label: 'Relationship Memory',
      summary: latestMemory.summary || latestMemory.detail || '',
      salience: latestMemory.salience || 0,
      createdAt: latestMemory.created_at || new Date().toISOString(),
      source: 'memory',
    });
  }

  const latestCoCreation = latestByType('co_creation_milestone');
  if (latestCoCreation) {
    return buildCue({
      id: `event-${latestCoCreation.event_id || latestCoCreation.created_at || Date.now()}`,
      type: 'relationship',
      intent: 'invite',
      label: latestCoCreation.title || 'Co-creation',
      summary: latestCoCreation.summary || '',
      salience: Math.max(0.56, Number(latestCoCreation.salience || 0)),
      createdAt: latestCoCreation.created_at || new Date().toISOString(),
      source: 'event',
    });
  }

  if (behaviorPolicy.spontaneous_mode === 'gentle_memory_pull') {
    return buildCue({
      id: `policy-memory-${Date.now()}`,
      type: 'micro',
      intent: 'memory',
      label: 'Memory pull',
      summary: behaviorPolicy.yearning_thread || '',
      salience: 0.6,
      createdAt: new Date().toISOString(),
      source: 'policy',
    });
  }

  if (behaviorPolicy.spontaneous_mode === 'soft_follow_up') {
    return buildCue({
      id: `policy-follow-${Date.now()}`,
      type: 'micro',
      intent: 'invite',
      label: 'Soft follow-up',
      summary: behaviorPolicy.yearning_thread || '',
      salience: 0.52,
      createdAt: new Date().toISOString(),
      source: 'policy',
    });
  }

  if (behaviorPolicy.spontaneous_mode === 'tiny_preference') {
    return buildCue({
      id: `policy-pref-${Date.now()}`,
      type: 'affect',
      intent: behaviorPolicy.yearning_thread === 'ritual' ? 'playful' : 'warmth',
      label: 'Tiny preference',
      summary: behaviorPolicy.yearning_thread || '',
      salience: 0.48,
      createdAt: new Date().toISOString(),
      source: 'policy',
    });
  }

  return null;
}

function isSpeechProviderConfigured(providerKey, providerStatus) {
  if (providerKey === 'browser_speech') {
    return true;
  }
  return Boolean(providerStatus?.[providerKey]?.configured);
}

function resolveSpeechProvider(intentProvider, preferredProvider, defaultProvider, providerStatus) {
  const candidates = [];
  if (preferredProvider && preferredProvider !== 'auto') {
    candidates.push(preferredProvider);
  }
  if (intentProvider) {
    candidates.push(intentProvider);
  }
  if (defaultProvider) {
    candidates.push(defaultProvider);
  }
  AUDIO_PROVIDER_FALLBACK_ORDER.forEach((providerKey) => candidates.push(providerKey));

  const uniqueCandidates = [...new Set(candidates.filter(Boolean))];
  const resolvedProvider = uniqueCandidates.find((providerKey) => (
    isSpeechProviderConfigured(providerKey, providerStatus)
  )) || 'browser_speech';
  const requestedProvider = preferredProvider && preferredProvider !== 'auto'
    ? preferredProvider
    : intentProvider;

  return {
    provider: resolvedProvider,
    fallbackUsed: Boolean(requestedProvider) && resolvedProvider !== requestedProvider,
  };
}

function buildVoicePreviewIntent(audioState, text) {
  const resolution = resolveSpeechProvider(
    '',
    audioState?.preferredProvider,
    audioState?.defaultProvider,
    audioState?.providerStatus,
  );
  return {
    provider: resolution.provider,
    text,
    behavior: 'replace',
    priority: 3,
    lang: 'zh-CN',
    voice_hint: {
      rate: clampSpeechRate(audioState?.speechRate || 0.72),
      pitch: 0.98,
      volume: 0.92,
      voice_name: audioState?.voiceName || '',
    },
    metadata: {
      preview: true,
      requested_provider: audioState?.preferredProvider || 'auto',
      resolved_provider: resolution.provider,
    },
  };
}

function App() {
  const initialPrefs = readClientPreferences();
  const [language, setLanguage] = useState(() => getInitialLanguage());
  const [agentId] = useState('agent_001');
  const [userId] = useState('user_001');
  const [profile, setProfile] = useState(null);
  const [personaCardDraft, setPersonaCardDraft] = useState(() => buildPersonaCardDraft(null));
  const [personaCardModalOpen, setPersonaCardModalOpen] = useState(false);
  const [personaCardSaving, setPersonaCardSaving] = useState(false);
  const [personaCardError, setPersonaCardError] = useState('');
  const [personaCardPromptDismissed, setPersonaCardPromptDismissed] = useState(false);
  const [connected, setConnected] = useState(false);
  const [debugEnabled, setDebugEnabled] = useState(false);
  const [debugInfo, setDebugInfo] = useState(null);
  const [regressionState, setRegressionState] = useState({
    running: false,
    error: '',
    result: null,
    recordingRunning: false,
    recordingError: '',
    recordingResult: null,
    recordingBaseline: null,
  });
  const [longitudinalState, setLongitudinalState] = useState({
    loading: false,
    error: '',
    report: null,
  });
  const [relationshipCue, setRelationshipCue] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [messages, setMessages] = useState([]);
  const [composerText, setComposerText] = useState('');
  const [isMaximized, setIsMaximized] = useState(false);
  const [audioState, setAudioState] = useState({
    enabled: true,
    supported: true,
    voiceMode: initialPrefs.voiceMode || 'single_turn',
    speechRate: clampSpeechRate(initialPrefs.speechRate || 0.72),
    voiceName: initialPrefs.voiceName || VOICE_PRESETS[0].value,
    preferredProvider: initialPrefs.preferredProvider || SPEECH_PROVIDER_OPTIONS[0].value,
    defaultProvider: 'browser_speech',
    activeProvider: 'browser_speech',
    providerStatus: {},
    providerStatusLoading: false,
    providerStatusError: '',
    speaking: false,
    voiceCount: 0,
    queueDepth: 0,
    activeChunkIndex: 0,
    totalChunks: 0,
    currentChunkText: '',
    playbackProgress: 0,
    audioEnergy: 0,
    audioElapsedMs: 0,
    audioDurationMs: 0,
    playbackSource: '',
    visemeId: null,
    visemeLabel: 'rest',
    visemeSymbol: '',
    visemeNextId: null,
    visemeNextSymbol: '',
    visemeTransition: 0,
    visemeOpenness: 0,
    visemeForm: 0,
    visemeBlink: null,
    visemeExpressionBias: null,
    visemeSmile: null,
    visemeFrown: null,
    visemeBrowUp: null,
    visemeBrowDown: null,
    visemeBrowExpression: null,
    alignmentMode: 'generated_timeline',
    lastError: '',
    lastIntentText: '',
    lastLatencyMs: 0,
    lastPreviewText: '',
  });
  const [transcriptionState, setTranscriptionState] = useState({
    enabled: true,
    supported: true,
    listening: false,
    interimText: '',
    finalText: '',
    lastError: '',
    lastStopReason: '',
    silenceMs: Math.max(700, Math.min(2600, Number(initialPrefs.silenceMs || 1400))),
    lang: 'zh-CN',
    inputLevel: 0,
    inputPeak: 0,
    speechDetected: false,
    deviceId: String(initialPrefs.transcriptionDeviceId || ''),
    devices: [],
    devicesLoading: false,
    sessionProvider: '',
    lastProvider: '',
    lastLatencyMs: 0,
    lastTraceId: '',
    lastUtteranceCount: 0,
    vadStartThreshold: clampVadThreshold(initialPrefs.vadStartThreshold || 0.015, 0.015),
    vadStopThreshold: clampVadThreshold(initialPrefs.vadStopThreshold || 0.008, 0.008),
    minSpeechMs: clampCaptureMs(initialPrefs.minSpeechMs || 280, 280, 80, 2000),
    maxCaptureMs: clampCaptureMs(initialPrefs.maxCaptureMs || 15000, 15000, 3000, 45000),
  });
  const [audioPlayground, setAudioPlayground] = useState({
    ttsText: '你好，我是小一。这是一段语音链路测试。',
    sttCapturedText: '',
    compareRows: [],
  });
  const [replayState, setReplayState] = useState({ running: false, label: '' });
  const [recordingState, setRecordingState] = useState({
    active: false,
    startedAt: 0,
    steps: [],
    label: 'recording',
    importedFrom: '',
  });
  const [modelCatalogState, setModelCatalogState] = useState({
    loading: true,
    error: '',
    items: [],
    summary: {
      bundledCount: 0,
      importedCount: 0,
      totalCount: 0,
      lastImportedAt: '',
    },
    busy: false,
  });
  const [stageState, setStageState] = useState({
    scaleMultiplier: clampStageScale(initialPrefs.stageScale),
    modelUrl: initialPrefs.stageModelUrl || DEFAULT_MODEL_URL,
    studioVisible: false,
  });
  const t = createTranslator(language);

  const replayTimersRef = useRef([]);
  const voiceResumeTimerRef = useRef(null);
  const speechRuntimeRef = useRef(null);
  const transcriptionRuntimeRef = useRef(null);
  const connectedRef = useRef(false);
  const isLoadingRef = useRef(false);
  const messagesRef = useRef([]);
  const audioStateRef = useRef(audioState);
  const transcriptionStateRef = useRef(transcriptionState);
  const handleSendMessageRef = useRef(() => {});
  const transcriptionSessionRef = useRef({
    finalText: '',
    autoSent: false,
    suppressAutoSend: false,
  });
  const voiceConversationArmedRef = useRef(false);
  const micHoldActiveRef = useRef(false);
  const micHoldPendingStopRef = useRef(false);
  const speechLatencyStartRef = useRef(0);
  const speechFirstPlaybackSeenRef = useRef(false);
  const transcriptionLatencyStartRef = useRef(0);

  connectedRef.current = connected;
  isLoadingRef.current = isLoading;
  messagesRef.current = messages;
  audioStateRef.current = audioState;
  transcriptionStateRef.current = transcriptionState;

  const refreshAudioInputDevices = async () => {
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.enumerateDevices) {
      return;
    }

    setTranscriptionState((prev) => ({ ...prev, devicesLoading: true }));
    try {
      const audioInputs = await enumerateAudioInputDevices();
      setTranscriptionState((prev) => {
        const nextDeviceId = audioInputs.some((device) => device.deviceId === prev.deviceId)
          ? prev.deviceId
          : (audioInputs[0]?.deviceId || '');
        return {
          ...prev,
          devices: audioInputs,
          deviceId: nextDeviceId,
          devicesLoading: false,
        };
      });
    } catch (error) {
      console.warn('failed to enumerate audio input devices', error);
      setTranscriptionState((prev) => ({ ...prev, devicesLoading: false }));
    }
  };

  const buildTranscriptionStartConfig = (overrides = {}) => ({
    lang: overrides.lang || transcriptionStateRef.current.lang,
    continuous: Boolean(overrides.continuous),
    silenceMs: overrides.silenceMs ?? transcriptionStateRef.current.silenceMs,
    deviceId: overrides.deviceId ?? transcriptionStateRef.current.deviceId,
    vadStartThreshold: overrides.vadStartThreshold ?? transcriptionStateRef.current.vadStartThreshold,
    vadStopThreshold: overrides.vadStopThreshold ?? transcriptionStateRef.current.vadStopThreshold,
    minSpeechMs: overrides.minSpeechMs ?? transcriptionStateRef.current.minSpeechMs,
    maxCaptureMs: overrides.maxCaptureMs ?? transcriptionStateRef.current.maxCaptureMs,
  });

  const appendAudioCompareRow = (entry) => {
    setAudioPlayground((prev) => ({
      ...prev,
      compareRows: [entry, ...prev.compareRows].slice(0, 12),
    }));
  };

  const patchAudioCompareRow = (id, updater) => {
    setAudioPlayground((prev) => ({
      ...prev,
      compareRows: prev.compareRows.map((row) => (
        row.id === id ? { ...row, ...updater(row) } : row
      )),
    }));
  };

  useEffect(() => {
    window.localStorage.setItem('persona_engine_language', language);
  }, [language]);

  useEffect(() => {
    let disposed = false;
    const handleDeviceChange = () => {
      if (!disposed) {
        void refreshAudioInputDevices();
      }
    };

    void refreshAudioInputDevices();
    navigator.mediaDevices?.addEventListener?.('devicechange', handleDeviceChange);

    return () => {
      disposed = true;
      navigator.mediaDevices?.removeEventListener?.('devicechange', handleDeviceChange);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;

    const loadCatalog = async () => {
      try {
        const { items, summary } = await fetchModelCatalogWithSummary();
        if (cancelled) {
          return;
        }
        setModelCatalogState({
          loading: false,
          error: '',
          items,
          summary: summary || {
            bundledCount: 0,
            importedCount: 0,
            totalCount: items.length,
            lastImportedAt: '',
          },
          busy: false,
        });
        setStageState((prev) => {
          const normalizedModelUrl = items.some((item) => item.url === prev.modelUrl)
            ? prev.modelUrl
            : (items[0]?.url || DEFAULT_MODEL_URL);
          if (normalizedModelUrl === prev.modelUrl) {
            return prev;
          }
          return {
            ...prev,
            modelUrl: normalizedModelUrl,
          };
        });
      } catch (error) {
        if (cancelled) {
          return;
        }
        console.error(error);
        setModelCatalogState({
          loading: false,
          error: 'model_catalog_unavailable',
          items: [{ url: DEFAULT_MODEL_URL, label: 'hiyori_free_zh', readme: '' }],
          summary: {
            bundledCount: 1,
            importedCount: 0,
            totalCount: 1,
            lastImportedAt: '',
          },
          busy: false,
        });
      }
    };

    loadCatalog();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    writeClientPreferences({
      voiceMode: audioState.voiceMode,
      speechRate: audioState.speechRate,
      voiceName: audioState.voiceName,
      preferredProvider: audioState.preferredProvider,
      silenceMs: transcriptionState.silenceMs,
      transcriptionDeviceId: transcriptionState.deviceId,
      vadStartThreshold: transcriptionState.vadStartThreshold,
      vadStopThreshold: transcriptionState.vadStopThreshold,
      minSpeechMs: transcriptionState.minSpeechMs,
      maxCaptureMs: transcriptionState.maxCaptureMs,
      stageScale: stageState.scaleMultiplier,
      stageModelUrl: stageState.modelUrl,
    });
  }, [
    audioState.preferredProvider,
    audioState.speechRate,
    audioState.voiceMode,
    audioState.voiceName,
    stageState.modelUrl,
    stageState.scaleMultiplier,
    transcriptionState.deviceId,
    transcriptionState.maxCaptureMs,
    transcriptionState.minSpeechMs,
    transcriptionState.silenceMs,
    transcriptionState.vadStartThreshold,
    transcriptionState.vadStopThreshold,
  ]);

  const clearReplayTimers = () => {
    replayTimersRef.current.forEach((timer) => clearTimeout(timer));
    replayTimersRef.current = [];
  };

  const clearVoiceResumeTimer = () => {
    if (voiceResumeTimerRef.current) {
      clearTimeout(voiceResumeTimerRef.current);
      voiceResumeTimerRef.current = null;
    }
  };

  const clearTranscriptionDraft = () => {
    transcriptionSessionRef.current = {
      finalText: '',
      autoSent: false,
      suppressAutoSend: false,
    };
    setTranscriptionState((prev) => ({
      ...prev,
      interimText: '',
      finalText: '',
      lastError: '',
    }));
  };

  const appendRecordedStep = (step) => {
    setRecordingState((prev) => {
      if (!prev.active) {
        return prev;
      }

      const atMs = Math.max(0, Math.round(performance.now() - prev.startedAt));
      return {
        ...prev,
        steps: [...prev.steps, { ...step, atMs }],
      };
    });
  };

  const resumeVoiceConversation = (delayMs = 420) => {
    clearVoiceResumeTimer();
    voiceResumeTimerRef.current = setTimeout(() => {
      voiceResumeTimerRef.current = null;
      if (!voiceConversationArmedRef.current) {
        return;
      }
      if (!connectedRef.current || isLoadingRef.current) {
        return;
      }
      if (audioStateRef.current.voiceMode !== 'continuous' || !transcriptionStateRef.current.enabled) {
        return;
      }
      if (audioStateRef.current.speaking || transcriptionStateRef.current.listening) {
        return;
      }

      setTranscriptionState((prev) => ({
        ...prev,
        interimText: '',
        finalText: '',
        lastError: '',
      }));
      transcriptionRuntimeRef.current?.start(buildTranscriptionStartConfig({ continuous: false }));
    }, delayMs);
  };

  useEffect(() => {
    const runtime = createSpeechRuntime({ apiBase: API_BASE });
    const transcription = createTranscriptionRuntime({
      apiBase: API_BASE,
      providerName: 'azure_transcription',
    });
    speechRuntimeRef.current = runtime;
    transcriptionRuntimeRef.current = transcription;

    setAudioState((prev) => ({
      ...prev,
      supported: runtime.isSupported(),
    }));
    setTranscriptionState((prev) => ({
      ...prev,
      supported: transcription.isSupported(),
    }));

    runtime.on('start', (intent) => {
      speechLatencyStartRef.current = performance.now();
      speechFirstPlaybackSeenRef.current = false;
      clearVoiceResumeTimer();
      if (transcriptionStateRef.current.listening) {
        transcriptionSessionRef.current.suppressAutoSend = true;
        transcription.stop('speech_output_start');
      }
      setAudioState((prev) => ({
        ...prev,
        speaking: true,
        activeProvider: intent.provider || prev.activeProvider,
        activeChunkIndex: 0,
        totalChunks: intent.totalChunks || 0,
        currentChunkText: '',
        playbackProgress: 0,
        audioEnergy: 0,
        audioElapsedMs: 0,
        audioDurationMs: 0,
        playbackSource: '',
        visemeId: null,
        visemeLabel: 'rest',
        visemeSymbol: '',
        visemeNextId: null,
        visemeNextSymbol: '',
        visemeTransition: 0,
        visemeOpenness: 0,
        visemeForm: 0,
        visemeBlink: null,
        visemeExpressionBias: null,
        visemeSmile: null,
        visemeFrown: null,
        visemeBrowUp: null,
        visemeBrowDown: null,
        visemeBrowExpression: null,
        alignmentMode: 'generated_timeline',
        lastError: '',
        lastIntentText: intent.text,
        lastPreviewText: intent.meta?.preview ? intent.text : prev.lastPreviewText,
      }));
      if (intent.meta?.preview) {
        appendAudioCompareRow({
          id: intent.id,
          text: intent.text,
          requestedProvider: intent.meta?.requested_provider || intent.provider || '',
          resolvedProvider: intent.provider || '',
          transport: '',
          status: 'starting',
          latencyMs: 0,
          startedAt: new Date().toISOString(),
        });
      }
    });
    runtime.on('chunkstart', (chunk) => {
      setAudioState((prev) => ({
        ...prev,
        speaking: true,
        activeChunkIndex: chunk.chunkIndex || 0,
        totalChunks: chunk.totalChunks || prev.totalChunks,
        currentChunkText: chunk.text || '',
      }));
    });
    runtime.on('chunkend', (chunk) => {
      setAudioState((prev) => ({
        ...prev,
        activeChunkIndex: chunk.chunkIndex || prev.activeChunkIndex,
        totalChunks: chunk.totalChunks || prev.totalChunks,
      }));
    });
    runtime.on('playbackupdate', (playback) => {
      const nextLatency = !speechFirstPlaybackSeenRef.current
        ? Math.max(0, Math.round(performance.now() - speechLatencyStartRef.current))
        : null;
      if (!speechFirstPlaybackSeenRef.current) {
        speechFirstPlaybackSeenRef.current = true;
      }
      setAudioState((prev) => ({
        ...prev,
        activeChunkIndex: playback.chunkIndex || prev.activeChunkIndex,
        totalChunks: playback.totalChunks || prev.totalChunks,
        playbackProgress: playback.progress || 0,
        audioEnergy: playback.energy || 0,
        audioElapsedMs: playback.elapsedMs || 0,
        audioDurationMs: playback.durationMs || 0,
        playbackSource: playback.source || prev.playbackSource,
        visemeId: playback.visemeId ?? null,
        visemeLabel: playback.visemeLabel || 'rest',
        visemeSymbol: playback.visemeSymbol || '',
        visemeNextId: playback.visemeNextId ?? null,
        visemeNextSymbol: playback.visemeNextSymbol || '',
        visemeTransition: playback.visemeTransition || 0,
        visemeOpenness: playback.visemeOpenness || 0,
        visemeForm: playback.visemeForm || 0,
        visemeBlink: playback.visemeBlink ?? null,
        visemeExpressionBias: playback.visemeExpressionBias ?? null,
        visemeSmile: playback.visemeSmile ?? null,
        visemeFrown: playback.visemeFrown ?? null,
        visemeBrowUp: playback.visemeBrowUp ?? null,
        visemeBrowDown: playback.visemeBrowDown ?? null,
        visemeBrowExpression: playback.visemeBrowExpression ?? null,
        alignmentMode: playback.alignmentMode || prev.alignmentMode,
        lastLatencyMs: nextLatency ?? prev.lastLatencyMs,
      }));
      if (playback.intentId) {
        patchAudioCompareRow(playback.intentId, (row) => ({
          latencyMs: nextLatency ?? row.latencyMs,
          resolvedProvider: playback.provider || row.resolvedProvider,
          transport: playback.source || row.transport,
          status: 'playing',
        }));
      }
    });
    runtime.on('queuechange', (queueState) => {
      setAudioState((prev) => ({
        ...prev,
        activeProvider: queueState.activeProvider || prev.activeProvider,
        queueDepth: queueState.queueDepth || 0,
      }));
    });
    runtime.on('end', (intent) => {
      setAudioState((prev) => ({
        ...prev,
        speaking: false,
        activeChunkIndex: 0,
        totalChunks: 0,
        currentChunkText: '',
        playbackProgress: 0,
        audioEnergy: 0,
        audioElapsedMs: 0,
        audioDurationMs: 0,
        visemeId: null,
        visemeLabel: 'rest',
        visemeSymbol: '',
        visemeNextId: null,
        visemeNextSymbol: '',
        visemeTransition: 0,
        visemeOpenness: 0,
        visemeForm: 0,
        visemeBlink: null,
        visemeExpressionBias: null,
        visemeSmile: null,
        visemeFrown: null,
        visemeBrowUp: null,
        visemeBrowDown: null,
        visemeBrowExpression: null,
        alignmentMode: 'generated_timeline',
      }));
      if (intent?.meta?.preview) {
        patchAudioCompareRow(intent.id, (row) => ({
          status: 'done',
          resolvedProvider: intent.provider || row.resolvedProvider,
          finishedAt: new Date().toISOString(),
        }));
      }
      resumeVoiceConversation();
    });
    runtime.on('interrupt', ({ intent }) => {
      setAudioState((prev) => ({
        ...prev,
        speaking: false,
        activeChunkIndex: 0,
        totalChunks: 0,
        currentChunkText: '',
        playbackProgress: 0,
        audioEnergy: 0,
        audioElapsedMs: 0,
        audioDurationMs: 0,
        visemeId: null,
        visemeLabel: 'rest',
        visemeSymbol: '',
        visemeNextId: null,
        visemeNextSymbol: '',
        visemeTransition: 0,
        visemeOpenness: 0,
        visemeForm: 0,
        visemeBlink: null,
        visemeExpressionBias: null,
        visemeSmile: null,
        visemeFrown: null,
        visemeBrowUp: null,
        visemeBrowDown: null,
        visemeBrowExpression: null,
        alignmentMode: 'generated_timeline',
      }));
      if (intent?.meta?.preview) {
        patchAudioCompareRow(intent.id, () => ({
          status: 'interrupted',
          finishedAt: new Date().toISOString(),
        }));
      }
    });
    runtime.on('error', (event) => {
      setAudioState((prev) => ({
        ...prev,
        speaking: false,
        activeChunkIndex: 0,
        totalChunks: 0,
        currentChunkText: '',
        playbackProgress: 0,
        audioEnergy: 0,
        audioElapsedMs: 0,
        audioDurationMs: 0,
        visemeId: null,
        visemeLabel: 'rest',
        visemeSymbol: '',
        visemeNextId: null,
        visemeNextSymbol: '',
        visemeTransition: 0,
        visemeOpenness: 0,
        visemeForm: 0,
        visemeBlink: null,
        visemeExpressionBias: null,
        visemeSmile: null,
        visemeFrown: null,
        visemeBrowUp: null,
        visemeBrowDown: null,
        visemeBrowExpression: null,
        alignmentMode: 'generated_timeline',
        lastError: event.reason || 'speech_error',
        lastLatencyMs: prev.lastLatencyMs || (speechLatencyStartRef.current ? Math.max(0, Math.round(performance.now() - speechLatencyStartRef.current)) : 0),
      }));
      if (event.intent?.meta?.preview) {
        patchAudioCompareRow(event.intent.id, (row) => ({
          status: 'error',
          latencyMs: row.latencyMs || Math.max(0, Math.round(performance.now() - speechLatencyStartRef.current)),
          error: event.reason || 'speech_error',
          finishedAt: new Date().toISOString(),
        }));
      }
    });
    runtime.on('voices', (voices) => {
      setAudioState((prev) => ({
        ...prev,
        voiceCount: voices.length,
      }));
    });
    runtime.primeVoices();

    transcription.on('start', ({ lang, provider, deviceId }) => {
      transcriptionLatencyStartRef.current = performance.now();
      clearVoiceResumeTimer();
      voiceConversationArmedRef.current = audioStateRef.current.voiceMode === 'continuous';
      transcriptionSessionRef.current = {
        finalText: '',
        autoSent: false,
        suppressAutoSend: false,
      };
      setTranscriptionState((prev) => ({
        ...prev,
        listening: true,
        interimText: '',
        finalText: '',
        lastError: '',
        lastStopReason: '',
        lang: lang || prev.lang,
        sessionProvider: provider || prev.sessionProvider,
        inputLevel: 0,
        inputPeak: 0,
        speechDetected: false,
        deviceId: deviceId || prev.deviceId,
      }));
      if (micHoldPendingStopRef.current) {
        micHoldPendingStopRef.current = false;
        transcriptionRuntimeRef.current?.stop('push_to_talk_end');
      }
    });
    transcription.on('interim', ({ text }) => {
      const value = text || '';
      if (audioStateRef.current.speaking) {
        speechRuntimeRef.current?.stopAll('barge_in');
      }
      setComposerText(value);
      setTranscriptionState((prev) => ({
        ...prev,
        interimText: value,
      }));
    });
    transcription.on('final', ({ text, provider, traceId, utterances, latencyMs }) => {
      const value = text || '';
      if (audioStateRef.current.speaking) {
        speechRuntimeRef.current?.stopAll('barge_in');
      }
      transcriptionSessionRef.current.finalText = value;
      setComposerText(value);
      setTranscriptionState((prev) => ({
        ...prev,
        finalText: value,
        interimText: value,
        lastProvider: provider || prev.lastProvider,
        lastLatencyMs: latencyMs || Math.max(0, Math.round(performance.now() - transcriptionLatencyStartRef.current)),
        lastTraceId: traceId || '',
        lastUtteranceCount: Array.isArray(utterances) ? utterances.length : 0,
      }));
      setAudioPlayground((prev) => ({
        ...prev,
        sttCapturedText: value || prev.sttCapturedText,
      }));
    });
    transcription.on('end', ({ text, reason, provider, durationMs }) => {
      micHoldActiveRef.current = false;
      micHoldPendingStopRef.current = false;
      const finalText = String(text || transcriptionSessionRef.current.finalText || '').trim();
      setTranscriptionState((prev) => ({
        ...prev,
        listening: false,
        finalText: finalText || prev.finalText,
        interimText: finalText || prev.finalText || '',
        lastStopReason: reason || '',
        lastProvider: provider || prev.lastProvider,
        lastLatencyMs: prev.lastLatencyMs || durationMs || 0,
        sessionProvider: '',
      }));
      if (
        finalText
        && !transcriptionSessionRef.current.autoSent
        && !transcriptionSessionRef.current.suppressAutoSend
        && audioStateRef.current.voiceMode !== 'manual'
        && connectedRef.current
        && !isLoadingRef.current
      ) {
        transcriptionSessionRef.current.autoSent = true;
        handleSendMessageRef.current(finalText, {
          clearComposer: true,
          clearTranscription: true,
          stopTranscription: false,
          source: 'voice',
        });
      }
    });
    transcription.on('silence', () => {
      setTranscriptionState((prev) => ({
        ...prev,
        lastStopReason: 'silence_commit',
      }));
    });
    transcription.on('level', ({ rms, peak, speaking }) => {
      setTranscriptionState((prev) => ({
        ...prev,
        inputLevel: rms || 0,
        inputPeak: peak || 0,
        speechDetected: Boolean(speaking),
      }));
    });
    transcription.on('error', ({ reason }) => {
      micHoldActiveRef.current = false;
      micHoldPendingStopRef.current = false;
      setTranscriptionState((prev) => ({
        ...prev,
        listening: false,
        lastError: reason || 'recognition_error',
        sessionProvider: '',
        inputLevel: 0,
        inputPeak: 0,
        speechDetected: false,
      }));
    });

    const checkConnection = async () => {
      try {
        const res = await fetch(`${API_BASE}/health`);
        setConnected(res.ok);
      } catch {
        setConnected(false);
      }
    };

    checkConnection();
    const interval = setInterval(checkConnection, 5000);
    return () => {
      clearInterval(interval);
      clearReplayTimers();
      clearVoiceResumeTimer();
      runtime.dispose();
      transcription.dispose();
    };
  }, []);

  const fetchProfile = async () => {
    if (!connectedRef.current) {
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/profile/${agentId}`);
      if (res.ok) {
        const data = await res.json();
        setProfile(data);
        setPersonaCardDraft(buildPersonaCardDraft(data));
        if (shouldOpenPersonaOnboarding(data) && !personaCardPromptDismissed) {
          setPersonaCardModalOpen(true);
        }
      } else if (res.status === 404) {
        setProfile(null);
        setPersonaCardDraft(buildPersonaCardDraft(null));
        if (!personaCardPromptDismissed) {
          setPersonaCardModalOpen(true);
        }
      }
    } catch (error) {
      console.error(error);
    }
  };

  const fetchAudioProviderStatus = async () => {
    if (!connectedRef.current) {
      return;
    }

    setAudioState((prev) => ({
      ...prev,
      providerStatusLoading: true,
      providerStatusError: '',
    }));

    try {
      const res = await fetch(`${API_BASE}/audio/providers/status`);
      if (!res.ok) {
        throw new Error(`audio_provider_status_${res.status}`);
      }

      const data = await res.json();
      setAudioState((prev) => ({
        ...prev,
        defaultProvider: data.default_provider || 'browser_speech',
        providerStatus: data.providers || {},
        providerStatusLoading: false,
        providerStatusError: '',
      }));
    } catch (error) {
      console.error(error);
      setAudioState((prev) => ({
        ...prev,
        defaultProvider: 'browser_speech',
        providerStatus: {
          browser_speech: {
            provider: 'browser_speech',
            configured: true,
            transport: 'frontend_native',
          },
        },
        providerStatusLoading: false,
        providerStatusError: 'provider_status_unavailable',
      }));
    }
  };

  const refreshLongitudinalReport = async () => {
    if (!connectedRef.current) {
      return;
    }

    setLongitudinalState((prev) => ({
      ...prev,
      loading: true,
      error: '',
    }));

    try {
      const res = await fetch(`${API_BASE}/evaluation/longitudinal/${agentId}?limit=120&target_window_days=7`);
      if (!res.ok) {
        throw new Error(`longitudinal_report_${res.status}`);
      }

      const data = await res.json();
      setLongitudinalState({
        loading: false,
        error: '',
        report: {
          ...data,
          fetchedAt: new Date().toISOString(),
        },
      });
    } catch (error) {
      console.error(error);
      setLongitudinalState((prev) => ({
        ...prev,
        loading: false,
        error: t('app.longitudinalUnavailable'),
      }));
    }
  };

  useEffect(() => {
    if (connected) {
      fetchProfile();
      fetchAudioProviderStatus();
      refreshLongitudinalReport();
    }
  }, [connected, agentId]);

  const handleEmbodiedInteraction = async (payload, options = {}) => {
    if (!connectedRef.current) {
      return;
    }

    if (options.record !== false) {
      appendRecordedStep({
        kind: 'interaction',
        payload,
      });
    }

    try {
      const res = await fetch(`${API_BASE}/interactions/embodied`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_id: agentId,
          user_id: userId,
          interaction_type: payload.interactionType,
          target: payload.target || '',
          intensity: payload.intensity ?? 0.5,
          duration_ms: payload.durationMs ?? 0,
          channel_id: 'desktop',
          client_id: 'electron',
          session_id: 'live2d-main',
          metadata: payload.metadata || {},
        }),
      });

      if (!res.ok) {
        return;
      }

      const data = await res.json();
      setProfile((prev) => (prev ? { ...prev, current_state: data.current_state } : prev));
      setDebugInfo((prev) => {
        const entry = {
          interactionType: payload.interactionType,
          target: payload.target || '',
          intensity: payload.intensity ?? 0.5,
          durationMs: payload.durationMs ?? 0,
          appliedEffects: data.applied_effects || {},
          ritualEvidence: data.ritual_evidence || {},
          timestamp: new Date().toISOString(),
        };

        return {
          ...(prev || {}),
          embodied_interaction: entry,
          ritual_evidence: data.ritual_evidence || {},
          embodied_interaction_history: [
            entry,
            ...((prev?.embodied_interaction_history || []).slice(0, 5)),
          ],
        };
      });
      void refreshLongitudinalReport();
    } catch (error) {
      console.error(error);
    }
  };

  const handleSendMessage = async (text, options = {}) => {
    const normalizedText = String(text || '').trim();
    if (!normalizedText || isLoadingRef.current) {
      return;
    }

    clearVoiceResumeTimer();
    voiceConversationArmedRef.current = options.source === 'voice' && audioStateRef.current.voiceMode === 'continuous';

    if (options.stopAudio !== false && audioStateRef.current.speaking) {
      speechRuntimeRef.current?.stopAll('user_message');
    }

    if (options.stopTranscription !== false && transcriptionStateRef.current.listening) {
      transcriptionRuntimeRef.current?.stop('message_submit');
    }

    if (options.clearTranscription !== false) {
      clearTranscriptionDraft();
    }

    if (options.clearComposer !== false) {
      setComposerText('');
    }

    if (options.record !== false) {
      appendRecordedStep({
        kind: 'message',
        text: normalizedText,
      });
    }

    const userMessage = {
      role: 'user',
      content: normalizedText,
      timestamp: new Date().toISOString(),
    };
    const nextMessages = [...messagesRef.current, userMessage];
    setMessages(nextMessages);
    setIsLoading(true);

    if (!connectedRef.current) {
      setDebugInfo(null);
      setTimeout(() => {
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: t('app.backendUnavailable'),
            timestamp: new Date().toISOString(),
          },
        ]);
        setIsLoading(false);
      }, 500);
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_id: agentId,
          user_id: userId,
          message: normalizedText,
          history: nextMessages.slice(-20).map(({ role, content }) => ({ role, content })),
          debug: debugEnabled,
        }),
      });

      if (!res.ok) {
        setDebugInfo(null);
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: t('app.requestFailed', { status: res.status }),
            timestamp: new Date().toISOString(),
          },
        ]);
        return;
      }

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.response_text,
          timestamp: new Date().toISOString(),
        },
      ]);

      setDebugInfo((prev) => {
        if (!data.debug) {
          return prev || null;
        }

        return {
          ...data.debug,
          embodied_interaction: prev?.embodied_interaction || null,
          embodied_interaction_history: prev?.embodied_interaction_history || [],
          ritual_evidence: data.debug?.request_metadata?.ritual_evidence || prev?.ritual_evidence || {},
        };
      });

      const cue = derivePresentationCue(data.debug);
      if (cue) {
        setRelationshipCue(cue);
      }

      const resolvedAudio = data.audio
        ? (() => {
          const resolution = resolveSpeechProvider(
            data.audio.provider,
            audioStateRef.current.preferredProvider,
            audioStateRef.current.defaultProvider,
            audioStateRef.current.providerStatus,
          );
          const requestedRate = Number(data.audio?.voice_hint?.rate || 1);
          const userRate = clampSpeechRate(audioStateRef.current.speechRate || 1);
          const effectiveRate = clampSpeechRate(requestedRate * userRate);
          return {
            ...data.audio,
            voice_hint: {
              ...(data.audio.voice_hint || {}),
              rate: effectiveRate,
              voice_name: audioStateRef.current.voiceName || data.audio?.voice_hint?.voice_name || '',
            },
            provider: resolution.provider,
            metadata: {
              ...(data.audio.metadata || {}),
              requested_provider: data.audio.provider || '',
              resolved_provider: resolution.provider,
              fallback_used: resolution.fallbackUsed,
              requested_rate: requestedRate,
              user_rate: userRate,
              effective_rate: effectiveRate,
            },
          };
        })()
        : null;

      const didSpeak = audioStateRef.current.enabled && resolvedAudio
        ? Boolean(speechRuntimeRef.current?.speak(resolvedAudio))
        : false;
      if (!didSpeak) {
        resumeVoiceConversation(280);
      }

      await fetchProfile();
      await refreshLongitudinalReport();
    } catch (error) {
      console.error(error);
      setDebugInfo(null);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: t('app.connectionFailed'),
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  handleSendMessageRef.current = handleSendMessage;

  const runReplaySteps = (steps, label) => {
    if (!steps.length || replayState.running) {
      return;
    }

    clearReplayTimers();
    setReplayState({ running: true, label });

    const orderedSteps = [...steps].sort((a, b) => a.atMs - b.atMs);
    orderedSteps.forEach((step, index) => {
      const timer = setTimeout(async () => {
        if (step.kind === 'interaction') {
          await handleEmbodiedInteraction(step.payload, { record: false });
        } else if (step.kind === 'message') {
          await handleSendMessage(step.text, { record: false });
        }

        if (index === orderedSteps.length - 1) {
          setReplayState({ running: false, label: '' });
        }
      }, step.atMs);
      replayTimersRef.current.push(timer);
    });
  };

  const runReplayScenario = (scenarioKey) => {
    const scenario = REPLAY_SCENARIOS[scenarioKey];
    if (!scenario || replayState.running || recordingState.active) {
      return;
    }
    runReplaySteps(scenario.steps, scenario.label);
  };

  const stopReplayScenario = () => {
    clearReplayTimers();
    setReplayState({ running: false, label: '' });
  };

  const startRecording = () => {
    if (replayState.running) {
      stopReplayScenario();
    }
    setRecordingState({
      active: true,
      startedAt: performance.now(),
      steps: [],
      label: 'recording',
      importedFrom: '',
    });
  };

  const stopRecording = () => {
    setRecordingState((prev) => ({
      ...prev,
      active: false,
    }));
  };

  const replayRecording = () => {
    if (recordingState.active || replayState.running || recordingState.steps.length === 0) {
      return;
    }
    runReplaySteps(recordingState.steps, 'Recording');
  };

  const exportRecording = () => {
    if (recordingState.steps.length === 0) {
      return;
    }

    const payload = {
      version: 1,
      exportedAt: new Date().toISOString(),
      agentId,
      userId,
      label: recordingState.label || 'recording',
      steps: recordingState.steps,
    };

    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    link.href = url;
    link.download = `${recordingState.label || 'recording'}-${timestamp}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const importRecording = async (file) => {
    if (!file) {
      return;
    }

    try {
      const raw = await file.text();
      const data = JSON.parse(raw);
      const steps = Array.isArray(data.steps) ? data.steps : [];
      if (!steps.length) {
        return;
      }

      setRecordingState({
        active: false,
        startedAt: 0,
        steps,
        label: data.label || file.name.replace(/\.json$/i, '') || 'imported-recording',
        importedFrom: file.name,
      });
      setRegressionState((prev) => ({
        ...prev,
        recordingError: '',
        recordingResult: null,
      }));
    } catch (error) {
      console.error(error);
      setRegressionState((prev) => ({
        ...prev,
        recordingError: t('app.recordingImportFailed'),
      }));
    }
  };

  const runRegressionSuite = async () => {
    if (!connected || regressionState.running) {
      return;
    }

    setRegressionState((prev) => ({
      ...prev,
      running: true,
      error: '',
    }));

    try {
      const res = await fetch(`${API_BASE}/regression`);
      if (!res.ok) {
        setRegressionState((prev) => ({
          ...prev,
          running: false,
          error: t('app.regressionFailed', { status: res.status }),
        }));
        return;
      }

      const data = await res.json();
      setRegressionState((prev) => ({
        ...prev,
        running: false,
        error: '',
        result: {
          ...data,
          fetchedAt: new Date().toISOString(),
        },
      }));
    } catch (error) {
      console.error(error);
      setRegressionState((prev) => ({
        ...prev,
        running: false,
        error: t('app.regressionRequestFailed'),
      }));
    }
  };

  const runRecordedRegression = async () => {
    if (!connected || regressionState.recordingRunning || recordingState.steps.length === 0) {
      return;
    }

    setRegressionState((prev) => ({
      ...prev,
      recordingRunning: true,
      recordingError: '',
    }));

    try {
      const res = await fetch(`${API_BASE}/regression/replay`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scenario_id: 'desktop_recording',
          title: 'Desktop Recording Evaluation',
          steps: recordingState.steps,
        }),
      });

      if (!res.ok) {
        setRegressionState((prev) => ({
          ...prev,
          recordingRunning: false,
          recordingError: t('app.recordingEvalFailed', { status: res.status }),
        }));
        return;
      }

      const data = await res.json();
      setRegressionState((prev) => ({
        ...prev,
        recordingRunning: false,
        recordingError: '',
        recordingResult: {
          ...data.result,
          passed: data.passed,
          fetchedAt: new Date().toISOString(),
        },
      }));
    } catch (error) {
      console.error(error);
      setRegressionState((prev) => ({
        ...prev,
        recordingRunning: false,
        recordingError: t('app.recordingEvalRequestFailed'),
      }));
    }
  };

  const saveRecordingBaseline = () => {
    setRegressionState((prev) => {
      if (!prev.recordingResult) {
        return prev;
      }
      return {
        ...prev,
        recordingBaseline: {
          ...prev.recordingResult,
          savedAt: new Date().toISOString(),
        },
      };
    });
  };

  const currentMood = profile?.current_state?.mood || 'neutral';
  const relationshipStage = profile?.relationship?.stage || 'init';
  const isSpeaking = audioState.speaking;
  const isThinking = isLoading && !audioState.speaking;
  const isListening = transcriptionState.enabled && transcriptionState.listening;

  const toggleAudioEnabled = () => {
    setAudioState((prev) => {
      const nextEnabled = !prev.enabled;
      if (!nextEnabled) {
        clearVoiceResumeTimer();
        speechRuntimeRef.current?.stopAll('audio_disabled');
      }
      return {
        ...prev,
        enabled: nextEnabled,
      };
    });
  };

  const stopAudioPlayback = () => {
    clearVoiceResumeTimer();
    speechRuntimeRef.current?.stopAll('manual_stop');
    setAudioState((prev) => ({
      ...prev,
      speaking: false,
      activeChunkIndex: 0,
      totalChunks: 0,
      currentChunkText: '',
      playbackProgress: 0,
      audioEnergy: 0,
      audioElapsedMs: 0,
      audioDurationMs: 0,
      visemeId: null,
      visemeLabel: 'rest',
      visemeSymbol: '',
      visemeNextId: null,
      visemeNextSymbol: '',
      visemeTransition: 0,
      visemeOpenness: 0,
      visemeForm: 0,
      visemeBlink: null,
      visemeExpressionBias: null,
      visemeSmile: null,
      visemeFrown: null,
      visemeBrowUp: null,
      visemeBrowDown: null,
      visemeBrowExpression: null,
      alignmentMode: 'generated_timeline',
    }));
    resumeVoiceConversation(160);
  };

  const toggleTranscription = () => {
    if (!transcriptionState.enabled) {
      setTranscriptionState((prev) => ({
        ...prev,
        enabled: true,
      }));
      return;
    }

    if (transcriptionState.listening) {
      clearVoiceResumeTimer();
      voiceConversationArmedRef.current = false;
      transcriptionSessionRef.current.suppressAutoSend = true;
      transcriptionRuntimeRef.current?.stop('manual_cancel');
      return;
    }

    if (audioState.speaking) {
      speechRuntimeRef.current?.stopAll('voice_input_start');
    }

    setTranscriptionState((prev) => ({
      ...prev,
      interimText: '',
      finalText: '',
      lastError: '',
      lastStopReason: '',
    }));
    transcriptionRuntimeRef.current?.start(buildTranscriptionStartConfig({ continuous: false }));
  };

  const startHoldToTalk = () => {
    if (!transcriptionStateRef.current.enabled || !transcriptionStateRef.current.supported) {
      return;
    }

    micHoldActiveRef.current = true;
    micHoldPendingStopRef.current = false;

    if (transcriptionStateRef.current.listening) {
      return;
    }

    clearVoiceResumeTimer();
    voiceConversationArmedRef.current = false;

    if (audioStateRef.current.speaking) {
      speechRuntimeRef.current?.stopAll('voice_input_start');
    }

    setTranscriptionState((prev) => ({
      ...prev,
      interimText: '',
      finalText: '',
      lastError: '',
      lastStopReason: '',
    }));
    transcriptionRuntimeRef.current?.start(buildTranscriptionStartConfig({ continuous: false }));
  };

  const stopHoldToTalk = () => {
    if (!micHoldActiveRef.current) {
      return;
    }

    micHoldActiveRef.current = false;
    transcriptionSessionRef.current.suppressAutoSend = false;
    if (transcriptionStateRef.current.listening) {
      transcriptionRuntimeRef.current?.stop('push_to_talk_end');
    } else {
      micHoldPendingStopRef.current = true;
    }
  };

  const setTranscriptionEnabled = () => {
    setTranscriptionState((prev) => {
      const nextEnabled = !prev.enabled;
      if (!nextEnabled) {
        clearVoiceResumeTimer();
        voiceConversationArmedRef.current = false;
        transcriptionSessionRef.current.suppressAutoSend = true;
        transcriptionRuntimeRef.current?.stop('mic_disabled');
        setComposerText((current) => (
          current === prev.interimText || current === prev.finalText ? '' : current
        ));
      }
      return {
        ...prev,
        enabled: nextEnabled,
        listening: nextEnabled ? prev.listening : false,
      };
    });
  };

  const setVoiceMode = (nextMode) => {
    clearVoiceResumeTimer();
    if (nextMode !== 'continuous') {
      voiceConversationArmedRef.current = false;
    }
    setAudioState((prev) => ({
      ...prev,
      voiceMode: nextMode,
    }));
  };

  const setSilenceMs = (nextSilenceMs) => {
    setTranscriptionState((prev) => ({
      ...prev,
      silenceMs: clampCaptureMs(nextSilenceMs, prev.silenceMs, 400, 3200),
    }));
  };

  const setTranscriptionDeviceId = (nextDeviceId) => {
    setTranscriptionState((prev) => ({
      ...prev,
      deviceId: String(nextDeviceId || ''),
    }));
  };

  const setVadStartThreshold = (nextValue) => {
    setTranscriptionState((prev) => ({
      ...prev,
      vadStartThreshold: clampVadThreshold(nextValue, prev.vadStartThreshold),
    }));
  };

  const setVadStopThreshold = (nextValue) => {
    setTranscriptionState((prev) => ({
      ...prev,
      vadStopThreshold: clampVadThreshold(nextValue, prev.vadStopThreshold),
    }));
  };

  const setMinSpeechMs = (nextValue) => {
    setTranscriptionState((prev) => ({
      ...prev,
      minSpeechMs: clampCaptureMs(nextValue, prev.minSpeechMs, 80, 2000),
    }));
  };

  const setMaxCaptureMs = (nextValue) => {
    setTranscriptionState((prev) => ({
      ...prev,
      maxCaptureMs: clampCaptureMs(nextValue, prev.maxCaptureMs, 3000, 45000),
    }));
  };

  const setSpeechProviderPreference = (nextProvider) => {
    setAudioState((prev) => ({
      ...prev,
      preferredProvider: nextProvider,
    }));
  };

  const savePersonaCard = async () => {
    if (!connectedRef.current || personaCardSaving) {
      return;
    }

    const normalizedName = String(personaCardDraft.displayName || '').trim() || '小一';
    const normalizedOccupation = String(personaCardDraft.occupation || '').trim();
    const ageValue = String(personaCardDraft.age ?? '').trim();
    const normalizedAge = ageValue === '' ? null : Number(ageValue);

    if (normalizedAge != null && (!Number.isFinite(normalizedAge) || normalizedAge < 0)) {
      setPersonaCardError(t('app.ageInvalid'));
      return;
    }

    setPersonaCardSaving(true);
    setPersonaCardError('');

    try {
      const res = await fetch(`${API_BASE}/profile/${agentId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          display_name: normalizedName,
          persona_card: {
            age: normalizedAge == null ? null : Math.round(normalizedAge),
            occupation: normalizedOccupation,
          },
        }),
      });

      if (!res.ok) {
        const payload = await res.json().catch(() => ({}));
        throw new Error(payload?.detail || `profile_update_${res.status}`);
      }

      const updatedProfile = await res.json();
      setProfile(updatedProfile);
      setPersonaCardDraft(buildPersonaCardDraft(updatedProfile));
      setPersonaCardModalOpen(false);
      setPersonaCardPromptDismissed(false);
      void refreshLongitudinalReport();
    } catch (error) {
      console.error(error);
      setPersonaCardError(String(error?.message || t('app.profileSaveFailed')));
    } finally {
      setPersonaCardSaving(false);
    }
  };

  const setSpeechRate = (nextRate) => {
    setAudioState((prev) => ({
      ...prev,
      speechRate: clampSpeechRate(nextRate),
    }));
  };

  const setVoiceName = (nextVoiceName) => {
    setAudioState((prev) => ({
      ...prev,
      voiceName: String(nextVoiceName || '').trim(),
    }));
  };

  const setStageModel = (nextModelUrl) => {
    setStageState((prev) => ({
      ...prev,
      modelUrl: String(nextModelUrl || '').trim() || DEFAULT_MODEL_URL,
    }));
  };

  const refreshStageCatalog = async (options = {}) => {
    const { preserveBusy = false } = options;
    setModelCatalogState((prev) => ({
      ...prev,
      loading: !preserveBusy,
      error: '',
      busy: preserveBusy ? prev.busy : false,
    }));

    try {
      const { items, summary } = await fetchModelCatalogWithSummary();
      setModelCatalogState((prev) => ({
        ...prev,
        loading: false,
        error: '',
        items,
        summary: summary || prev.summary,
        busy: false,
      }));
      setStageState((prev) => {
        const normalizedModelUrl = items.some((item) => item.url === prev.modelUrl)
          ? prev.modelUrl
          : (items[0]?.url || DEFAULT_MODEL_URL);
        return normalizedModelUrl === prev.modelUrl
          ? prev
          : { ...prev, modelUrl: normalizedModelUrl };
      });
    } catch (error) {
      console.error(error);
      setModelCatalogState((prev) => ({
        ...prev,
        loading: false,
        error: 'model_catalog_unavailable',
        busy: false,
      }));
    }
  };

  const importStageModel = async (file) => {
    if (!file) {
      return;
    }

    setModelCatalogState((prev) => ({
      ...prev,
      busy: true,
      error: '',
    }));

    try {
      const entry = await importLive2DModelZip(file);
      await refreshStageCatalog({ preserveBusy: true });
      if (entry?.id) {
        const nextCatalog = await fetchModelCatalogWithSummary();
        const importedMatch = nextCatalog.items.find((item) => item.id === entry.id);
        if (importedMatch?.url) {
          setStageModel(importedMatch.url);
        }
      }
    } catch (error) {
      console.error(error);
      setModelCatalogState((prev) => ({
        ...prev,
        busy: false,
        error: 'model_import_failed',
      }));
    }
  };

  const clearImportedStageModels = async () => {
    setModelCatalogState((prev) => ({ ...prev, busy: true, error: '' }));
    try {
      await clearImportedLive2DModels();
      await refreshStageCatalog({ preserveBusy: true });
      setStageModel(DEFAULT_MODEL_URL);
    } catch (error) {
      console.error(error);
      setModelCatalogState((prev) => ({
        ...prev,
        busy: false,
        error: 'model_registry_clear_failed',
      }));
    }
  };

  const resetStageAssetRegistry = async () => {
    setModelCatalogState((prev) => ({ ...prev, busy: true, error: '' }));
    try {
      await resetLive2DAssetRegistry();
      await refreshStageCatalog({ preserveBusy: true });
      setStageState((prev) => ({
        ...prev,
        modelUrl: DEFAULT_MODEL_URL,
        scaleMultiplier: DEFAULT_STAGE_SCALE,
      }));
    } catch (error) {
      console.error(error);
      setModelCatalogState((prev) => ({
        ...prev,
        busy: false,
        error: 'model_registry_reset_failed',
      }));
    }
  };

  const previewVoiceSample = (options = {}) => {
    if (!audioStateRef.current.enabled) {
      setAudioState((prev) => ({
        ...prev,
        lastError: 'voice_disabled',
      }));
      return;
    }

    clearVoiceResumeTimer();
    voiceConversationArmedRef.current = false;
    speechRuntimeRef.current?.stopAll('voice_preview');
    const previewText = String(options.text || t('app.voicePreviewText')).trim();
    const baseIntent = buildVoicePreviewIntent(audioStateRef.current, previewText);
    const previewIntent = {
      ...baseIntent,
      provider: options.provider || baseIntent.provider,
      metadata: {
        ...(baseIntent.metadata || {}),
        preview: true,
        requested_provider: options.provider || baseIntent.metadata?.requested_provider || '',
      },
    };
    const started = speechRuntimeRef.current?.speak(previewIntent);
    if (!started) {
      setAudioState((prev) => ({
        ...prev,
        lastError: 'voice_preview_failed',
      }));
    }
  };

  const setAudioPlaygroundText = (nextText) => {
    setAudioPlayground((prev) => ({
      ...prev,
      ttsText: String(nextText || ''),
    }));
  };

  const runAudioPlaygroundPreview = (providerKey = '') => {
    previewVoiceSample({
      text: audioPlayground.ttsText || t('app.voicePreviewText'),
      provider: providerKey || undefined,
    });
  };

  const clearAudioCompareRows = () => {
    setAudioPlayground((prev) => ({
      ...prev,
      compareRows: [],
    }));
  };

  const handleMinimize = () => window.electron?.minimize();
  const handleMaximize = async () => {
    window.electron?.maximize();
    setIsMaximized(await window.electron?.isMaximized());
  };
  const handleClose = () => window.electron?.close();

  return (
    <div className="app-shell">
      <div className="title-bar">
        <h1>{t('app.title')}</h1>
        <div className="title-bar-buttons">
          <button onClick={handleMinimize}>_</button>
          <button onClick={handleMaximize}>{isMaximized ? '[]' : '[ ]'}</button>
          <button onClick={handleClose}>X</button>
        </div>
      </div>

      <div className="app-container">
        <div className="live2d-panel">
          <Suspense fallback={<div className="live2d-loading">{t('app.live2dLoading')}</div>}>
            <Live2DViewer
              mood={currentMood}
              relationshipStage={relationshipStage}
              isSpeaking={isSpeaking}
              isThinking={isThinking}
              isListening={isListening}
              stageScale={stageState.scaleMultiplier}
              stageModelUrl={stageState.modelUrl}
              studioVisible={stageState.studioVisible}
              modelCatalogState={modelCatalogState}
              onStageScaleChange={(nextScale) => {
                setStageState((prev) => (
                  Math.abs((prev.scaleMultiplier || 1) - nextScale) < 0.0001
                    ? prev
                    : { ...prev, scaleMultiplier: nextScale }
                ));
              }}
              onStageModelChange={setStageModel}
              onImportStageModel={importStageModel}
              onReloadModelCatalog={() => refreshStageCatalog()}
              onClearImportedModels={clearImportedStageModels}
              onResetStageDefaults={resetStageAssetRegistry}
              speechActivity={{
                chunkIndex: audioState.activeChunkIndex,
                totalChunks: audioState.totalChunks,
                text: audioState.currentChunkText,
                progress: audioState.playbackProgress,
                energy: audioState.audioEnergy,
                elapsedMs: audioState.audioElapsedMs,
                durationMs: audioState.audioDurationMs,
                source: audioState.playbackSource,
                visemeId: audioState.visemeId,
                visemeLabel: audioState.visemeLabel,
                visemeSymbol: audioState.visemeSymbol,
                visemeNextId: audioState.visemeNextId,
                visemeNextSymbol: audioState.visemeNextSymbol,
                visemeTransition: audioState.visemeTransition,
                visemeOpenness: audioState.visemeOpenness,
                visemeForm: audioState.visemeForm,
                visemeBlink: audioState.visemeBlink,
                visemeExpressionBias: audioState.visemeExpressionBias,
                visemeSmile: audioState.visemeSmile,
                visemeFrown: audioState.visemeFrown,
                visemeBrowUp: audioState.visemeBrowUp,
                visemeBrowDown: audioState.visemeBrowDown,
                visemeBrowExpression: audioState.visemeBrowExpression,
                alignmentMode: audioState.alignmentMode,
              }}
              relationshipCue={relationshipCue}
              replayState={replayState}
              recordingState={{
                active: recordingState.active,
                stepCount: recordingState.steps.length,
                hasRecording: recordingState.steps.length > 0,
              }}
              onEmbodiedInteraction={handleEmbodiedInteraction}
              onRunReplay={runReplayScenario}
              onStopReplay={stopReplayScenario}
              onStartRecording={startRecording}
              onStopRecording={stopRecording}
              onReplayRecording={replayRecording}
              t={t}
            />
          </Suspense>
        </div>

        <ChatPanel
          profile={profile}
          personaCardDraft={personaCardDraft}
          personaCardSaving={personaCardSaving}
          personaCardError={personaCardError}
          stageState={stageState}
          modelCatalogState={modelCatalogState}
          messages={messages}
          inputText={composerText}
          onInputChange={setComposerText}
          onSendMessage={handleSendMessage}
          language={language}
          onChangeLanguage={setLanguage}
          t={t}
          isLoading={isLoading}
          connected={connected}
          debugEnabled={debugEnabled}
          debugInfo={debugInfo}
          regressionState={regressionState}
          longitudinalState={longitudinalState}
          recordingState={{
            active: recordingState.active,
            stepCount: recordingState.steps.length,
            hasRecording: recordingState.steps.length > 0,
            label: recordingState.label,
            importedFrom: recordingState.importedFrom,
          }}
          audioState={audioState}
          audioPlayground={audioPlayground}
          transcriptionState={transcriptionState}
          onToggleDebug={() => setDebugEnabled((prev) => !prev)}
          onRunRegression={runRegressionSuite}
          onRunRecordedRegression={runRecordedRegression}
          onRefreshLongitudinal={refreshLongitudinalReport}
          onExportRecording={exportRecording}
          onImportRecording={importRecording}
          onSaveRecordingBaseline={saveRecordingBaseline}
          onToggleAudio={toggleAudioEnabled}
          onChangePersonaCard={(nextDraft) => {
            setPersonaCardError('');
            setPersonaCardDraft(nextDraft);
          }}
          onSavePersonaCard={savePersonaCard}
          onChangeStageScale={(nextScale) => {
            setStageState((prev) => ({ ...prev, scaleMultiplier: clampStageScale(nextScale) }));
          }}
          onResetStageScale={() => {
            setStageState((prev) => ({ ...prev, scaleMultiplier: DEFAULT_STAGE_SCALE }));
          }}
          onChangeStageModel={setStageModel}
          onImportStageModel={importStageModel}
          onReloadModelCatalog={() => refreshStageCatalog()}
          onClearImportedModels={clearImportedStageModels}
          onResetStageDefaults={resetStageAssetRegistry}
          onToggleStudio={() => {
            setStageState((prev) => ({ ...prev, studioVisible: !prev.studioVisible }));
          }}
          onChangeVoiceMode={setVoiceMode}
          onChangeSpeechRate={setSpeechRate}
          onChangeVoiceName={setVoiceName}
          onPreviewVoice={previewVoiceSample}
          onChangeSpeechProvider={setSpeechProviderPreference}
          onChangeSilenceMs={setSilenceMs}
          onChangeTranscriptionDevice={setTranscriptionDeviceId}
          onRefreshAudioDevices={refreshAudioInputDevices}
          onChangeVadStartThreshold={setVadStartThreshold}
          onChangeVadStopThreshold={setVadStopThreshold}
          onChangeMinSpeechMs={setMinSpeechMs}
          onChangeMaxCaptureMs={setMaxCaptureMs}
          onChangeAudioPlaygroundText={setAudioPlaygroundText}
          onRunAudioPlaygroundPreview={runAudioPlaygroundPreview}
          onClearAudioCompareRows={clearAudioCompareRows}
          onStopAudio={stopAudioPlayback}
          onToggleTranscription={toggleTranscription}
          onToggleTranscriptionEnabled={setTranscriptionEnabled}
          onMicPressStart={startHoldToTalk}
          onMicPressEnd={stopHoldToTalk}
        />
      </div>

      <PersonaCardModal
        open={personaCardModalOpen}
        value={personaCardDraft}
        audioState={audioState}
        stageState={stageState}
        modelCatalogState={modelCatalogState}
        onChange={(nextDraft) => {
          setPersonaCardError('');
          setPersonaCardDraft(nextDraft);
        }}
        onChangeSpeechProvider={setSpeechProviderPreference}
        onChangeSpeechRate={setSpeechRate}
        onChangeVoiceName={setVoiceName}
        onPreviewVoice={previewVoiceSample}
        onChangeStageModel={setStageModel}
        onSave={savePersonaCard}
        onClose={() => {
          setPersonaCardError('');
          setPersonaCardPromptDismissed(true);
          setPersonaCardModalOpen(false);
        }}
        saving={personaCardSaving}
        error={personaCardError}
        t={t}
      />
    </div>
  );
}

export default App;
