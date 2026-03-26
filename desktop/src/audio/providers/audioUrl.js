export async function createPlayableAudioSource(audioDataUrl) {
  if (!audioDataUrl) {
    return {
      src: '',
      cleanup: () => {},
    };
  }

  if (!String(audioDataUrl).startsWith('data:')) {
    return {
      src: audioDataUrl,
      cleanup: () => {},
    };
  }

  const match = String(audioDataUrl).match(/^data:([^;,]+)?(;base64)?,(.*)$/);
  if (!match) {
    return {
      src: audioDataUrl,
      cleanup: () => {},
    };
  }

  const mimeType = match[1] || 'application/octet-stream';
  const isBase64 = Boolean(match[2]);
  const dataPart = match[3] || '';
  const binary = isBase64 ? atob(dataPart) : decodeURIComponent(dataPart);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }

  const blob = new Blob([bytes], { type: mimeType });
  const objectUrl = URL.createObjectURL(blob);
  return {
    src: objectUrl,
    cleanup: () => URL.revokeObjectURL(objectUrl),
  };
}
