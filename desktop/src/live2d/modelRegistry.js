import JSZip from 'jszip';

const MODEL_INDEX_URL = '/models/index.json';
const REGISTRY_MANIFEST_KEY = 'persona_engine_live2d_registry_v1';
const REGISTRY_DB_NAME = 'persona_engine_live2d_assets';
const REGISTRY_STORE_NAME = 'packages';

const runtimeCache = new Map();

function normalizePath(value = '') {
  return String(value || '')
    .replace(/\\/g, '/')
    .replace(/^\.\//, '')
    .replace(/^\/+/, '')
    .replace(/\/{2,}/g, '/');
}

function dirname(path) {
  const normalized = normalizePath(path);
  const index = normalized.lastIndexOf('/');
  return index === -1 ? '' : normalized.slice(0, index);
}

function joinPath(baseDir, relativePath) {
  const baseParts = normalizePath(baseDir).split('/').filter(Boolean);
  const relativeParts = normalizePath(relativePath).split('/').filter(Boolean);
  const stack = [...baseParts];

  relativeParts.forEach((part) => {
    if (part === '.') {
      return;
    }
    if (part === '..') {
      stack.pop();
      return;
    }
    stack.push(part);
  });

  return stack.join('/');
}

function inferMimeType(path) {
  const lower = normalizePath(path).toLowerCase();
  if (lower.endsWith('.json')) {
    return 'application/json';
  }
  if (lower.endsWith('.png')) {
    return 'image/png';
  }
  if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) {
    return 'image/jpeg';
  }
  if (lower.endsWith('.webp')) {
    return 'image/webp';
  }
  if (lower.endsWith('.wav')) {
    return 'audio/wav';
  }
  if (lower.endsWith('.mp3')) {
    return 'audio/mpeg';
  }
  if (lower.endsWith('.moc3')) {
    return 'application/octet-stream';
  }
  if (lower.endsWith('.txt') || lower.endsWith('.md')) {
    return 'text/plain;charset=utf-8';
  }
  return 'application/octet-stream';
}

function slugifyLabel(label = '') {
  return String(label || 'model')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9\u4e00-\u9fff]+/gi, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48) || 'model';
}

function buildImportedId(seed = '') {
  const base = slugifyLabel(seed);
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `imported-${base}-${crypto.randomUUID().slice(0, 8)}`;
  }
  return `imported-${base}-${Date.now().toString(36)}`;
}

function readManifest() {
  if (typeof window === 'undefined') {
    return [];
  }

  try {
    const raw = window.localStorage.getItem(REGISTRY_MANIFEST_KEY);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeManifest(entries) {
  if (typeof window === 'undefined') {
    return;
  }
  window.localStorage.setItem(REGISTRY_MANIFEST_KEY, JSON.stringify(entries));
}

function openRegistryDb() {
  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open(REGISTRY_DB_NAME, 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(REGISTRY_STORE_NAME)) {
        db.createObjectStore(REGISTRY_STORE_NAME, { keyPath: 'id' });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error('failed to open live2d registry db'));
  });
}

function withStore(mode, action) {
  return openRegistryDb().then((db) => new Promise((resolve, reject) => {
    const transaction = db.transaction(REGISTRY_STORE_NAME, mode);
    const store = transaction.objectStore(REGISTRY_STORE_NAME);
    let settled = false;

    const finish = (callback) => (value) => {
      if (settled) {
        return;
      }
      settled = true;
      callback(value);
      try {
        db.close();
      } catch {
        // noop
      }
    };

    transaction.oncomplete = () => {
      if (!settled) {
        finish(resolve)(undefined);
      }
    };
    transaction.onerror = () => finish(reject)(transaction.error || new Error('live2d registry transaction failed'));
    transaction.onabort = () => finish(reject)(transaction.error || new Error('live2d registry transaction aborted'));

    Promise.resolve(action(store, finish(resolve), finish(reject))).catch(finish(reject));
  }));
}

function getPackageRecord(id) {
  return withStore('readonly', (store, resolve, reject) => {
    const request = store.get(id);
    request.onsuccess = () => resolve(request.result || null);
    request.onerror = () => reject(request.error || new Error(`failed to read package ${id}`));
  });
}

function putPackageRecord(record) {
  return withStore('readwrite', (store, resolve, reject) => {
    const request = store.put(record);
    request.onsuccess = () => resolve(record);
    request.onerror = () => reject(request.error || new Error(`failed to save package ${record.id}`));
  });
}

function deletePackageRecord(id) {
  return withStore('readwrite', (store, resolve, reject) => {
    const request = store.delete(id);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error || new Error(`failed to delete package ${id}`));
  });
}

function clearPackageStore() {
  return withStore('readwrite', (store, resolve, reject) => {
    const request = store.clear();
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error || new Error('failed to clear live2d package store'));
  });
}

function revokeRuntimeCacheEntry(id) {
  const cached = runtimeCache.get(id);
  if (!cached) {
    return;
  }
  (cached.cleanupUrls || []).forEach((url) => {
    try {
      URL.revokeObjectURL(url);
    } catch {
      // noop
    }
  });
  runtimeCache.delete(id);
}

function revokeAllRuntimeCache() {
  [...runtimeCache.keys()].forEach((id) => revokeRuntimeCacheEntry(id));
}

async function fetchBundledCatalog() {
  try {
    const response = await fetch(MODEL_INDEX_URL, { cache: 'no-store' });
    if (!response.ok) {
      throw new Error(`status ${response.status}`);
    }
    const json = await response.json();
    const list = Array.isArray(json) ? json : json?.models;
    if (!Array.isArray(list) || list.length === 0) {
      return [];
    }
    return list
      .map((item) => {
        if (typeof item === 'string') {
          return {
            id: `bundled:${item}`,
            source: 'bundled',
            url: item,
            label: item.split('/').pop()?.replace('.model3.json', '') || item,
            readme: '',
            imported: false,
            metadata: {
              transport: 'public_models',
            },
          };
        }

        if (item && typeof item.url === 'string') {
          return {
            id: `bundled:${item.url}`,
            source: 'bundled',
            url: item.url,
            label: item.label || item.url.split('/').pop()?.replace('.model3.json', '') || item.url,
            readme: item.readme || '',
            imported: false,
            metadata: {
              transport: 'public_models',
              ...(item.metadata || {}),
            },
          };
        }

        return null;
      })
      .filter(Boolean);
  } catch {
    return [
      {
        id: 'bundled:/models/hiyori_free_zh/runtime/hiyori_free_t08.model3.json',
        source: 'bundled',
        url: '/models/hiyori_free_zh/runtime/hiyori_free_t08.model3.json',
        label: 'hiyori_free_zh',
        readme: '/models/hiyori_free_zh/ReadMe.txt',
        imported: false,
        metadata: {
          transport: 'public_models',
        },
      },
    ];
  }
}

function collectModelSummary(settings = {}) {
  const motions = settings?.FileReferences?.Motions || {};
  const expressions = settings?.FileReferences?.Expressions || [];
  return {
    motionGroupCount: Object.keys(motions).length,
    expressionCount: Array.isArray(expressions) ? expressions.length : 0,
  };
}

function rewriteModelFileReferences(settings, assetUrlMap, modelPath) {
  const cloned = JSON.parse(JSON.stringify(settings));
  const baseDir = dirname(modelPath);
  const rewriteRef = (ref) => {
    if (!ref || typeof ref !== 'string') {
      return ref;
    }
    const resolvedPath = joinPath(baseDir, ref);
    return assetUrlMap.get(resolvedPath) || ref;
  };

  const refs = cloned.FileReferences || {};
  if (refs.Moc) {
    refs.Moc = rewriteRef(refs.Moc);
  }
  if (Array.isArray(refs.Textures)) {
    refs.Textures = refs.Textures.map(rewriteRef);
  }
  if (refs.Physics) {
    refs.Physics = rewriteRef(refs.Physics);
  }
  if (refs.Pose) {
    refs.Pose = rewriteRef(refs.Pose);
  }
  if (refs.UserData) {
    refs.UserData = rewriteRef(refs.UserData);
  }
  if (refs.DisplayInfo) {
    refs.DisplayInfo = rewriteRef(refs.DisplayInfo);
  }
  if (Array.isArray(refs.Expressions)) {
    refs.Expressions = refs.Expressions.map((item) => ({
      ...item,
      File: rewriteRef(item?.File),
    }));
  }
  if (refs.Motions && typeof refs.Motions === 'object') {
    Object.keys(refs.Motions).forEach((group) => {
      refs.Motions[group] = (refs.Motions[group] || []).map((entry) => ({
        ...entry,
        File: rewriteRef(entry?.File),
        Sound: rewriteRef(entry?.Sound),
      }));
    });
  }

  cloned.FileReferences = refs;
  return cloned;
}

async function materializeImportedEntry(entry) {
  if (runtimeCache.has(entry.id)) {
    return runtimeCache.get(entry.id).item;
  }

  const record = await getPackageRecord(entry.id);
  if (!record?.files?.length) {
    return null;
  }

  const cleanupUrls = [];
  const assetUrlMap = new Map();
  record.files.forEach((asset) => {
    const blob = asset.blob instanceof Blob
      ? asset.blob
      : new Blob([asset.blob], { type: asset.mimeType || inferMimeType(asset.path) });
    const url = URL.createObjectURL(blob);
    cleanupUrls.push(url);
    assetUrlMap.set(normalizePath(asset.path), url);
  });

  const modelPath = normalizePath(entry.modelPath);
  const modelAsset = record.files.find((asset) => normalizePath(asset.path) === modelPath);
  if (!modelAsset?.blob) {
    cleanupUrls.forEach((url) => URL.revokeObjectURL(url));
    return null;
  }

  const modelText = await modelAsset.blob.text();
  const settings = JSON.parse(modelText);
  const rewrittenSettings = rewriteModelFileReferences(settings, assetUrlMap, modelPath);
  const runtimeModelBlob = new Blob([JSON.stringify(rewrittenSettings)], { type: 'application/json' });
  const runtimeModelUrl = URL.createObjectURL(runtimeModelBlob);
  cleanupUrls.push(runtimeModelUrl);

  let readmeUrl = '';
  if (entry.readmePath) {
    readmeUrl = assetUrlMap.get(normalizePath(entry.readmePath)) || '';
  }

  const item = {
    id: entry.id,
    source: 'imported',
    imported: true,
    label: entry.label,
    url: runtimeModelUrl,
    readme: readmeUrl,
    metadata: {
      transport: 'indexeddb_zip',
      importedAt: entry.importedAt,
      sourceFileName: entry.sourceFileName || '',
      ...collectModelSummary(settings),
    },
  };

  runtimeCache.set(entry.id, {
    cleanupUrls,
    item,
  });
  return item;
}

function pickPrimaryModelPath(paths) {
  const candidates = paths
    .map(normalizePath)
    .filter((path) => path.toLowerCase().endsWith('.model3.json'))
    .sort((left, right) => {
      const depthDiff = left.split('/').length - right.split('/').length;
      if (depthDiff !== 0) {
        return depthDiff;
      }
      return left.length - right.length;
    });
  return candidates[0] || '';
}

function pickReadmePath(paths) {
  return paths
    .map(normalizePath)
    .find((path) => /(^|\/)readme(\.[a-z0-9]+)?$/i.test(path)) || '';
}

async function buildPackageRecordFromZip(file) {
  const zip = await JSZip.loadAsync(file);
  const assets = [];
  const paths = [];

  // eslint-disable-next-line no-restricted-syntax
  for (const [rawPath, zipEntry] of Object.entries(zip.files)) {
    if (zipEntry.dir) {
      continue;
    }
    const path = normalizePath(rawPath);
    const buffer = await zipEntry.async('arraybuffer');
    const blob = new Blob([buffer], { type: inferMimeType(path) });
    assets.push({
      path,
      mimeType: inferMimeType(path),
      blob,
    });
    paths.push(path);
  }

  const modelPath = pickPrimaryModelPath(paths);
  if (!modelPath) {
    throw new Error('No .model3.json file found in this package.');
  }

  const readmePath = pickReadmePath(paths);
  const label = file.name.replace(/\.zip$/i, '')
    || modelPath.split('/').pop()?.replace('.model3.json', '')
    || 'imported_model';
  const id = buildImportedId(label);

  return {
    id,
    label,
    modelPath,
    readmePath,
    sourceFileName: file.name,
    importedAt: new Date().toISOString(),
    files: assets,
  };
}

export async function fetchLive2DAssetCatalog() {
  const bundled = await fetchBundledCatalog();
  const manifest = readManifest();
  const imported = [];
  const nextManifest = [];

  // eslint-disable-next-line no-restricted-syntax
  for (const entry of manifest) {
    const item = await materializeImportedEntry(entry);
    if (!item) {
      revokeRuntimeCacheEntry(entry.id);
      // eslint-disable-next-line no-await-in-loop
      await deletePackageRecord(entry.id).catch(() => {});
      continue;
    }
    nextManifest.push(entry);
    imported.push(item);
  }

  if (nextManifest.length !== manifest.length) {
    writeManifest(nextManifest);
  }

  const items = [...bundled, ...imported];
  return {
    items,
    summary: {
      bundledCount: bundled.length,
      importedCount: imported.length,
      totalCount: items.length,
      lastImportedAt: nextManifest[nextManifest.length - 1]?.importedAt || '',
    },
  };
}

export async function importLive2DModelZip(file) {
  const packageRecord = await buildPackageRecordFromZip(file);
  await putPackageRecord(packageRecord);

  const manifest = readManifest();
  const nextEntry = {
    id: packageRecord.id,
    label: packageRecord.label,
    modelPath: packageRecord.modelPath,
    readmePath: packageRecord.readmePath,
    sourceFileName: packageRecord.sourceFileName,
    importedAt: packageRecord.importedAt,
  };
  writeManifest([...manifest, nextEntry]);
  revokeRuntimeCacheEntry(packageRecord.id);
  return nextEntry;
}

export async function clearImportedLive2DModels() {
  writeManifest([]);
  revokeAllRuntimeCache();
  await clearPackageStore();
  return {
    bundledCount: 0,
    importedCount: 0,
    totalCount: 0,
    lastImportedAt: '',
  };
}

export async function resetLive2DAssetRegistry() {
  return clearImportedLive2DModels();
}

export function getLive2DRegistrySummary() {
  const manifest = readManifest();
  return {
    bundledCount: 0,
    importedCount: manifest.length,
    totalCount: manifest.length,
    lastImportedAt: manifest[manifest.length - 1]?.importedAt || '',
  };
}

