import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  resolveModelParameterTargets,
  resolveScenePreset,
} from '../live2d/expressionMapper';
import {
  bindPointerDrag,
  createPixiApplication,
  ensureLive2DClass,
  fetchModelCatalog,
  fitModelToViewport,
  loadModelMeta,
} from '../live2d/modelLoader';
import {
  applyCatalog,
  applyModelMeta,
  clamp,
  createInitialSceneState,
  DEFAULT_MODEL_URL,
  DEFAULT_STAGE_SCALE,
  MAX_STAGE_SCALE,
  MIN_STAGE_SCALE,
  updateSceneState,
} from '../live2d/sceneStore';
import {
  getCueCooldownMs,
  mergeQueuedCue,
  resolveFeedbackPresentation,
  resolveSpeakingPulsePresentation,
  resolveSpeechExpressionPresentation,
  resolveStagePresentation,
} from '../live2d/presentationDirector';
import {
  getStageStateConfig,
  resolveStageState,
  shouldApplyStageTransition,
} from '../live2d/stageStateMachine';

const SPEECH_EXPRESSION_COOLDOWN_MS = 220;
const SPEECH_EXPRESSION_RESTORE_MS = 180;
const REPLAY_OPTIONS = [
  { value: 'ritual', labelKey: 'studio.replayRitual', fallback: 'Replay Ritual' },
  { value: 'memory', labelKey: 'studio.replayMemory', fallback: 'Replay Memory' },
  { value: 'overload', labelKey: 'studio.replayCooldown', fallback: 'Replay Cooldown' },
];

const PARAMETER_CANDIDATES = {
  mouthOpen: ['ParamMouthOpenY', 'PARAM_MOUTH_OPEN_Y'],
  mouthForm: ['ParamMouthForm', 'PARAM_MOUTH_FORM'],
  breath: ['ParamBreath', 'PARAM_BREATH'],
  eyeLeft: ['ParamEyeLOpen', 'PARAM_EYE_L_OPEN'],
  eyeRight: ['ParamEyeROpen', 'PARAM_EYE_R_OPEN'],
  angleX: ['ParamAngleX', 'PARAM_ANGLE_X'],
  angleY: ['ParamAngleY', 'PARAM_ANGLE_Y'],
  angleZ: ['ParamAngleZ', 'PARAM_ANGLE_Z'],
  bodyAngleX: ['ParamBodyAngleX', 'PARAM_BODY_ANGLE_X'],
};

function clamp01(value) {
  return Math.min(1, Math.max(0, value));
}

function lerp(from, to, alpha) {
  return from + ((to - from) * alpha);
}

function resolveViewportAnchor(app, scenePreset) {
  const width = app?.renderer?.width || 0;
  const height = app?.renderer?.height || 0;
  return {
    x: width * (scenePreset?.xRatio || 0.62),
    y: height * (scenePreset?.anchorYRatio || 0.24),
  };
}

function getCoreModel(model) {
  return model?.internalModel?.coreModel || model?.internalModel?._coreModel || null;
}

function readParameterValue(coreModel, id) {
  if (!coreModel || !id || typeof coreModel.getParameterValueById !== 'function') {
    return null;
  }

  try {
    const value = coreModel.getParameterValueById(id);
    return Number.isFinite(value) ? value : null;
  } catch {
    return null;
  }
}

function setParameterValue(coreModel, id, value, weight = 1) {
  if (!coreModel || !id || typeof coreModel.setParameterValueById !== 'function') {
    return false;
  }

  try {
    coreModel.setParameterValueById(id, value, weight);
    return true;
  } catch {
    return false;
  }
}

function resolveParameterBindings(model) {
  const coreModel = getCoreModel(model);
  const bindings = {};

  Object.entries(PARAMETER_CANDIDATES).forEach(([slot, ids]) => {
    const match = ids.find((id) => readParameterValue(coreModel, id) != null);
    if (match) {
      bindings[slot] = match;
    }
  });

  return bindings;
}

const Live2DViewer = ({
  mood = 'neutral',
  relationshipStage = 'init',
  isSpeaking = false,
  isThinking = false,
  isListening = false,
  speechActivity = { chunkIndex: 0, totalChunks: 0, text: '' },
  relationshipCue = null,
  stageScale = DEFAULT_STAGE_SCALE,
  stageModelUrl = DEFAULT_MODEL_URL,
  modelCatalogState = { items: [], summary: {}, loading: false, busy: false, error: '' },
  studioVisible = false,
  onStageScaleChange,
  onStageModelChange,
  onImportStageModel,
  onReloadModelCatalog,
  onClearImportedModels,
  onResetStageDefaults,
  replayState = { running: false, label: '' },
  recordingState = { active: false, stepCount: 0, hasRecording: false },
  onEmbodiedInteraction,
  onRunReplay,
  onStopReplay,
  onStartRecording,
  onStopRecording,
  onReplayRecording,
  t = (key, fallback) => fallback || key,
}) => {
  const hostRef = useRef(null);
  const stageMountRef = useRef(null);
  const stageViewRef = useRef(null);
  const appRef = useRef(null);
  const modelRef = useRef(null);
  const modelMetaRef = useRef(null);
  const live2DModelClassRef = useRef(null);
  const autoTimerRef = useRef(null);
  const feedbackTimerRef = useRef(null);
  const cueCooldownTimerRef = useRef(null);
  const stageDwellTimerRef = useRef(null);
  const cueCooldownUntilRef = useRef(0);
  const pendingCueRef = useRef(null);
  const feedbackPulseRef = useRef(null);
  const latestCueIdRef = useRef('');
  const acknowledgedStageCueIdRef = useRef('');
  const latestSpeechChunkRef = useRef('');
  const logSeqRef = useRef(0);
  const parameterAnimationFrameRef = useRef(null);
  const onStageScaleChangeRef = useRef(onStageScaleChange);
  const onStageModelChangeRef = useRef(onStageModelChange);
  const filePickerRef = useRef(null);
  const scenePresetRef = useRef(null);
  const speechExpressionRef = useRef({
    id: '',
    lastAppliedAt: 0,
    lastDetectedAt: 0,
  });
  const parameterBindingsRef = useRef({});
  const parameterStateRef = useRef({
    mouthOpen: 0,
    mouthForm: 0,
    breath: 0.3,
    angleX: 0,
    bodyAngleX: 0,
    cadenceHz: 0,
    blinkSuppression: 0,
    idleSuppression: 0,
    eyeBlink: null,
    expressionBias: null,
    browExpression: null,
    browUp: null,
    browDown: null,
    visemeLabel: 'rest',
    visemeSymbol: '',
    visemeId: null,
    visemeNextId: null,
  });
  const parameterHudAtRef = useRef(0);

  const [ready, setReady] = useState(false);
  const [status, setStatus] = useState(t('studio.loadingRuntime', 'Loading Live2D runtime...'));
  const [logs, setLogs] = useState([]);
  const [scene, setScene] = useState(() => createInitialSceneState());
  const [feedbackBadge, setFeedbackBadge] = useState(null);
  const [cooldownBadge, setCooldownBadge] = useState('');
  const [replayScenario, setReplayScenario] = useState('ritual');
  const [studioTab, setStudioTab] = useState('view');
  const [parameterHud, setParameterHud] = useState(() => ({
    mouthOpen: 0,
    mouthForm: 0,
    breath: 0.3,
    angleX: 0,
    bodyAngleX: 0,
    cadenceHz: 0,
    blinkSuppression: 0,
    idleSuppression: 0,
    eyeBlink: null,
    expressionBias: null,
    browExpression: null,
    browUp: null,
    browDown: null,
    visemeLabel: 'rest',
    visemeSymbol: '',
    visemeId: null,
    visemeNextId: null,
  }));
  const displayScaleMultiplier = scene.scaleMultiplier || DEFAULT_STAGE_SCALE;
  const importedModelCount = Number(modelCatalogState?.summary?.importedCount || 0);

  useEffect(() => {
    onStageScaleChangeRef.current = onStageScaleChange;
  }, [onStageScaleChange]);

  useEffect(() => {
    onStageModelChangeRef.current = onStageModelChange;
  }, [onStageModelChange]);

  const updateScaleMultiplier = (resolveNextScale, options = {}) => {
    const { notifyParent = true } = options;
    setScene((prev) => {
      const nextScale = clamp(
        Number(typeof resolveNextScale === 'function'
          ? resolveNextScale(prev.scaleMultiplier || DEFAULT_STAGE_SCALE)
          : resolveNextScale),
        MIN_STAGE_SCALE,
        MAX_STAGE_SCALE,
      );
      if (Math.abs((prev.scaleMultiplier || DEFAULT_STAGE_SCALE) - nextScale) < 0.0001) {
        return prev;
      }
      if (notifyParent) {
        onStageScaleChangeRef.current?.(nextScale);
      }
      return updateSceneState(prev, { scaleMultiplier: nextScale });
    });
  };

  const setScaleMultiplier = (nextValue) => {
    updateScaleMultiplier(Number(nextValue));
  };

  const nudgeScaleMultiplier = (delta) => {
    updateScaleMultiplier((currentScale) => Number(currentScale || DEFAULT_STAGE_SCALE) + delta);
  };

  const resetScaleMultiplier = () => {
    updateScaleMultiplier(DEFAULT_STAGE_SCALE);
  };

  useEffect(() => {
    const normalizedScale = clamp(Number(stageScale || DEFAULT_STAGE_SCALE), MIN_STAGE_SCALE, MAX_STAGE_SCALE);
    if (Math.abs((scene.scaleMultiplier || DEFAULT_STAGE_SCALE) - normalizedScale) < 0.0001) {
      return;
    }
    updateScaleMultiplier(normalizedScale, { notifyParent: false });
  }, [scene.scaleMultiplier, stageScale]);

  useEffect(() => {
    const catalog = modelCatalogState?.items || [];
    if (!ready || catalog.length === 0) {
      return;
    }

    setScene((prev) => {
      const nextScene = applyCatalog(prev, catalog);
      const sameCatalog = prev.catalog.length === catalog.length
        && prev.catalog.every((item, index) => item.url === catalog[index]?.url);
      if (
        sameCatalog
        && nextScene.modelUrl === prev.modelUrl
        && nextScene.modelLabel === prev.modelLabel
        && nextScene.modelImported === prev.modelImported
      ) {
        return prev;
      }
      return nextScene;
    });
  }, [modelCatalogState?.items, ready]);

  useEffect(() => {
    if (!ready || !stageModelUrl || stageModelUrl === scene.modelUrl) {
      return;
    }
    if (!scene.catalog.some((item) => item.url === stageModelUrl)) {
      return;
    }

    let disposed = false;
    loadModel(stageModelUrl, scene.catalog).catch((error) => {
      if (!disposed) {
        console.error('external stage model switch failed', error);
      }
    });

    return () => {
      disposed = true;
    };
  }, [ready, scene.catalog, scene.modelUrl, stageModelUrl]);

  const scenePreset = useMemo(() => resolveScenePreset(relationshipStage), [relationshipStage]);
  scenePresetRef.current = scenePreset;
  const desiredStageState = useMemo(
    () => resolveStageState({
      mood,
      relationshipCue,
      isSpeaking,
      isThinking,
      isListening,
    }),
    [mood, relationshipCue, isSpeaking, isThinking, isListening],
  );
  const activeStageState = useMemo(
    () => ({
      ...desiredStageState,
      mode: scene.stageMode || desiredStageState.mode,
      reason: scene.stageReason || desiredStageState.reason,
      source: scene.stageSource || desiredStageState.source,
      priorityRank: scene.stagePriority || desiredStageState.priorityRank,
      dwellMs: desiredStageState.dwellMs || 0,
      cueId: desiredStageState.cueId || '',
    }),
    [
      desiredStageState,
      scene.stageMode,
      scene.stageReason,
      scene.stageSource,
      scene.stagePriority,
    ],
  );

  const addLog = (message) => {
    const line = {
      id: `${Date.now()}-${logSeqRef.current++}`,
      text: `[${new Date().toLocaleTimeString()}] ${message}`,
    };
    setLogs((prev) => [line, ...prev].slice(0, 12));
  };

  const clearAutoRandomMotion = () => {
    if (autoTimerRef.current) {
      clearInterval(autoTimerRef.current);
      autoTimerRef.current = null;
    }
  };

  const clearFeedbackBadge = () => {
    if (feedbackTimerRef.current) {
      clearTimeout(feedbackTimerRef.current);
      feedbackTimerRef.current = null;
    }
  };

  const clearCueCooldownTimer = () => {
    if (cueCooldownTimerRef.current) {
      clearTimeout(cueCooldownTimerRef.current);
      cueCooldownTimerRef.current = null;
    }
  };

  const clearStageDwellTimer = () => {
    if (stageDwellTimerRef.current) {
      clearTimeout(stageDwellTimerRef.current);
      stageDwellTimerRef.current = null;
    }
  };

  const clearParameterAnimation = () => {
    if (parameterAnimationFrameRef.current) {
      cancelAnimationFrame(parameterAnimationFrameRef.current);
      parameterAnimationFrameRef.current = null;
    }
  };

  const fitModel = () => {
    if (!appRef.current || !modelRef.current) {
      return;
    }

    fitModelToViewport({
      app: appRef.current,
      model: modelRef.current,
      scaleMultiplier: scene.scaleMultiplier,
      scenePreset,
      stageOffsetX: scene.stageOffsetX,
      stageOffsetY: scene.stageOffsetY,
    });
  };

  const applyParameterFrame = (nowMs) => {
    const model = modelRef.current;
    const coreModel = getCoreModel(model);
    const bindings = parameterBindingsRef.current;
    if (!model || !coreModel) {
      return;
    }
    if (
      feedbackPulseRef.current
      && nowMs >= (feedbackPulseRef.current.startedAt + Math.max(240, feedbackPulseRef.current.durationMs || 0))
    ) {
      feedbackPulseRef.current = null;
    }

    const nextTargets = resolveModelParameterTargets({
      stageMode: activeStageState.mode,
      mood,
      isSpeaking,
      speechActivity,
      feedbackPulse: feedbackPulseRef.current
        ? {
          ...feedbackPulseRef.current,
          progress: clamp01(
            (nowMs - feedbackPulseRef.current.startedAt)
            / Math.max(240, feedbackPulseRef.current.durationMs || 1),
          ),
        }
        : null,
      elapsedMs: nowMs,
    });
    const previous = parameterStateRef.current;
    const mouthOpen = lerp(previous.mouthOpen, nextTargets.mouthOpen, isSpeaking ? 0.38 : 0.22);
    const mouthForm = lerp(previous.mouthForm, nextTargets.mouthForm, 0.16);
    const breath = lerp(previous.breath, nextTargets.breath, isSpeaking ? 0.2 : 0.12);
    const angleX = lerp(previous.angleX || 0, nextTargets.angleX || 0, 0.18);
    const bodyAngleX = lerp(previous.bodyAngleX || 0, nextTargets.bodyAngleX || 0, 0.16);
    const blinkSuppression = lerp(previous.blinkSuppression, nextTargets.blinkSuppression, 0.22);
    const idleSuppression = lerp(previous.idleSuppression, nextTargets.idleSuppression, 0.18);

    if (bindings.mouthOpen) {
      setParameterValue(coreModel, bindings.mouthOpen, clamp01(mouthOpen));
    }
    if (bindings.mouthForm) {
      setParameterValue(coreModel, bindings.mouthForm, Math.max(-1, Math.min(1, mouthForm)));
    }
    if (bindings.breath) {
      setParameterValue(coreModel, bindings.breath, clamp01(breath));
    }
    if (bindings.angleX) {
      setParameterValue(coreModel, bindings.angleX, angleX, 1);
    }
    if (bindings.bodyAngleX) {
      setParameterValue(coreModel, bindings.bodyAngleX, bodyAngleX, 1);
    }

    if (blinkSuppression > 0) {
      const eyeBlink = nextTargets.eyeBlink == null ? 0 : clamp01(nextTargets.eyeBlink);
      const eyeOpenTarget = Math.min(1 - (blinkSuppression * 0.08), 1 - (eyeBlink * 0.85));
      if (bindings.eyeLeft) {
        setParameterValue(coreModel, bindings.eyeLeft, eyeOpenTarget, 1);
      }
      if (bindings.eyeRight) {
        setParameterValue(coreModel, bindings.eyeRight, eyeOpenTarget, 1);
      }
    } else if (nextTargets.eyeBlink != null) {
      const eyeOpenTarget = 1 - (clamp01(nextTargets.eyeBlink) * 0.85);
      if (bindings.eyeLeft) {
        setParameterValue(coreModel, bindings.eyeLeft, eyeOpenTarget, 1);
      }
      if (bindings.eyeRight) {
        setParameterValue(coreModel, bindings.eyeRight, eyeOpenTarget, 1);
      }
    }

    if (idleSuppression > 0) {
      ['angleX', 'angleY', 'angleZ', 'bodyAngleX'].forEach((slot) => {
        const id = bindings[slot];
        if (!id) {
          return;
        }
        const currentValue = readParameterValue(coreModel, id);
        if (currentValue == null) {
          return;
        }
        setParameterValue(coreModel, id, lerp(currentValue, 0, idleSuppression * 0.22), 1);
      });
    }

    parameterStateRef.current = {
      mouthOpen,
      mouthForm,
      breath,
      angleX,
      bodyAngleX,
      cadenceHz: nextTargets.cadenceHz,
      blinkSuppression,
      idleSuppression,
      eyeBlink: nextTargets.eyeBlink ?? null,
      expressionBias: nextTargets.expressionBias ?? null,
      browExpression: nextTargets.browExpression ?? null,
      browUp: nextTargets.browUp ?? null,
      browDown: nextTargets.browDown ?? null,
      visemeLabel: nextTargets.visemeLabel || 'rest',
      visemeSymbol: nextTargets.visemeSymbol || '',
      visemeId: nextTargets.visemeId ?? null,
      visemeNextId: nextTargets.visemeNextId ?? null,
    };

    if ((nowMs - parameterHudAtRef.current) > 80) {
      parameterHudAtRef.current = nowMs;
      setParameterHud(parameterStateRef.current);
    }
  };

  const playMotion = async (group, index, priority = 2) => {
    const model = modelRef.current;
    if (!model || !group) {
      return;
    }

    try {
      await model.motion(group, index, priority);
      addLog(`motion group="${group}" index=${index} priority=${priority}`);
    } catch (error) {
      addLog(`motion failed: ${String(error)}`);
    }
  };

  const setExpression = async (nextExpression) => {
    const model = modelRef.current;
    if (!model || !nextExpression) {
      return;
    }

    try {
      await model.expression(nextExpression);
      addLog(`expression: ${nextExpression}`);
    } catch (error) {
      addLog(`expression failed: ${String(error)}`);
    }
  };

  const loadModel = async (url, catalogOverride = scene.catalog) => {
    const app = appRef.current;
    if (!app) {
      return;
    }

    clearAutoRandomMotion();

    if (modelRef.current) {
      app.stage.removeChild(modelRef.current);
      modelRef.current.destroy({ children: true });
      modelRef.current = null;
    }

    setStatus(t('studio.loadingModel', 'Loading model...'));
    const modelMeta = await loadModelMeta(url);
    modelMetaRef.current = modelMeta;

    const Live2DModel = live2DModelClassRef.current;
    const model = await Live2DModel.from(url, { autoInteract: false });
    modelRef.current = model;
    parameterBindingsRef.current = resolveParameterBindings(model);
    parameterStateRef.current = {
      mouthOpen: 0,
      mouthForm: 0,
      breath: 0.3,
      angleX: 0,
      bodyAngleX: 0,
      cadenceHz: 0,
      blinkSuppression: 0,
      idleSuppression: 0,
      eyeBlink: null,
      expressionBias: null,
      browExpression: null,
      browUp: null,
      browDown: null,
      visemeLabel: 'rest',
      visemeSymbol: '',
      visemeId: null,
      visemeNextId: null,
    };
    feedbackPulseRef.current = null;
    setParameterHud(parameterStateRef.current);
    app.stage.addChild(model);

    fitModelToViewport({
      app,
      model,
      scaleMultiplier: scene.scaleMultiplier,
      scenePreset,
      stageOffsetX: scene.stageOffsetX,
      stageOffsetY: scene.stageOffsetY,
    });

    const nextScene = applyModelMeta(scene, url, modelMeta, catalogOverride);
    const stagePresentation = resolveStagePresentation({
      directive: {
        ...desiredStageState,
        mode: nextScene.stageMode || desiredStageState.mode,
        reason: nextScene.stageReason || desiredStageState.reason,
        source: nextScene.stageSource || desiredStageState.source,
        priorityRank: nextScene.stagePriority || desiredStageState.priorityRank,
      },
      mood,
      relationshipStage,
      motions: modelMeta.motions,
      expressions: nextScene.expressions,
    });
    const nextExpression = stagePresentation?.expressionId || '';

    setScene({
      ...nextScene,
      expressionId: nextExpression,
    });

    if (nextExpression) {
      await setExpression(nextExpression);
    }

    setStatus(`Model ready: ${nextScene.modelLabel}`);
    addLog(`model loaded: ${nextScene.modelLabel}`);
    addLog(`params: ${Object.keys(parameterBindingsRef.current).join(', ') || 'none detected'}`);
  };

  useEffect(() => {
    let disposed = false;
    let cleanupPointer = null;

    const init = async () => {
      try {
        live2DModelClassRef.current = await ensureLive2DClass();
        if (disposed) {
          return;
        }

        const mount = stageMountRef.current;
        const host = hostRef.current;
        if (!mount || !host) {
          return;
        }

        const app = await createPixiApplication(mount, host);
        appRef.current = app;
        app.stage.interactive = false;
        stageViewRef.current = app.view;
        app.view.style.cursor = 'grab';

        cleanupPointer = bindPointerDrag(app.view, () => modelRef.current, {
          onHit: (hits) => {
            addLog(`hit: ${hits.join(', ')}`);
          },
          onDragEnd: ({ x, y }) => {
            const anchor = resolveViewportAnchor(appRef.current, scenePresetRef.current);
            setScene((prev) => updateSceneState(prev, {
              stageOffsetX: x - anchor.x,
              stageOffsetY: y - anchor.y,
            }));
          },
          onInteraction: async (payload) => {
            addLog(
              `interaction ${payload.interactionType}:${payload.target || 'none'} `
              + `i=${payload.intensity.toFixed(2)} d=${payload.durationMs}ms`,
            );
            await onEmbodiedInteraction?.(payload);
          },
        });

        const catalog = await fetchModelCatalog();
        if (disposed) {
          return;
        }

        const nextScene = applyCatalog(createInitialSceneState(), catalog);
        const initialModelUrl = catalog.some((item) => item.url === stageModelUrl)
          ? stageModelUrl
          : nextScene.modelUrl;
        const initialScene = updateSceneState(nextScene, { modelUrl: initialModelUrl });
        setScene(initialScene);
        await loadModel(initialModelUrl, catalog);
        if (disposed) {
          return;
        }

        setReady(true);
      } catch (error) {
        console.error('Live2D init failed', error);
        setStatus(`Init failed: ${String(error)}`);
      }
    };

    init();

    return () => {
      disposed = true;
      cleanupPointer?.();
      clearAutoRandomMotion();
      clearFeedbackBadge();
      clearCueCooldownTimer();
      clearStageDwellTimer();
      clearParameterAnimation();
      feedbackPulseRef.current = null;

      if (appRef.current) {
        appRef.current.destroy(true, { children: true });
      }

      appRef.current = null;
      stageViewRef.current = null;
      modelRef.current = null;
      modelMetaRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!ready) {
      return;
    }
    fitModel();
  }, [ready, relationshipStage, scene.scaleMultiplier, scene.stageOffsetX, scene.stageOffsetY]);

  useEffect(() => {
    const onResize = () => fitModel();
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, [relationshipStage, scene.scaleMultiplier, scene.stageOffsetX, scene.stageOffsetY]);

  useEffect(() => {
    if (!ready || !stageViewRef.current) {
      return undefined;
    }

    const canvas = stageViewRef.current;
    const onWheel = (event) => {
      event.preventDefault();
      const app = appRef.current;
      const model = modelRef.current;
      if (!app || !model) {
        return;
      }

      const currentScale = Number(scene.scaleMultiplier || DEFAULT_STAGE_SCALE);
      const nextScale = clamp(
        currentScale + (event.deltaY < 0 ? 0.06 : -0.06),
        MIN_STAGE_SCALE,
        MAX_STAGE_SCALE,
      );
      if (Math.abs(nextScale - currentScale) < 0.0001) {
        return;
      }

      const rect = canvas.getBoundingClientRect();
      const pointerX = (event.clientX - rect.left) * (canvas.width / rect.width);
      const pointerY = (event.clientY - rect.top) * (canvas.height / rect.height);
      const ratio = nextScale / currentScale;
      const nextModelX = pointerX - ((pointerX - model.x) * ratio);
      const nextModelY = pointerY - ((pointerY - model.y) * ratio);
      const anchor = resolveViewportAnchor(app, scenePresetRef.current);

        setScene((prev) => updateSceneState(prev, {
          scaleMultiplier: nextScale,
          stageOffsetX: nextModelX - anchor.x,
          stageOffsetY: nextModelY - anchor.y,
        }));
      onStageScaleChangeRef.current?.(nextScale);
    };

    canvas.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      canvas.removeEventListener('wheel', onWheel);
    };
  }, [ready, scene.scaleMultiplier, scenePreset, scene.stageOffsetX, scene.stageOffsetY]);

  useEffect(() => {
    if (!ready) {
      return undefined;
    }

    const tick = (nowMs) => {
      applyParameterFrame(nowMs);
      parameterAnimationFrameRef.current = requestAnimationFrame(tick);
    };

    parameterAnimationFrameRef.current = requestAnimationFrame(tick);
    return () => clearParameterAnimation();
  }, [
    ready,
    mood,
    isSpeaking,
    speechActivity.chunkIndex,
    speechActivity.text,
    speechActivity.totalChunks,
    activeStageState.mode,
  ]);

  useEffect(() => {
    if (!ready || !modelMetaRef.current) {
      return;
    }

    const presentation = resolveStagePresentation({
      directive: activeStageState,
      mood,
      relationshipStage,
      motions: modelMetaRef.current.motions,
      expressions: modelMetaRef.current.expressions,
    });
    const stagePlan = presentation?.motionPlan;
    if (!stagePlan) {
      return;
    }

    setScene((prev) => updateSceneState(prev, {
      motionGroup: stagePlan.group,
      motionIndex: stagePlan.index,
      motionPriority: stagePlan.priority,
    }));
    playMotion(stagePlan.group, stagePlan.index, stagePlan.priority);

    const nextExpression = presentation?.expressionId || '';
    if (nextExpression) {
      setScene((prev) => updateSceneState(prev, { expressionId: nextExpression }));
      setExpression(nextExpression);
    }
  }, [
    activeStageState.mode,
    activeStageState.reason,
    mood,
    ready,
    relationshipStage,
  ]);

  useEffect(() => {
    if (!ready || !modelMetaRef.current || !isSpeaking) {
      return;
    }

    const chunkKey = `${speechActivity.chunkIndex || 0}:${speechActivity.totalChunks || 0}:${speechActivity.text || ''}`;
    if (!speechActivity.chunkIndex || latestSpeechChunkRef.current === chunkKey) {
      return;
    }
    latestSpeechChunkRef.current = chunkKey;

    const speakingPlan = resolveSpeakingPulsePresentation({
      mood,
      relationshipStage,
      motions: modelMetaRef.current.motions,
    })?.motionPlan;
    if (speakingPlan) {
      playMotion(speakingPlan.group, speakingPlan.index, speakingPlan.priority);
    }
  }, [isSpeaking, mood, ready, relationshipStage, speechActivity.chunkIndex, speechActivity.text, speechActivity.totalChunks]);

  useEffect(() => {
    if (!ready || !modelMetaRef.current) {
      return;
    }

    let cancelled = false;
    const expressions = modelMetaRef.current.expressions || [];

    const applySpeechExpression = async (expressionId, logMessage) => {
      if (!expressionId || cancelled) {
        return;
      }
      setScene((prev) => (prev.expressionId === expressionId ? prev : updateSceneState(prev, { expressionId })));
      await setExpression(expressionId);
      if (logMessage) {
        addLog(logMessage);
      }
    };

    const restoreStageExpression = async () => {
      const fallbackExpression = resolveStagePresentation({
        directive: activeStageState,
        mood,
        relationshipStage,
        motions: modelMetaRef.current?.motions || {},
        expressions,
      })?.expressionId || '';
      speechExpressionRef.current.id = '';
      if (!fallbackExpression || fallbackExpression === scene.expressionId) {
        return;
      }
      await applySpeechExpression(fallbackExpression, `speech expression restore: ${fallbackExpression}`);
    };

    const syncSpeechExpression = async () => {
      const now = Date.now();
      const nextExpression = resolveSpeechExpressionPresentation({
        speechActivity,
        mood,
        expressions,
      })?.expressionId || '';

      if (!isSpeaking) {
        if (speechExpressionRef.current.id) {
          await restoreStageExpression();
        }
        return;
      }

      if (!nextExpression) {
        if (
          speechExpressionRef.current.id
          && (now - speechExpressionRef.current.lastDetectedAt) >= SPEECH_EXPRESSION_RESTORE_MS
        ) {
          await restoreStageExpression();
        }
        return;
      }

      speechExpressionRef.current.lastDetectedAt = now;
      if (speechExpressionRef.current.id === nextExpression || scene.expressionId === nextExpression) {
        speechExpressionRef.current.id = nextExpression;
        return;
      }
      if ((now - speechExpressionRef.current.lastAppliedAt) < SPEECH_EXPRESSION_COOLDOWN_MS) {
        return;
      }

      speechExpressionRef.current.id = nextExpression;
      speechExpressionRef.current.lastAppliedAt = now;
      await applySpeechExpression(nextExpression, `speech expression: ${nextExpression}`);
    };

    syncSpeechExpression();
    return () => {
      cancelled = true;
    };
  }, [
    activeStageState.mode,
    isSpeaking,
    mood,
    ready,
    relationshipStage,
    scene.expressionId,
    activeStageState.reason,
    speechActivity.visemeBlink,
    speechActivity.visemeBrowDown,
    speechActivity.visemeBrowExpression,
    speechActivity.visemeBrowUp,
    speechActivity.visemeExpressionBias,
    speechActivity.visemeFrown,
    speechActivity.visemeSmile,
  ]);

  useEffect(() => {
    if (!isSpeaking) {
      latestSpeechChunkRef.current = '';
    }
  }, [isSpeaking]);

  useEffect(() => {
    if (!ready || !modelMetaRef.current) {
      return;
    }

    if (desiredStageState.cueId && acknowledgedStageCueIdRef.current === desiredStageState.cueId) {
      return;
    }

    const nextState = desiredStageState;
    const nowMs = Date.now();
    const currentMode = scene.stageMode || 'idle';
    const currentPriority = scene.stagePriority || 0;
    const sameSignature = (
      currentMode === nextState.mode
      && scene.stageReason === nextState.reason
      && scene.stageSource === nextState.source
      && currentPriority === nextState.priorityRank
    );
    if (sameSignature) {
      return;
    }

    if (!shouldApplyStageTransition({
      currentMode,
      currentPriority,
      currentLockedUntil: scene.stageLockedUntil,
      nextDirective: nextState,
      nowMs,
    })) {
      return;
    }

    clearStageDwellTimer();
    const config = getStageStateConfig(nextState.mode);
    const stageDwellMs = nextState.dwellMs || config.dwellMs;
    const lockedUntil = stageDwellMs > 0 ? nowMs + stageDwellMs : 0;
    setScene((prev) => updateSceneState(prev, {
      stageMode: nextState.mode,
      stageReason: nextState.reason,
      stageSource: nextState.source,
      stagePriority: nextState.priorityRank,
      stageEnteredAt: nowMs,
      stageLockedUntil: lockedUntil,
    }));
    if (nextState.cueId) {
      acknowledgedStageCueIdRef.current = nextState.cueId;
    }
    addLog(
      `stage ${currentMode} -> ${nextState.mode} `
      + `(${nextState.reason}, source=${nextState.source}, p=${nextState.priorityRank})`,
    );

    if (lockedUntil > 0) {
      stageDwellTimerRef.current = setTimeout(() => {
        const fallback = resolveStageState({
          mood,
          relationshipCue: null,
          isSpeaking,
          isThinking,
          isListening,
        });
        setScene((prev) => updateSceneState(prev, {
          stageMode: fallback.mode,
          stageReason: `${nextState.mode}:dwell_complete`,
          stageSource: fallback.source,
          stagePriority: fallback.priorityRank,
          stageEnteredAt: Date.now(),
          stageLockedUntil: 0,
        }));
      }, Math.max(0, lockedUntil - nowMs));
    }
  }, [
    desiredStageState,
    isListening,
    isSpeaking,
    isThinking,
    mood,
    ready,
    relationshipCue,
    scene.stageLockedUntil,
    scene.stageMode,
    scene.stagePriority,
    scene.stageReason,
    scene.stageSource,
  ]);

  useEffect(() => {
    if (!ready || !relationshipCue?.id || !modelMetaRef.current) {
      return;
    }

    if (latestCueIdRef.current === relationshipCue.id) {
      return;
    }

    const emitCue = (cue) => {
      latestCueIdRef.current = cue.id;
      pendingCueRef.current = null;
      clearCueCooldownTimer();
      setCooldownBadge('');

      const presentation = resolveFeedbackPresentation({
        cue,
        mood,
        relationshipStage,
        motions: modelMetaRef.current.motions,
        expressions: modelMetaRef.current.expressions,
      });
      const motionPlan = presentation?.motionPlan;
      if (presentation?.parameterPulse) {
        feedbackPulseRef.current = {
          ...presentation.parameterPulse,
          startedAt: performance.now(),
        };
      }
      if (motionPlan) {
        playMotion(motionPlan.group, motionPlan.index, motionPlan.priority);
        setScene((prev) => updateSceneState(prev, {
          motionGroup: motionPlan.group,
          motionIndex: motionPlan.index,
          motionPriority: motionPlan.priority,
        }));
      }

      const expressionId = presentation?.expressionId || '';
      if (expressionId) {
        setExpression(expressionId);
        setScene((prev) => updateSceneState(prev, { expressionId }));
      }

      setFeedbackBadge(presentation?.badge || null);
      addLog(
        `relationship cue: ${cue.label || cue.type} `
        + `level=${cue.level || 'medium'} salience=${Number(cue.salience || 0).toFixed(2)} `
        + `merged=${cue.mergedCount || 1}`,
      );

      clearFeedbackBadge();
      feedbackTimerRef.current = setTimeout(() => {
        setFeedbackBadge(null);
        feedbackTimerRef.current = null;
      }, cue.durationMs || 3600);

      cueCooldownUntilRef.current = Date.now() + getCueCooldownMs(cue.level);
      cueCooldownTimerRef.current = setTimeout(() => {
        cueCooldownTimerRef.current = null;
        const pendingCue = pendingCueRef.current;
        if (!pendingCue) {
          return;
        }
        emitCue(pendingCue);
      }, getCueCooldownMs(cue.level));
    };

    const now = Date.now();
    const cooldownRemaining = cueCooldownUntilRef.current - now;
    if (cooldownRemaining <= 0) {
      emitCue(relationshipCue);
      return;
    }

    pendingCueRef.current = mergeQueuedCue(pendingCueRef.current, relationshipCue);
    setCooldownBadge(`queued x${pendingCueRef.current.mergedCount || 1} ${Math.ceil(cooldownRemaining)}ms`);
    addLog(
      `cue queued: ${relationshipCue.label || relationshipCue.type} `
      + `(${Math.ceil(cooldownRemaining)}ms cooldown, merged=${pendingCueRef.current.mergedCount || 1})`,
    );

    if (!cueCooldownTimerRef.current) {
      cueCooldownTimerRef.current = setTimeout(() => {
        cueCooldownTimerRef.current = null;
        const pendingCue = pendingCueRef.current;
        if (!pendingCue) {
          setCooldownBadge('');
          return;
        }
        setCooldownBadge('');
        emitCue(pendingCue);
      }, Math.max(120, cooldownRemaining));
    }
  }, [ready, relationshipCue, relationshipStage, mood]);

  useEffect(() => {
    clearAutoRandomMotion();

    if (!ready || !scene.autoRandom || !modelMetaRef.current) {
      return undefined;
    }

    const period = Math.max(1000, Number(scene.autoInterval) || 10000);
    autoTimerRef.current = setInterval(() => {
      const motions = modelMetaRef.current?.motions || {};
      const groups = Object.keys(motions);
      if (groups.length === 0) {
        return;
      }

      const group = groups[Math.floor(Math.random() * groups.length)];
      const entries = motions[group] || [];
      const index = entries.length > 0 ? Math.floor(Math.random() * entries.length) : 0;
      playMotion(group, index, scene.motionPriority);
    }, period);

    addLog(`auto random motion enabled (${period}ms)`);
    return () => clearAutoRandomMotion();
  }, [ready, scene.autoRandom, scene.autoInterval, scene.motionPriority]);

  const currentMotionEntries = modelMetaRef.current?.motions?.[scene.motionGroup] || [];
  const catalogItems = modelCatalogState?.items?.length ? modelCatalogState.items : scene.catalog;

  const openStudioImportPicker = () => {
    filePickerRef.current?.click();
  };

  const handleStudioImport = async (event) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    await onImportStageModel?.(file);
    event.target.value = '';
  };

  return (
    <div className="live2d-shell" ref={hostRef}>
      {studioVisible && (
        <div className="live2d-toolbar">
          <div className="studio-tabs">
            {[
              ['view', t('studio.view', 'View')],
              ['motion', t('studio.motion', 'Motion')],
              ['expression', t('studio.expression', 'Expression')],
              ['runtime', t('studio.runtime', 'Runtime')],
              ['maintenance', t('studio.maintenance', 'Maintenance')],
            ].map(([value, label]) => (
              <button
                key={value}
                type="button"
                className={`studio-tab ${studioTab === value ? 'active' : ''}`}
                onClick={() => setStudioTab(value)}
              >
                {label}
              </button>
            ))}
          </div>

          {studioTab === 'view' ? (
            <div className="studio-grid">
              <label className="studio-field">
                <span>{t('studio.model', 'Model')}</span>
                <select
                  value={scene.modelUrl}
                  onChange={async (event) => {
                    const next = event.target.value;
                    setScene((prev) => updateSceneState(prev, { modelUrl: next }));
                    await loadModel(next, catalogItems);
                    onStageModelChangeRef.current?.(next);
                  }}
                >
                  {catalogItems.map((item) => (
                    <option key={item.url} value={item.url}>{item.label}</option>
                  ))}
                </select>
              </label>

              <label className="studio-field">
                <span>{t('studio.scale', 'Scale')}</span>
                <input
                  type="range"
                  min={MIN_STAGE_SCALE}
                  max={MAX_STAGE_SCALE}
                  step={0.01}
                  value={displayScaleMultiplier}
                  onChange={(event) => setScaleMultiplier(event.target.value)}
                />
              </label>

              <div className="studio-actions">
                <button type="button" onClick={resetScaleMultiplier}>
                  {t('studio.resetView', 'Reset view')}
                </button>
                <button type="button" onClick={onResetStageDefaults}>
                  {t('studio.resetDefaults', 'Reset defaults')}
                </button>
              </div>

              <div className="studio-summary">
                <div><strong>{scene.modelLabel}</strong></div>
                <div>{displayScaleMultiplier.toFixed(2)}x | {scene.modelImported ? t('studio.imported', 'Imported') : t('studio.bundled', 'Bundled')}</div>
              </div>
            </div>
          ) : null}

          {studioTab === 'motion' ? (
            <div className="studio-grid">
              <label className="studio-field">
                <span>{t('studio.motionGroup', 'Motion group')}</span>
                <select
                  value={scene.motionGroup}
                  onChange={(event) => setScene((prev) => updateSceneState(prev, { motionGroup: event.target.value, motionIndex: 0 }))}
                >
                  {scene.motionGroups.map((group) => (
                    <option key={group || '__default'} value={group}>
                      {group || t('studio.defaultMotionGroup', 'Default')}
                    </option>
                  ))}
                </select>
              </label>

              <label className="studio-field">
                <span>{t('studio.motionIndex', 'Motion index')}</span>
                <input
                  type="number"
                  min={0}
                  max={Math.max(0, currentMotionEntries.length - 1)}
                  value={scene.motionIndex}
                  onChange={(event) => setScene((prev) => updateSceneState(prev, { motionIndex: event.target.value }))}
                />
              </label>

              <div className="studio-actions">
                <button type="button" onClick={() => playMotion(scene.motionGroup, scene.motionIndex, scene.motionPriority)}>
                  {t('studio.play', 'Play')}
                </button>
              </div>
            </div>
          ) : null}

          {studioTab === 'expression' ? (
            <div className="studio-grid">
              <label className="studio-field">
                <span>{t('studio.expression', 'Expression')}</span>
                <select
                  value={scene.expressionId}
                  onChange={async (event) => {
                    const next = event.target.value;
                    setScene((prev) => updateSceneState(prev, { expressionId: next }));
                    if (!next) {
                      return;
                    }
                    await setExpression(next);
                  }}
                >
                  <option value="">{t('studio.expressionAuto', 'Auto')}</option>
                  {scene.expressions.map((item) => {
                    const id = item?.File?.split('/').pop()?.replace('.exp3.json', '') || item?.Name || 'exp';
                    return <option key={id} value={id}>{id}</option>;
                  })}
                </select>
              </label>
            </div>
          ) : null}

          {studioTab === 'runtime' ? (
            <div className="studio-grid">
              <label className="studio-toggle">
                <input
                  type="checkbox"
                  checked={scene.autoRandom}
                  onChange={(event) => setScene((prev) => updateSceneState(prev, { autoRandom: event.target.checked }))}
                />
                <span>{t('studio.auto', 'Auto random motion')}</span>
              </label>

              <label className="studio-field">
                <span>{t('studio.autoInterval', 'Auto interval')}</span>
                <input
                  type="number"
                  min={1000}
                  step={500}
                  value={scene.autoInterval}
                  onChange={(event) => setScene((prev) => updateSceneState(prev, { autoInterval: event.target.value }))}
                />
              </label>

              <label className="studio-field">
                <span>{t('studio.replayScenario', 'Replay scenario')}</span>
                <select value={replayScenario} onChange={(event) => setReplayScenario(event.target.value)}>
                  {REPLAY_OPTIONS.map((item) => (
                    <option key={item.value} value={item.value}>
                      {t(item.labelKey, item.fallback)}
                    </option>
                  ))}
                </select>
              </label>

              <div className="studio-actions">
                <button type="button" onClick={() => onRunReplay?.(replayScenario)} disabled={replayState.running || recordingState.active}>
                  {t('studio.replay', 'Replay')}
                </button>
                <button type="button" onClick={() => onStopReplay?.()} disabled={!replayState.running}>
                  {t('studio.stop', 'Stop')}
                </button>
                <button type="button" onClick={() => onStartRecording?.()} disabled={recordingState.active || replayState.running}>
                  {t('studio.record', 'Record')}
                </button>
                <button type="button" onClick={() => onStopRecording?.()} disabled={!recordingState.active}>
                  {t('studio.stopRec', 'Stop rec')}
                </button>
                <button type="button" onClick={() => onReplayRecording?.()} disabled={recordingState.active || replayState.running || !recordingState.hasRecording}>
                  {t('studio.replayRec', 'Replay rec')}
                </button>
              </div>
            </div>
          ) : null}

          {studioTab === 'maintenance' ? (
            <div className="studio-grid">
              <div className="studio-actions">
                <button type="button" onClick={openStudioImportPicker}>
                  {t('studio.importZip', 'Import model zip')}
                </button>
                <button type="button" onClick={onReloadModelCatalog}>
                  {t('studio.reloadCatalog', 'Reload catalog')}
                </button>
                <button type="button" onClick={onClearImportedModels}>
                  {t('studio.clearImported', 'Clear imported')}
                </button>
              </div>
              <div className="studio-summary">
                <div><strong>{t('studio.catalog', 'Catalog')}</strong></div>
                <div>{t('studio.totalModels', 'Total models')}: {modelCatalogState?.summary?.totalCount || catalogItems.length}</div>
                <div>{t('studio.importedModels', 'Imported models')}: {importedModelCount}</div>
                <div>{modelCatalogState?.busy ? t('studio.working', 'Working...') : status}</div>
              </div>
              <input
                ref={filePickerRef}
                type="file"
                accept=".zip"
                hidden
                onChange={handleStudioImport}
              />
            </div>
          ) : null}
        </div>
      )}

      <div className="live2d-stage-mount" ref={stageMountRef} />

    </div>
  );
};

export default Live2DViewer;
