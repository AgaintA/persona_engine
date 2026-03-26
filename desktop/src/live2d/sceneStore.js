export const DEFAULT_MODEL_URL = '/models/hiyori_free_zh/runtime/hiyori_free_t08.model3.json';
export const DEFAULT_STAGE_SCALE = 0.5;
export const MIN_STAGE_SCALE = 0.2;
export const MAX_STAGE_SCALE = 2;
export const DEFAULT_STAGE_OFFSET = 0;

export function createInitialSceneState() {
  return {
    catalog: [],
    modelUrl: DEFAULT_MODEL_URL,
    modelLabel: 'hiyori_free_zh',
    modelSource: 'bundled',
    modelImported: false,
    modelReadme: '/models/hiyori_free_zh/ReadMe.txt',
    modelMetadata: {},
    stageMode: 'idle',
    stageReason: 'boot',
    stageSource: 'boot',
    stagePriority: 0,
    stageEnteredAt: 0,
    stageLockedUntil: 0,
    motionGroup: '',
    motionIndex: 0,
    motionPriority: 2,
    expressionId: '',
    scaleMultiplier: DEFAULT_STAGE_SCALE,
    stageOffsetX: DEFAULT_STAGE_OFFSET,
    stageOffsetY: DEFAULT_STAGE_OFFSET,
    autoRandom: false,
    autoInterval: 10000,
    motionGroups: [],
    expressions: [],
  };
}

export function applyCatalog(state, catalog) {
  const selected = catalog.find((item) => item.url === state.modelUrl) || catalog[0];
  return {
    ...state,
    catalog,
    modelUrl: selected?.url || state.modelUrl,
    modelLabel: selected?.label || state.modelLabel,
    modelSource: selected?.source || state.modelSource,
    modelImported: Boolean(selected?.imported),
    modelReadme: selected?.readme || '',
    modelMetadata: selected?.metadata || {},
  };
}

export function applyModelMeta(state, modelUrl, modelMeta, catalog) {
  const motionGroups = Object.keys(modelMeta?.motions || {});
  const expressions = modelMeta?.expressions || [];
  const selected = (catalog || state.catalog).find((item) => item.url === modelUrl);
  return {
    ...state,
    modelUrl,
    modelLabel: selected?.label || state.modelLabel,
    modelSource: selected?.source || state.modelSource,
    modelImported: Boolean(selected?.imported),
    modelReadme: selected?.readme || '',
    modelMetadata: selected?.metadata || {},
    motionGroups,
    expressions,
    stageMode: state.stageMode || 'idle',
    stageReason: state.stageReason || 'model_loaded',
    stageSource: state.stageSource || 'model',
    stagePriority: state.stagePriority || 0,
    stageLockedUntil: state.stageLockedUntil || 0,
    motionGroup: motionGroups[0] || '',
    motionIndex: 0,
    expressionId: '',
  };
}

export function updateSceneState(state, updates) {
  return {
    ...state,
    ...updates,
    scaleMultiplier: clamp(
      Number(updates.scaleMultiplier ?? state.scaleMultiplier),
      MIN_STAGE_SCALE,
      MAX_STAGE_SCALE,
    ),
    stageOffsetX: Number.isFinite(Number(updates.stageOffsetX ?? state.stageOffsetX))
      ? Number(updates.stageOffsetX ?? state.stageOffsetX)
      : DEFAULT_STAGE_OFFSET,
    stageOffsetY: Number.isFinite(Number(updates.stageOffsetY ?? state.stageOffsetY))
      ? Number(updates.stageOffsetY ?? state.stageOffsetY)
      : DEFAULT_STAGE_OFFSET,
    autoInterval: Math.max(1000, Number(updates.autoInterval ?? state.autoInterval) || 10000),
    motionIndex: Math.max(0, Number(updates.motionIndex ?? state.motionIndex) || 0),
  };
}

export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}
