import {
  resolveFeedbackExpressionSelection,
  resolveFeedbackMotionSelection,
  resolveFeedbackParameterPulse,
  resolveSpeechBlendExpressionSelection,
  resolveStageExpressionSelection,
  resolveStageMotionSelection,
} from './expressionMapper';

const CUE_LEVEL_RANK = {
  low: 1,
  medium: 2,
  high: 3,
};

const CUE_COOLDOWN_MS = {
  low: 2600,
  medium: 1800,
  high: 1200,
};

export function getCuePriorityRank(level = 'medium') {
  return CUE_LEVEL_RANK[level] || CUE_LEVEL_RANK.medium;
}

export function getCueCooldownMs(level = 'medium') {
  return CUE_COOLDOWN_MS[level] || CUE_COOLDOWN_MS.medium;
}

export function mergeQueuedCue(existingCue, incomingCue) {
  if (!existingCue) {
    return {
      ...incomingCue,
      mergedCount: 1,
      mergedSummaries: incomingCue.summary ? [incomingCue.summary] : [],
    };
  }

  const existingRank = getCuePriorityRank(existingCue.level);
  const incomingRank = getCuePriorityRank(incomingCue.level);
  const dominantCue = incomingRank >= existingRank ? incomingCue : existingCue;
  const mergedSummaries = [
    ...(existingCue.mergedSummaries || (existingCue.summary ? [existingCue.summary] : [])),
    ...(incomingCue.summary ? [incomingCue.summary] : []),
  ].filter(Boolean);

  return {
    ...dominantCue,
    id: `${dominantCue.id}-merged-${(existingCue.mergedCount || 1) + 1}`,
    salience: Math.max(existingCue.salience || 0, incomingCue.salience || 0),
    durationMs: Math.max(existingCue.durationMs || 0, incomingCue.durationMs || 0),
    mergedCount: (existingCue.mergedCount || 1) + 1,
    mergedSummaries: [...new Set(mergedSummaries)].slice(-3),
  };
}

export function resolveStagePresentation({
  directive,
  mood = 'neutral',
  relationshipStage = 'init',
  motions = {},
  expressions = [],
}) {
  const stageMode = directive?.mode || 'idle';
  return {
    motionPlan: resolveStageMotionSelection({
      stageMode,
      mood,
      motions,
      relationshipStage,
    }),
    expressionId: resolveStageExpressionSelection({
      stageMode,
      mood,
      expressions,
    }),
  };
}

export function resolveSpeakingPulsePresentation({
  mood = 'neutral',
  relationshipStage = 'init',
  motions = {},
}) {
  const motionPlan = resolveStageMotionSelection({
    stageMode: 'speaking',
    mood,
    motions,
    relationshipStage,
  });
  if (!motionPlan) {
    return null;
  }

  return {
    motionPlan: {
      ...motionPlan,
      priority: Math.max(4, motionPlan.priority || 4),
    },
  };
}

export function resolveSpeechExpressionPresentation({
  speechActivity = {},
  mood = 'neutral',
  expressions = [],
}) {
  const expressionId = resolveSpeechBlendExpressionSelection({
    speechActivity,
    expressions,
    fallbackMood: mood,
  });
  return expressionId ? { expressionId } : null;
}

export function resolveFeedbackPresentation({
  cue,
  mood = 'neutral',
  relationshipStage = 'init',
  motions = {},
  expressions = [],
}) {
  if (!cue) {
    return null;
  }

  return {
    motionPlan: resolveFeedbackMotionSelection({
      cue,
      motions,
      relationshipStage,
    }),
    expressionId: resolveFeedbackExpressionSelection({
      cue,
      expressions,
      fallbackMood: mood,
    }),
    parameterPulse: resolveFeedbackParameterPulse({ cue }),
    badge: {
      label: `${cue.label || 'Stage feedback'}${cue.mergedCount > 1 ? ` x${cue.mergedCount}` : ''}`,
      summary: (cue.mergedSummaries || (cue.summary ? [cue.summary] : [])).join(' | '),
      type: cue.intent || cue.type || 'ack',
      level: cue.level || 'medium',
      salience: cue.salience || 0,
    },
  };
}
