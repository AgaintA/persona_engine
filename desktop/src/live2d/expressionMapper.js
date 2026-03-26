import { estimateSpeechViseme } from '../audio/visemeEstimator';

const MOOD_GROUP_PREFERENCES = {
  calm: ['Idle', ''],
  engaged: ['Idle', 'Tap', 'Flick'],
  softened: ['Idle', 'Tap'],
  guarded: ['FlickDown', 'Idle'],
  playful: ['Tap', 'Tap@Body', 'Flick', 'Idle'],
  reflective: ['Idle', 'Flick'],
  heavy: ['FlickDown', 'Idle'],
  neutral: ['Idle', ''],
};

const MOOD_INDEX_HINTS = {
  calm: 0,
  engaged: 1,
  softened: 0,
  guarded: 0,
  playful: 0,
  reflective: 2,
  heavy: 0,
  neutral: 0,
};

const STAGE_SCENE_PRESETS = {
  init: { scaleBias: 0.96, xRatio: 0.6, anchorYRatio: 0.24 },
  familiar: { scaleBias: 1.0, xRatio: 0.61, anchorYRatio: 0.24 },
  bonding: { scaleBias: 1.04, xRatio: 0.62, anchorYRatio: 0.25 },
  stable_bonding: { scaleBias: 1.08, xRatio: 0.63, anchorYRatio: 0.25 },
  differentiated_companion: { scaleBias: 1.1, xRatio: 0.64, anchorYRatio: 0.25 },
};

const SPEAKING_GROUPS = ['Tap', 'Tap@Body', 'Flick', 'Idle', ''];

const FEEDBACK_GROUP_PREFERENCES = {
  ack: {
    low: ['Idle', ''],
    medium: ['Idle', 'Tap', ''],
    high: ['Tap', 'Idle', 'Flick', ''],
  },
  warmth: {
    low: ['Idle', ''],
    medium: ['Tap', 'Idle', ''],
    high: ['Tap@Body', 'Tap', 'Idle', ''],
  },
  playful: {
    low: ['Tap', 'Idle', ''],
    medium: ['Tap', 'Tap@Body', 'Idle', ''],
    high: ['Tap@Body', 'Tap', 'Flick', 'Idle', ''],
  },
  guard: {
    low: ['FlickDown', 'Idle', ''],
    medium: ['FlickDown', 'Flick', 'Idle', ''],
    high: ['FlickDown', 'Flick', 'Idle', ''],
  },
  repair: {
    low: ['Idle', ''],
    medium: ['Idle', 'Flick', 'Tap', ''],
    high: ['Flick', 'Idle', 'Tap', ''],
  },
  memory: {
    low: ['Idle', ''],
    medium: ['Idle', 'Tap', 'Flick', ''],
    high: ['Tap', 'Idle', 'Flick', ''],
  },
  ritual: {
    low: ['Idle', 'Tap', ''],
    medium: ['Tap', 'Tap@Body', 'Idle', ''],
    high: ['Tap@Body', 'Tap', 'Flick', 'Idle', ''],
  },
  invite: {
    low: ['Idle', ''],
    medium: ['Tap', 'Idle', 'Flick', ''],
    high: ['Tap', 'Tap@Body', 'Idle', ''],
  },
};

const FEEDBACK_EXPRESSION_TERMS = {
  ack: ['focus', 'soft', 'smile'],
  warmth: ['soft', 'smile', 'happy'],
  playful: ['smile', 'happy'],
  guard: ['serious', 'angry'],
  repair: ['soft', 'focus', 'smile'],
  memory: ['soft', 'smile', 'focus'],
  ritual: ['smile', 'happy', 'soft'],
  invite: ['focus', 'soft', 'smile'],
};

const STAGE_MODE_GROUP_PREFERENCES = {
  idle: ['Idle', ''],
  attentive: ['Idle', 'Tap', 'Flick', ''],
  listening: ['Idle', 'Flick', 'Tap', ''],
  thinking: ['Idle', 'Flick', ''],
  playful: ['Tap', 'Tap@Body', 'Idle', 'Flick', ''],
  guarded: ['FlickDown', 'Idle', ''],
  reflective: ['Idle', 'Flick', ''],
  speaking: ['Tap', 'Tap@Body', 'Flick', 'Idle', ''],
  ack: ['Idle', 'Tap', ''],
  warmth_ack: ['Tap', 'Idle', 'Tap@Body', ''],
  playful_ack: ['Tap', 'Tap@Body', 'Idle', 'Flick', ''],
  guard_ack: ['FlickDown', 'Flick', 'Idle', ''],
  repair_ack: ['Idle', 'Flick', 'Tap', ''],
  invite_ack: ['Tap', 'Idle', 'Flick', ''],
  ritual_ack: ['Tap@Body', 'Tap', 'Idle', 'Flick', ''],
  memory_ack: ['Idle', 'Tap', 'Flick', ''],
};

const STAGE_MODE_EXPRESSION_TERMS = {
  idle: ['soft', 'smile'],
  attentive: ['focus', 'smile', 'soft'],
  listening: ['focus', 'soft', 'smile'],
  thinking: ['focus', 'serious', 'soft'],
  playful: ['smile', 'happy'],
  guarded: ['serious', 'angry'],
  reflective: ['focus', 'serious'],
  speaking: ['smile', 'focus', 'soft'],
  ack: ['focus', 'soft', 'smile'],
  warmth_ack: ['soft', 'smile', 'happy'],
  playful_ack: ['happy', 'smile'],
  guard_ack: ['serious', 'angry'],
  repair_ack: ['soft', 'focus', 'smile'],
  invite_ack: ['focus', 'soft', 'smile'],
  ritual_ack: ['smile', 'happy', 'soft'],
  memory_ack: ['soft', 'smile', 'focus'],
};

const STAGE_PARAMETER_PROFILES = {
  idle: {
    mouthBase: 0.02,
    mouthPeak: 0.08,
    mouthForm: 0.08,
    breathBase: 0.34,
    breathAmplitude: 0.12,
    cadenceHz: 0.7,
    blinkSuppression: 0,
    idleSuppression: 0,
  },
  attentive: {
    mouthBase: 0.03,
    mouthPeak: 0.12,
    mouthForm: 0.12,
    breathBase: 0.38,
    breathAmplitude: 0.16,
    cadenceHz: 0.9,
    blinkSuppression: 0.08,
    idleSuppression: 0.08,
  },
  listening: {
    mouthBase: 0.01,
    mouthPeak: 0.04,
    mouthForm: 0.02,
    breathBase: 0.3,
    breathAmplitude: 0.1,
    cadenceHz: 0.55,
    blinkSuppression: 0,
    idleSuppression: 0.04,
  },
  thinking: {
    mouthBase: 0.01,
    mouthPeak: 0.03,
    mouthForm: -0.04,
    breathBase: 0.28,
    breathAmplitude: 0.08,
    cadenceHz: 0.48,
    blinkSuppression: 0,
    idleSuppression: 0.1,
  },
  playful: {
    mouthBase: 0.04,
    mouthPeak: 0.18,
    mouthForm: 0.22,
    breathBase: 0.42,
    breathAmplitude: 0.2,
    cadenceHz: 1.2,
    blinkSuppression: 0.1,
    idleSuppression: 0.06,
  },
  guarded: {
    mouthBase: 0.01,
    mouthPeak: 0.06,
    mouthForm: -0.12,
    breathBase: 0.24,
    breathAmplitude: 0.08,
    cadenceHz: 0.6,
    blinkSuppression: 0.14,
    idleSuppression: 0.16,
  },
  reflective: {
    mouthBase: 0.02,
    mouthPeak: 0.08,
    mouthForm: -0.02,
    breathBase: 0.29,
    breathAmplitude: 0.09,
    cadenceHz: 0.56,
    blinkSuppression: 0.06,
    idleSuppression: 0.12,
  },
  speaking: {
    mouthBase: 0.08,
    mouthPeak: 0.72,
    mouthForm: 0.1,
    breathBase: 0.45,
    breathAmplitude: 0.26,
    cadenceHz: 2.3,
    blinkSuppression: 0.55,
    idleSuppression: 0.36,
  },
  ack: {
    mouthBase: 0.03,
    mouthPeak: 0.16,
    mouthForm: 0.08,
    breathBase: 0.38,
    breathAmplitude: 0.14,
    cadenceHz: 0.96,
    blinkSuppression: 0.12,
    idleSuppression: 0.1,
  },
  warmth_ack: {
    mouthBase: 0.05,
    mouthPeak: 0.22,
    mouthForm: 0.2,
    breathBase: 0.44,
    breathAmplitude: 0.2,
    cadenceHz: 1.02,
    blinkSuppression: 0.14,
    idleSuppression: 0.12,
  },
  playful_ack: {
    mouthBase: 0.06,
    mouthPeak: 0.28,
    mouthForm: 0.26,
    breathBase: 0.46,
    breathAmplitude: 0.22,
    cadenceHz: 1.3,
    blinkSuppression: 0.18,
    idleSuppression: 0.12,
  },
  guard_ack: {
    mouthBase: 0.02,
    mouthPeak: 0.1,
    mouthForm: -0.18,
    breathBase: 0.24,
    breathAmplitude: 0.06,
    cadenceHz: 0.52,
    blinkSuppression: 0.22,
    idleSuppression: 0.18,
  },
  repair_ack: {
    mouthBase: 0.03,
    mouthPeak: 0.14,
    mouthForm: 0.06,
    breathBase: 0.34,
    breathAmplitude: 0.12,
    cadenceHz: 0.7,
    blinkSuppression: 0.14,
    idleSuppression: 0.1,
  },
  invite_ack: {
    mouthBase: 0.04,
    mouthPeak: 0.18,
    mouthForm: 0.1,
    breathBase: 0.38,
    breathAmplitude: 0.14,
    cadenceHz: 0.88,
    blinkSuppression: 0.12,
    idleSuppression: 0.08,
  },
  ritual_ack: {
    mouthBase: 0.05,
    mouthPeak: 0.22,
    mouthForm: 0.24,
    breathBase: 0.46,
    breathAmplitude: 0.22,
    cadenceHz: 1.35,
    blinkSuppression: 0.18,
    idleSuppression: 0.14,
  },
  memory_ack: {
    mouthBase: 0.03,
    mouthPeak: 0.18,
    mouthForm: 0.16,
    breathBase: 0.4,
    breathAmplitude: 0.18,
    cadenceHz: 1.0,
    blinkSuppression: 0.14,
    idleSuppression: 0.12,
  },
};

const MOOD_PARAMETER_BIAS = {
  calm: { mouthPeak: -0.04, mouthForm: 0.04, breathAmplitude: 0.02, cadenceHz: -0.14 },
  engaged: { mouthPeak: 0.04, mouthForm: 0.08, breathAmplitude: 0.04, cadenceHz: 0.1 },
  softened: { mouthPeak: -0.02, mouthForm: 0.12, breathAmplitude: 0.03, cadenceHz: -0.04 },
  guarded: { mouthPeak: -0.06, mouthForm: -0.1, breathAmplitude: -0.02, cadenceHz: -0.12, idleSuppression: 0.08 },
  playful: { mouthPeak: 0.08, mouthForm: 0.16, breathAmplitude: 0.06, cadenceHz: 0.24 },
  reflective: { mouthPeak: -0.04, mouthForm: -0.04, breathAmplitude: -0.01, cadenceHz: -0.16, idleSuppression: 0.06 },
  heavy: { mouthPeak: -0.08, mouthForm: -0.12, breathAmplitude: -0.04, cadenceHz: -0.18, idleSuppression: 0.12 },
  neutral: {},
};

const FEEDBACK_PARAMETER_PULSES = {
  ack: { mouthOpen: 0.08, mouthForm: 0.08, breath: 0.06, angleX: 0.02 },
  warmth: { mouthOpen: 0.12, mouthForm: 0.18, breath: 0.1, angleX: 0.04 },
  playful: { mouthOpen: 0.14, mouthForm: 0.24, breath: 0.12, angleX: 0.08 },
  guard: { mouthOpen: -0.04, mouthForm: -0.2, breath: -0.03, angleX: -0.04 },
  repair: { mouthOpen: 0.04, mouthForm: 0.06, breath: 0.05, angleX: 0.01 },
  memory: { mouthOpen: 0.06, mouthForm: 0.1, breath: 0.06, angleX: 0.02 },
  ritual: { mouthOpen: 0.1, mouthForm: 0.18, breath: 0.09, angleX: 0.05 },
  invite: { mouthOpen: 0.08, mouthForm: 0.12, breath: 0.06, angleX: 0.03 },
};

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function resolveRealtimeVisemePose(speechActivity = {}) {
  if (typeof speechActivity?.visemeId !== 'number' || speechActivity.visemeId < 0) {
    return null;
  }

  return {
    label: speechActivity?.visemeLabel || `viseme_${speechActivity.visemeId}`,
    symbol: speechActivity?.visemeSymbol || '',
    openness: clamp(Number(speechActivity?.visemeOpenness || 0), 0, 1),
    form: clamp(Number(speechActivity?.visemeForm || 0), -1, 1),
    blink: typeof speechActivity?.visemeBlink === 'number' ? clamp(Number(speechActivity.visemeBlink || 0), 0, 1) : null,
    expressionBias: typeof speechActivity?.visemeExpressionBias === 'number'
      ? clamp(Number(speechActivity.visemeExpressionBias || 0), -1, 1)
      : null,
    smile: typeof speechActivity?.visemeSmile === 'number' ? clamp(Number(speechActivity.visemeSmile || 0), 0, 1) : null,
    frown: typeof speechActivity?.visemeFrown === 'number' ? clamp(Number(speechActivity.visemeFrown || 0), 0, 1) : null,
    browUp: typeof speechActivity?.visemeBrowUp === 'number' ? clamp(Number(speechActivity.visemeBrowUp || 0), 0, 1) : null,
    browDown: typeof speechActivity?.visemeBrowDown === 'number' ? clamp(Number(speechActivity.visemeBrowDown || 0), 0, 1) : null,
    browExpression: typeof speechActivity?.visemeBrowExpression === 'number'
      ? clamp(Number(speechActivity.visemeBrowExpression || 0), -1, 1)
      : null,
    visemeId: Number(speechActivity?.visemeId || 0),
    nextVisemeId: typeof speechActivity?.visemeNextId === 'number' ? Number(speechActivity.visemeNextId) : null,
  };
}

export function resolveScenePreset(relationshipStage = 'init') {
  return STAGE_SCENE_PRESETS[relationshipStage] || STAGE_SCENE_PRESETS.init;
}

export function resolveMotionSelection({ mood = 'neutral', isSpeaking = false, motions = {}, relationshipStage = 'init' }) {
  const groups = Object.keys(motions || {});
  if (groups.length === 0) {
    return null;
  }

  const preferences = isSpeaking
    ? SPEAKING_GROUPS
    : MOOD_GROUP_PREFERENCES[mood] || MOOD_GROUP_PREFERENCES.neutral;

  const selectedGroup = preferences.find((group) => groups.includes(group)) || groups[0];
  const entries = motions[selectedGroup] || [];
  const baseIndex = MOOD_INDEX_HINTS[mood] || 0;
  const stageOffset = relationshipStage === 'stable_bonding' || relationshipStage === 'differentiated_companion' ? 1 : 0;
  const index = entries.length > 0 ? (baseIndex + stageOffset) % entries.length : 0;

  return {
    group: selectedGroup,
    index,
    priority: isSpeaking ? 3 : 2,
  };
}

export function resolveStageMotionSelection({
  stageMode = 'idle',
  mood = 'neutral',
  motions = {},
  relationshipStage = 'init',
}) {
  const groups = Object.keys(motions || {});
  if (groups.length === 0) {
    return null;
  }

  const preferences = STAGE_MODE_GROUP_PREFERENCES[stageMode]
    || (stageMode === 'speaking' ? SPEAKING_GROUPS : MOOD_GROUP_PREFERENCES[mood])
    || MOOD_GROUP_PREFERENCES.neutral;

  const selectedGroup = preferences.find((group) => groups.includes(group)) || groups[0];
  const entries = motions[selectedGroup] || [];
  const baseIndex = (
    stageMode === 'ritual_ack' ? 1
      : stageMode === 'memory_ack' ? 0
        : MOOD_INDEX_HINTS[mood] || 0
  );
  const stageOffset = relationshipStage === 'stable_bonding' || relationshipStage === 'differentiated_companion' ? 1 : 0;
  const index = entries.length > 0 ? (baseIndex + stageOffset) % entries.length : 0;

  return {
    group: selectedGroup,
    index,
    priority: stageMode === 'speaking' ? 4 : (stageMode.endsWith('_ack') || stageMode === 'ack') ? 5 : 2,
  };
}

export function resolveExpressionSelection({ mood = 'neutral', expressions = [] }) {
  if (!Array.isArray(expressions) || expressions.length === 0) {
    return '';
  }

  const preferredTerms = {
    playful: ['smile', 'happy'],
    softened: ['smile', 'soft'],
    guarded: ['serious', 'angry'],
    heavy: ['sad', 'serious'],
    reflective: ['serious', 'focus'],
    engaged: ['smile', 'focus'],
  }[mood] || [];

  const normalized = expressions.map((item) => {
    const id = item?.File?.split('/').pop()?.replace('.exp3.json', '') || item?.Name || '';
    return { id, lower: id.toLowerCase() };
  });

  const match = normalized.find((item) => preferredTerms.some((term) => item.lower.includes(term)));
  return match?.id || normalized[0]?.id || '';
}

export function resolveStageExpressionSelection({ stageMode = 'idle', mood = 'neutral', expressions = [] }) {
  if (!Array.isArray(expressions) || expressions.length === 0) {
    return '';
  }

  const preferredTerms = STAGE_MODE_EXPRESSION_TERMS[stageMode] || [];
  const normalized = expressions.map((item) => {
    const id = item?.File?.split('/').pop()?.replace('.exp3.json', '') || item?.Name || '';
    return { id, lower: id.toLowerCase() };
  });

  const match = normalized.find((item) => preferredTerms.some((term) => item.lower.includes(term)));
  return match?.id || resolveExpressionSelection({ mood, expressions });
}

export function resolveFeedbackMotionSelection({ cue, motions = {}, relationshipStage = 'init' }) {
  if (!cue) {
    return null;
  }

  const groups = Object.keys(motions || {});
  if (groups.length === 0) {
    return null;
  }

  const level = cue.level || 'medium';
  const cueIntent = cue.intent || cue.type || 'ack';
  const preferences = FEEDBACK_GROUP_PREFERENCES[cueIntent]?.[level] || ['Idle', 'Tap', ''];
  const selectedGroup = preferences.find((group) => groups.includes(group)) || groups[0];
  const entries = motions[selectedGroup] || [];
  const cueOffset = cueIntent === 'ritual'
    ? (level === 'high' ? 1 : 0)
    : (level === 'low' ? 0 : 1);
  const stageOffset = relationshipStage === 'stable_bonding' || relationshipStage === 'differentiated_companion' ? 1 : 0;
  const index = entries.length > 0 ? (cueOffset + stageOffset) % entries.length : 0;
  const priority = level === 'high' ? 5 : level === 'medium' ? 4 : 3;

  return {
    group: selectedGroup,
    index,
    priority,
  };
}

export function resolveFeedbackExpressionSelection({ cue, expressions = [], fallbackMood = 'neutral' }) {
  if (!cue) {
    return resolveExpressionSelection({ mood: fallbackMood, expressions });
  }

  if (!Array.isArray(expressions) || expressions.length === 0) {
    return '';
  }

  const cueIntent = cue.intent || cue.type || 'ack';
  const preferredTerms = FEEDBACK_EXPRESSION_TERMS[cueIntent] || [];
  const normalized = expressions.map((item) => {
    const id = item?.File?.split('/').pop()?.replace('.exp3.json', '') || item?.Name || '';
    return { id, lower: id.toLowerCase() };
  });

  const match = normalized.find((item) => preferredTerms.some((term) => item.lower.includes(term)));
  return match?.id || resolveExpressionSelection({ mood: fallbackMood, expressions });
}

export function resolveFeedbackParameterPulse({ cue }) {
  if (!cue) {
    return null;
  }
  const cueIntent = cue.intent || cue.type || 'ack';
  const level = cue.level || 'medium';
  const basePulse = FEEDBACK_PARAMETER_PULSES[cueIntent];
  if (!basePulse) {
    return null;
  }

  const intensityMultiplier = {
    low: 0.72,
    medium: 1,
    high: 1.18,
  }[level] || 1;

  return {
    mouthOpen: basePulse.mouthOpen * intensityMultiplier,
    mouthForm: basePulse.mouthForm * intensityMultiplier,
    breath: basePulse.breath * intensityMultiplier,
    angleX: basePulse.angleX * intensityMultiplier,
    durationMs: cue.durationMs || 1800,
  };
}

export function resolveSpeechBlendExpressionSelection({ speechActivity = {}, expressions = [], fallbackMood = 'neutral' }) {
  if (!Array.isArray(expressions) || expressions.length === 0) {
    return '';
  }

  const smile = Number(speechActivity?.visemeSmile ?? 0);
  const frown = Number(speechActivity?.visemeFrown ?? 0);
  const expressionBias = Number(speechActivity?.visemeExpressionBias ?? 0);
  const eyeBlink = Number(speechActivity?.visemeBlink ?? 0);
  const browUp = Number(speechActivity?.visemeBrowUp ?? 0);
  const browDown = Number(speechActivity?.visemeBrowDown ?? 0);
  const browExpression = Number(speechActivity?.visemeBrowExpression ?? 0);

  const normalized = expressions.map((item) => {
    const id = item?.File?.split('/').pop()?.replace('.exp3.json', '') || item?.Name || '';
    return { id, lower: id.toLowerCase() };
  });

  let preferredTerms = [];
  if ((smile >= 0.18) || (expressionBias >= 0.18) || (browUp >= 0.18) || (browExpression >= 0.14)) {
    preferredTerms = ['smile', 'happy', 'soft'];
  } else if ((frown >= 0.12) || (expressionBias <= -0.14) || (browDown >= 0.18) || (browExpression <= -0.14)) {
    preferredTerms = ['serious', 'angry', 'sad'];
  } else if ((browUp >= 0.12) || (eyeBlink >= 0.18)) {
    preferredTerms = ['focus', 'soft', 'smile'];
  } else if ((expressionBias >= 0.08) || (browExpression >= 0.08)) {
    preferredTerms = ['soft', 'focus', 'smile'];
  } else {
    return '';
  }

  const match = normalized.find((item) => preferredTerms.some((term) => item.lower.includes(term)));
  return match?.id || resolveExpressionSelection({ mood: fallbackMood, expressions });
}

export function resolveSpeechParameterProfile({
  stageMode = 'idle',
  mood = 'neutral',
  isSpeaking = false,
}) {
  const baseProfile = STAGE_PARAMETER_PROFILES[stageMode]
    || (isSpeaking ? STAGE_PARAMETER_PROFILES.speaking : STAGE_PARAMETER_PROFILES.idle);
  const moodBias = MOOD_PARAMETER_BIAS[mood] || MOOD_PARAMETER_BIAS.neutral;

  return {
    mouthBase: clamp(baseProfile.mouthBase + (moodBias.mouthBase || 0), 0, 0.25),
    mouthPeak: clamp(baseProfile.mouthPeak + (moodBias.mouthPeak || 0), 0.02, 0.9),
    mouthForm: clamp(baseProfile.mouthForm + (moodBias.mouthForm || 0), -1, 1),
    breathBase: clamp(baseProfile.breathBase + (moodBias.breathBase || 0), 0.05, 1),
    breathAmplitude: clamp(baseProfile.breathAmplitude + (moodBias.breathAmplitude || 0), 0.02, 0.4),
    cadenceHz: clamp(baseProfile.cadenceHz + (moodBias.cadenceHz || 0), 0.35, 3.4),
    blinkSuppression: clamp(baseProfile.blinkSuppression + (moodBias.blinkSuppression || 0), 0, 0.9),
    idleSuppression: clamp(baseProfile.idleSuppression + (moodBias.idleSuppression || 0), 0, 0.8),
  };
}

export function resolveModelParameterTargets({
  stageMode = 'idle',
  mood = 'neutral',
  isSpeaking = false,
  speechActivity = {},
  feedbackPulse = null,
  elapsedMs = 0,
}) {
  const profile = resolveSpeechParameterProfile({ stageMode, mood, isSpeaking });
  const chunkIndex = Number(speechActivity?.chunkIndex || 0);
  const totalChunks = Math.max(1, Number(speechActivity?.totalChunks || 1));
  const textLength = String(speechActivity?.text || '').trim().length;
  const realProgress = clamp(Number(speechActivity?.progress || 0), 0, 1);
  const realEnergy = clamp(Number(speechActivity?.energy || 0), 0, 1);
  const realtimeViseme = resolveRealtimeVisemePose(speechActivity);
  const viseme = realtimeViseme || (
    (typeof speechActivity?.visemeOpenness === 'number')
      ? {
        label: speechActivity?.visemeLabel || 'rest',
        symbol: speechActivity?.visemeSymbol || '',
        openness: clamp(Number(speechActivity?.visemeOpenness || 0), 0, 1),
        form: clamp(Number(speechActivity?.visemeForm || 0), -1, 1),
        blink: null,
        expressionBias: null,
        smile: null,
        frown: null,
        visemeId: null,
        nextVisemeId: null,
      }
      : estimateSpeechViseme({
        text: speechActivity?.text || '',
        progress: realProgress,
        energy: realEnergy,
      })
  );
  const phase = ((elapsedMs / 1000) * profile.cadenceHz * Math.PI * 2) + (chunkIndex * 0.67);
  const syntheticSpeechPulse = isSpeaking
    ? clamp(
      (Math.max(0, Math.sin(phase)) * 0.78)
      + (Math.max(0, Math.sin((phase * 0.5) + 0.65)) * 0.22),
      0,
      1,
    )
    : 0;
  const progressPulse = isSpeaking ? (0.55 + (realProgress * 0.45)) : 0;
  const speechPulse = realEnergy > 0
    ? clamp((realEnergy * 0.82) + (progressPulse * 0.18), 0, 1)
    : syntheticSpeechPulse;
  const breathPulse = (Math.sin((elapsedMs / 1000) * Math.PI * Math.max(0.22, profile.cadenceHz * 0.35)) + 1) * 0.5;
  const textBoost = isSpeaking ? clamp((textLength / 22) + 0.25, 0.45, 1) : 0;
  const cadenceBoost = isSpeaking ? (0.76 + (0.24 * (chunkIndex / totalChunks))) : 0;
  const articulation = isSpeaking
    ? clamp((speechPulse * 0.58) + (viseme.openness * 0.42), 0, 1)
    : 0;
  const pulseProgress = clamp(Number(feedbackPulse?.progress || 0), 0, 1);
  const pulseEnvelope = feedbackPulse
    ? Math.max(0, 1 - pulseProgress)
    : 0;
  const pulseMouthOpen = Number(feedbackPulse?.mouthOpen || 0) * pulseEnvelope;
  const pulseMouthForm = Number(feedbackPulse?.mouthForm || 0) * pulseEnvelope;
  const pulseBreath = Number(feedbackPulse?.breath || 0) * pulseEnvelope;
  const pulseAngleX = Number(feedbackPulse?.angleX || 0) * pulseEnvelope;

  return {
    mouthOpen: clamp(
      profile.mouthBase + (profile.mouthPeak * articulation * textBoost * cadenceBoost) + pulseMouthOpen,
      0,
      1,
    ),
    mouthForm: clamp(
      profile.mouthForm
      + (isSpeaking ? ((speechPulse - 0.5) * 0.08) + (viseme.form * 0.34) : 0)
      + ((viseme.expressionBias || 0) * 0.1)
      + ((viseme.browExpression || 0) * 0.06)
      + (((viseme.smile || 0) - (viseme.frown || 0)) * 0.08)
      + pulseMouthForm,
      -1,
      1,
    ),
    breath: clamp(
      profile.breathBase + (profile.breathAmplitude * (isSpeaking ? (0.36 + (speechPulse * 0.64)) : breathPulse)) + pulseBreath,
      0,
      1,
    ),
    angleX: clamp(pulseAngleX, -1, 1),
    bodyAngleX: clamp(pulseAngleX * 0.7, -1, 1),
    blinkSuppression: isSpeaking ? clamp(profile.blinkSuppression + ((viseme.blink || 0) * 0.18), 0, 0.95) : 0,
    idleSuppression: isSpeaking ? profile.idleSuppression : 0,
    cadenceHz: profile.cadenceHz,
    visemeLabel: viseme.label,
    visemeSymbol: viseme.symbol,
    visemeId: viseme.visemeId ?? null,
    visemeNextId: viseme.nextVisemeId ?? null,
    eyeBlink: viseme.blink ?? null,
    expressionBias: viseme.expressionBias ?? null,
    browExpression: viseme.browExpression ?? null,
    browUp: viseme.browUp ?? null,
    browDown: viseme.browDown ?? null,
  };
}
