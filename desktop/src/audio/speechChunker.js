const HARD_BREAK_RE = /([.!?。！？\n]+)/;

export function chunkSpeechText(text, options = {}) {
  const softLimit = Number(options.softLimit || 72);
  const hardLimit = Number(options.hardLimit || 120);
  const source = String(text || '').trim();
  if (!source) {
    return [];
  }

  const parts = source
    .split(HARD_BREAK_RE)
    .map((item) => item.trim())
    .filter(Boolean);

  const chunks = [];
  let buffer = '';

  const flush = () => {
    const value = buffer.trim();
    if (value) {
      chunks.push(value);
    }
    buffer = '';
  };

  parts.forEach((part) => {
    const next = buffer ? `${buffer} ${part}` : part;
    if (next.length <= softLimit) {
      buffer = next;
      return;
    }

    if (buffer) {
      flush();
    }

    if (part.length <= hardLimit) {
      buffer = part;
      return;
    }

    let rest = part;
    while (rest.length > hardLimit) {
      chunks.push(rest.slice(0, hardLimit).trim());
      rest = rest.slice(hardLimit).trim();
    }
    buffer = rest;
  });

  flush();
  return chunks;
}
