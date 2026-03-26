const REST_VISeme = {
  label: 'rest',
  openness: 0.02,
  form: 0,
};

const VISEME_SPECS = {
  rest: REST_VISeme,
  wide: { label: 'wide', openness: 0.96, form: 0.18 },
  round: { label: 'round', openness: 0.74, form: -0.34 },
  narrow: { label: 'narrow', openness: 0.42, form: 0.48 },
  mid: { label: 'mid', openness: 0.58, form: 0.08 },
  close: { label: 'close', openness: 0.18, form: -0.08 },
};

const PUNCTUATION_RE = /[\s,.!?;:，。！？、；：“”"'‘’()（）\[\]{}<>《》]/;
const WIDE_RE = /[aAäÄàáâãåæAEOeo]/;
const ROUND_RE = /[oOôöòóõuUüùúûwW]/;
const NARROW_RE = /[iIíìîïyYjJqQxX]/;
const CLOSE_RE = /[bmpfBMPFVv]/;

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function hashCodePoint(symbol) {
  const codePoint = symbol.codePointAt(0) || 0;
  return codePoint % 7;
}

function classifySymbol(symbol) {
  if (!symbol || PUNCTUATION_RE.test(symbol)) {
    return VISEME_SPECS.rest;
  }

  if (WIDE_RE.test(symbol)) {
    return VISEME_SPECS.wide;
  }

  if (ROUND_RE.test(symbol)) {
    return VISEME_SPECS.round;
  }

  if (NARROW_RE.test(symbol)) {
    return VISEME_SPECS.narrow;
  }

  if (CLOSE_RE.test(symbol)) {
    return VISEME_SPECS.close;
  }

  const bucket = hashCodePoint(symbol);
  if (bucket <= 1) {
    return VISEME_SPECS.wide;
  }
  if (bucket <= 3) {
    return VISEME_SPECS.mid;
  }
  if (bucket <= 4) {
    return VISEME_SPECS.round;
  }
  if (bucket === 5) {
    return VISEME_SPECS.narrow;
  }
  return VISEME_SPECS.close;
}

function blendSpec(left, right, alpha) {
  return {
    label: alpha >= 0.5 ? right.label : left.label,
    openness: (left.openness * (1 - alpha)) + (right.openness * alpha),
    form: (left.form * (1 - alpha)) + (right.form * alpha),
  };
}

function getSymbolWeight(symbol) {
  if (!symbol) {
    return 0.4;
  }
  if (PUNCTUATION_RE.test(symbol)) {
    return 0.38;
  }
  if (/[a-zA-Z]/.test(symbol)) {
    return 0.92;
  }
  if (/\d/.test(symbol)) {
    return 0.82;
  }
  return 1;
}

export function buildSpeechVisemeTimeline({ text = '', durationMs = 0 }) {
  const symbols = Array.from(String(text || ''));
  if (!symbols.length || durationMs <= 0) {
    return [];
  }

  const weights = symbols.map((symbol) => getSymbolWeight(symbol));
  const totalWeight = weights.reduce((sum, value) => sum + value, 0) || 1;
  let cursorMs = 0;

  return symbols.map((symbol, index) => {
    const frameDurationMs = Math.max(36, (weights[index] / totalWeight) * durationMs);
    const startMs = cursorMs;
    const endMs = index === (symbols.length - 1)
      ? durationMs
      : Math.min(durationMs, cursorMs + frameDurationMs);
    cursorMs = endMs;
    const spec = classifySymbol(symbol);

    return {
      index,
      symbol,
      spec,
      startMs,
      endMs,
    };
  });
}

function normalizeTimeValue(value, fallbackDurationMs) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return null;
  }
  if (numeric <= 0) {
    return 0;
  }
  if (fallbackDurationMs && numeric <= 60) {
    return numeric * 1000;
  }
  return numeric;
}

function flattenMarkerCandidates(extraInfo) {
  if (!extraInfo) {
    return [];
  }

  const queue = [extraInfo];
  const collected = [];

  while (queue.length) {
    const current = queue.shift();
    if (!current) {
      continue;
    }

    if (typeof current === 'string') {
      try {
        queue.push(JSON.parse(current));
      } catch {
        // ignore
      }
      continue;
    }

    if (Array.isArray(current)) {
      current.forEach((item) => queue.push(item));
      continue;
    }

    if (typeof current === 'object') {
      const keys = ['subtitles', 'subtitle', 'subtitle_list', 'segments', 'segment_list', 'sentences', 'words', 'word_timestamps', 'utterances'];
      keys.forEach((key) => {
        if (current[key]) {
          queue.push(current[key]);
        }
      });

      const hasText = typeof current.text === 'string' || typeof current.word === 'string' || typeof current.value === 'string';
      const hasTime = ['start', 'start_time', 'startTime', 'begin_time', 'from', 'offset'].some((key) => current[key] != null)
        && ['end', 'end_time', 'endTime', 'stop', 'to'].some((key) => current[key] != null);
      if (hasText && hasTime) {
        collected.push(current);
      }
    }
  }

  return collected;
}

export function extractProviderSpeechMarkers({ extraInfo = {}, durationMs = 0 }) {
  const candidates = flattenMarkerCandidates(extraInfo);
  if (!candidates.length) {
    return [];
  }

  return candidates
    .map((item, index) => {
      const text = String(item.text || item.word || item.value || '').trim();
      const startMs = normalizeTimeValue(
        item.start_time ?? item.startTime ?? item.start ?? item.begin_time ?? item.from ?? item.offset,
        durationMs,
      );
      const endMs = normalizeTimeValue(
        item.end_time ?? item.endTime ?? item.end ?? item.stop ?? item.to,
        durationMs,
      );
      if (!text || startMs == null || endMs == null || endMs <= startMs) {
        return null;
      }
      return {
        index,
        symbol: text,
        spec: classifySymbol(text[0]),
        startMs,
        endMs,
      };
    })
    .filter(Boolean)
    .sort((left, right) => left.startMs - right.startMs);
}

export function resolveSpeechVisemeFrame({ timeline = [], elapsedMs = 0, durationMs = 0, energy = 0 }) {
  if (!timeline.length) {
    return {
      ...REST_VISeme,
      index: 0,
      symbol: '',
      nextSymbol: '',
      transition: 0,
    };
  }

  const boundedElapsedMs = clamp(Number(elapsedMs || 0), 0, durationMs || timeline[timeline.length - 1].endMs || 0);
  const currentIndex = timeline.findIndex((frame) => boundedElapsedMs >= frame.startMs && boundedElapsedMs <= frame.endMs);
  const frame = timeline[currentIndex >= 0 ? currentIndex : timeline.length - 1];
  const nextFrame = timeline[Math.min(timeline.length - 1, frame.index + 1)] || frame;
  const localDuration = Math.max(1, frame.endMs - frame.startMs);
  const transition = clamp((boundedElapsedMs - frame.startMs) / localDuration, 0, 1);
  const blended = blendSpec(frame.spec, nextFrame.spec, transition);
  const energyBias = clamp(Number(energy || 0), 0, 1);

  return {
    ...blended,
    openness: clamp((blended.openness * 0.78) + (energyBias * 0.22), 0, 1),
    index: frame.index,
    symbol: frame.symbol,
    nextSymbol: nextFrame.symbol || '',
    transition,
  };
}

export function estimateSpeechViseme({ text = '', progress = 0, energy = 0 }) {
  const normalized = Array.from(String(text || ''));
  if (!normalized.length) {
    return {
      ...REST_VISeme,
      index: 0,
      symbol: '',
      nextSymbol: '',
      transition: 0,
    };
  }

  const boundedProgress = clamp(Number(progress || 0), 0, 0.9999);
  const rawIndex = boundedProgress * normalized.length;
  const index = Math.min(normalized.length - 1, Math.floor(rawIndex));
  const transition = clamp(rawIndex - index, 0, 1);
  const symbol = normalized[index] || '';
  const nextSymbol = normalized[Math.min(normalized.length - 1, index + 1)] || '';
  const currentSpec = classifySymbol(symbol);
  const nextSpec = classifySymbol(nextSymbol);
  const blended = blendSpec(currentSpec, nextSpec, transition);
  const energyBias = clamp(Number(energy || 0), 0, 1);

  return {
    ...blended,
    openness: clamp((blended.openness * 0.78) + (energyBias * 0.22), 0, 1),
    index,
    symbol,
    nextSymbol,
    transition,
  };
}
