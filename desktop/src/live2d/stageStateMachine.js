const STAGE_STATE_CONFIG = {
  idle: { label: 'Idle', source: 'baseline', priorityRank: 10, dwellMs: 0 },
  attentive: { label: 'Attentive', source: 'mood', priorityRank: 24, dwellMs: 0 },
  listening: { label: 'Listening', source: 'audio', priorityRank: 58, dwellMs: 0 },
  thinking: { label: 'Thinking', source: 'audio', priorityRank: 52, dwellMs: 0 },
  playful: { label: 'Playful', source: 'mood', priorityRank: 30, dwellMs: 0 },
  guarded: { label: 'Guarded', source: 'mood', priorityRank: 34, dwellMs: 0 },
  reflective: { label: 'Reflective', source: 'mood', priorityRank: 28, dwellMs: 0 },
  speaking: { label: 'Speaking', source: 'audio', priorityRank: 64, dwellMs: 0 },
  ack: { label: 'Ack', source: 'presentation', priorityRank: 68, dwellMs: 650 },
  warmth_ack: { label: 'Warmth Ack', source: 'presentation', priorityRank: 74, dwellMs: 820 },
  playful_ack: { label: 'Playful Ack', source: 'presentation', priorityRank: 76, dwellMs: 840 },
  guard_ack: { label: 'Guard Ack', source: 'presentation', priorityRank: 82, dwellMs: 920 },
  repair_ack: { label: 'Repair Ack', source: 'presentation', priorityRank: 86, dwellMs: 980 },
  invite_ack: { label: 'Invite Ack', source: 'presentation', priorityRank: 72, dwellMs: 760 },
  ritual_ack: { label: 'Ritual Ack', source: 'relationship', priorityRank: 92, dwellMs: 1100 },
  memory_ack: { label: 'Memory Ack', source: 'relationship', priorityRank: 84, dwellMs: 900 },
};

const CUE_PRIORITY_BONUS = {
  low: 0,
  medium: 4,
  high: 8,
};

const CUE_ACK_WINDOW_MS = {
  low: 900,
  medium: 1250,
  high: 1600,
};

function buildDirective(mode, reason, extras = {}) {
  const config = STAGE_STATE_CONFIG[mode] || STAGE_STATE_CONFIG.idle;
  return {
    mode,
    reason,
    label: config.label,
    source: extras.source || config.source,
    priorityRank: extras.priorityRank ?? config.priorityRank,
    dwellMs: extras.dwellMs ?? config.dwellMs,
    cueId: extras.cueId || '',
    cueType: extras.cueType || '',
    cueLevel: extras.cueLevel || '',
  };
}

function resolveMoodCandidate(mood = 'neutral') {
  switch (mood) {
    case 'playful':
      return buildDirective('playful', 'mood:playful');
    case 'guarded':
      return buildDirective('guarded', 'mood:guarded');
    case 'reflective':
    case 'heavy':
      return buildDirective('reflective', `mood:${mood}`);
    case 'engaged':
    case 'softened':
      return buildDirective('attentive', `mood:${mood}`);
    case 'calm':
    case 'neutral':
    default:
      return buildDirective('idle', `mood:${mood || 'neutral'}`);
  }
}

function resolveCueStageMode(cue) {
  const cueIntent = cue?.intent || cue?.type || '';
  if (cueIntent === 'ritual') {
    return 'ritual_ack';
  }
  if (cueIntent === 'memory') {
    return 'memory_ack';
  }
  if (cueIntent === 'repair') {
    return 'repair_ack';
  }
  if (cueIntent === 'guard') {
    return 'guard_ack';
  }
  if (cueIntent === 'playful') {
    return 'playful_ack';
  }
  if (cueIntent === 'warmth') {
    return 'warmth_ack';
  }
  if (cueIntent === 'invite') {
    return 'invite_ack';
  }
  if (cueIntent === 'ack') {
    return 'ack';
  }
  return null;
}

function resolveCueFreshness(relationshipCue) {
  const createdAt = relationshipCue?.createdAt ? Date.parse(relationshipCue.createdAt) : NaN;
  if (!Number.isFinite(createdAt)) {
    return true;
  }
  const level = relationshipCue?.level || 'medium';
  return (Date.now() - createdAt) <= (CUE_ACK_WINDOW_MS[level] || CUE_ACK_WINDOW_MS.medium);
}

export function getStageStateConfig(mode = 'idle') {
  return STAGE_STATE_CONFIG[mode] || STAGE_STATE_CONFIG.idle;
}

export function resolveStageCandidates({
  mood = 'neutral',
  relationshipCue = null,
  isSpeaking = false,
  isThinking = false,
  isListening = false,
} = {}) {
  const candidates = [resolveMoodCandidate(mood)];

  if (isThinking) {
    candidates.push(buildDirective('thinking', 'audio:thinking'));
  }
  if (isListening) {
    candidates.push(buildDirective('listening', 'audio:listening'));
  }
  if (isSpeaking) {
    candidates.push(buildDirective('speaking', 'audio:speaking'));
  }

  const cueStageMode = resolveCueStageMode(relationshipCue);
  if (cueStageMode && resolveCueFreshness(relationshipCue)) {
    const baseConfig = getStageStateConfig(cueStageMode);
    const cueLevel = relationshipCue?.level || 'medium';
    candidates.push(buildDirective(
      cueStageMode,
      `cue:${relationshipCue.type}:${cueLevel}`,
      {
        source: 'relationship',
        priorityRank: baseConfig.priorityRank + (CUE_PRIORITY_BONUS[cueLevel] || 0),
        dwellMs: Math.max(baseConfig.dwellMs, Math.round((relationshipCue?.durationMs || 0) * 0.28)),
        cueId: relationshipCue?.id || '',
        cueType: relationshipCue?.type || '',
        cueLevel,
      },
    ));
  }

  return candidates.sort((left, right) => right.priorityRank - left.priorityRank);
}

export function resolveStageState(input = {}) {
  const [winner] = resolveStageCandidates(input);
  return winner || buildDirective('idle', 'fallback:idle');
}

export function shouldApplyStageTransition({
  currentMode = 'idle',
  currentPriority = 0,
  currentLockedUntil = 0,
  nextDirective,
  nowMs = Date.now(),
} = {}) {
  if (!nextDirective) {
    return false;
  }

  const locked = Number(currentLockedUntil || 0) > nowMs;
  const sameMode = currentMode === nextDirective.mode;
  const stronger = Number(nextDirective.priorityRank || 0) >= Number(currentPriority || 0);

  if (!locked) {
    return !sameMode || stronger;
  }

  if (sameMode) {
    return false;
  }

  return stronger;
}
