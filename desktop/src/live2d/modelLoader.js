import {
  clearImportedLive2DModels,
  fetchLive2DAssetCatalog,
  getLive2DRegistrySummary,
  importLive2DModelZip,
  resetLive2DAssetRegistry,
} from './modelRegistry';

const DEFAULT_MODEL_URL = '/models/hiyori_free_zh/runtime/hiyori_free_t08.model3.json';
const CORE_SCRIPT_URL = '/libs/live2d/live2dcubismcore.min.js';
const PIXI_SCRIPT_URL = '/libs/live2d/pixi.min.js';
const PIXI_LIVE2D_SCRIPT_URL = '/libs/live2d/pixi-live2d-cubism4.min.js';
const MODEL_ANCHOR_X = 0.5;
const MODEL_ANCHOR_Y = 0.18;

const scriptLoaders = new Map();
let runtimeLoader = null;

export async function loadScriptOnce(src) {
  if (scriptLoaders.has(src)) {
    return scriptLoaders.get(src);
  }

  const existing = document.querySelector(`script[data-live2d-script="${src}"]`);
  if (existing?.dataset.loaded === 'true') {
    return Promise.resolve();
  }

  const loader = new Promise((resolve, reject) => {
    if (existing) {
      existing.addEventListener('load', () => resolve(), { once: true });
      existing.addEventListener('error', () => reject(new Error(`failed to load ${src}`)), { once: true });
      return;
    }

    const script = document.createElement('script');
    script.src = src;
    script.async = true;
    script.dataset.live2dScript = src;
    script.onload = () => {
      script.dataset.loaded = 'true';
      resolve();
    };
    script.onerror = () => reject(new Error(`failed to load ${src}`));
    document.head.appendChild(script);
  });

  const resilientLoader = loader.catch((error) => {
    scriptLoaders.delete(src);
    throw error;
  });

  scriptLoaders.set(src, resilientLoader);
  return resilientLoader;
}

export async function ensureLive2DClass() {
  if (!runtimeLoader) {
    runtimeLoader = (async () => {
      await loadScriptOnce(CORE_SCRIPT_URL);
      await loadScriptOnce(PIXI_SCRIPT_URL);
      await loadScriptOnce(PIXI_LIVE2D_SCRIPT_URL);

      const PIXI = window.PIXI;
      const Live2DModel = window.PIXI?.live2d?.Live2DModel;
      if (!PIXI?.Application || !Live2DModel) {
        throw new Error('Live2D runtime not available');
      }

      return {
        PIXI,
        Live2DModel,
      };
    })().catch((error) => {
      runtimeLoader = null;
      throw error;
    });
  }

  const runtime = await runtimeLoader;
  return runtime.Live2DModel;
}

export async function fetchModelCatalog() {
  const { items } = await fetchLive2DAssetCatalog();
  if (Array.isArray(items) && items.length > 0) {
    return items;
  }
  return [{ url: DEFAULT_MODEL_URL, label: 'hiyori_free_zh', readme: '/models/hiyori_free_zh/ReadMe.txt' }];
}

export async function fetchModelCatalogWithSummary() {
  const result = await fetchLive2DAssetCatalog();
  if (Array.isArray(result.items) && result.items.length > 0) {
    return result;
  }
  return {
    items: [{ url: DEFAULT_MODEL_URL, label: 'hiyori_free_zh', readme: '/models/hiyori_free_zh/ReadMe.txt' }],
    summary: {
      bundledCount: 1,
      importedCount: 0,
      totalCount: 1,
      lastImportedAt: '',
    },
  };
}

export {
  clearImportedLive2DModels,
  getLive2DRegistrySummary,
  importLive2DModelZip,
  resetLive2DAssetRegistry,
};

export async function loadModelMeta(url) {
  const response = await fetch(url, { cache: 'no-store' });
  if (!response.ok) {
    throw new Error(`failed to load model json: ${response.status}`);
  }

  const settings = await response.json();
  return {
    settings,
    motions: settings?.FileReferences?.Motions || {},
    expressions: settings?.FileReferences?.Expressions || [],
  };
}

export async function createPixiApplication(mount, host) {
  try {
    const width = Math.max(320, Math.round(host?.clientWidth || mount?.clientWidth || 960));
    const height = Math.max(480, Math.round(host?.clientHeight || mount?.clientHeight || 720));
    const app = new window.PIXI.Application({
      width,
      height,
      autoDensity: true,
      antialias: true,
      transparent: true,
      backgroundAlpha: 0,
    });
    app.view.className = 'live2d-canvas';
    if (mount) {
      mount.replaceChildren(app.view);
    } else if (host && app.view.parentElement !== host) {
      host.appendChild(app.view);
    }
    return app;
  } catch (error) {
    console.error('createPixiApplication failed', error, {
      hasPixi: Boolean(window.PIXI),
      hasApplication: Boolean(window.PIXI?.Application),
      mountTag: mount?.tagName,
      hostTag: host?.tagName,
    });
    throw error;
  }
}

export function fitModelToViewport({
  app,
  model,
  scaleMultiplier,
  scenePreset,
  stageOffsetX = 0,
  stageOffsetY = 0,
}) {
  if (!app || !model) {
    return 1;
  }

  const host = app.view?.parentElement;
  const nextWidth = Math.max(320, Math.round(host?.clientWidth || app.renderer.width || 960));
  const nextHeight = Math.max(480, Math.round(host?.clientHeight || app.renderer.height || 720));
  if (
    typeof app.renderer?.resize === 'function'
    && (app.renderer.width !== nextWidth || app.renderer.height !== nextHeight)
  ) {
    app.renderer.resize(nextWidth, nextHeight);
  }

  const width = app.renderer.width;
  const height = app.renderer.height;
  const scaleBias = scenePreset?.scaleBias || 1;
  const xRatio = scenePreset?.xRatio || 0.62;
  const anchorYRatio = scenePreset?.anchorYRatio || 0.24;

  const baseScale = Math.min(width / 1100, height / 900) * scaleBias;
  model.scale.set(baseScale * scaleMultiplier);
  model.x = (width * xRatio) + stageOffsetX;
  model.y = (height * anchorYRatio) + stageOffsetY;
  model.anchor.set(MODEL_ANCHOR_X, MODEL_ANCHOR_Y);
  return baseScale;
}

export function bindPointerDrag(canvas, getModel, handlers = {}) {
  const dragState = { current: null };
  const { onHit, onInteraction, onDragEnd } = handlers;

  const onPointerDown = (event) => {
    const model = getModel();
    if (!model) {
      return;
    }

    const rect = canvas.getBoundingClientRect();
    const point = {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
    };

    dragState.current = {
      startX: point.x,
      startY: point.y,
      originX: model.x,
      originY: model.y,
      hits: model.hitTest?.(point.x, point.y) || [],
      startedAt: performance.now(),
    };

    canvas.style.cursor = 'grabbing';
    const hits = dragState.current.hits;
    if (hits.length && onHit) {
      onHit(hits);
    }
  };

  const onPointerMove = (event) => {
    const model = getModel();
    if (!model || !dragState.current) {
      return;
    }

    const rect = canvas.getBoundingClientRect();
    const point = {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
    };

    model.x = dragState.current.originX + (point.x - dragState.current.startX);
    model.y = dragState.current.originY + (point.y - dragState.current.startY);
  };

  const onPointerUp = () => {
    if (dragState.current && onInteraction) {
      const model = getModel();
      const deltaX = (model?.x || dragState.current.originX) - dragState.current.originX;
      const deltaY = (model?.y || dragState.current.originY) - dragState.current.originY;
      const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
      const durationMs = Math.round(performance.now() - dragState.current.startedAt);
      const hits = dragState.current.hits || [];
      const primaryTarget = hits[0] || '';

      if (distance < 12) {
        onInteraction({
          interactionType: 'tap',
          target: primaryTarget,
          intensity: hits.length > 0 ? 0.65 : 0.4,
          durationMs,
          metadata: { hits, distance },
        });
      } else {
        onInteraction({
          interactionType: 'drag',
          target: primaryTarget,
          intensity: Math.min(1, distance / 180),
          durationMs,
          metadata: { hits, distance: Math.round(distance) },
        });
      }
    }

    if (dragState.current && onDragEnd) {
      const model = getModel();
      onDragEnd({
        x: model?.x ?? dragState.current.originX,
        y: model?.y ?? dragState.current.originY,
      });
    }

    dragState.current = null;
    canvas.style.cursor = 'grab';
  };

  canvas.addEventListener('pointerdown', onPointerDown);
  window.addEventListener('pointermove', onPointerMove);
  window.addEventListener('pointerup', onPointerUp);

  return () => {
    canvas.removeEventListener('pointerdown', onPointerDown);
    window.removeEventListener('pointermove', onPointerMove);
    window.removeEventListener('pointerup', onPointerUp);
  };
}
