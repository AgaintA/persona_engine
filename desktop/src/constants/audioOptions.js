export const VOICE_PRESETS = [
  { value: 'zh-CN-XiaoxiaoMultilingualNeural', label: 'Azure Xiaoxiao' },
  { value: 'zh-CN-XiaoyiNeural', label: 'Azure Xiaoyi' },
  { value: 'zh-CN-YunxiNeural', label: 'Azure Yunxi' },
  { value: 'zh-CN-YunjianNeural', label: 'Azure Yunjian' },
  { value: 'zh-CN-XiaomoNeural', label: 'Azure Xiaomo' },
  { value: 'zh-CN-XiaochenNeural', label: 'Azure Xiaochen' },
  { value: 'zh-CN-XiaohanNeural', label: 'Azure Xiaohan' },
  { value: 'zh-CN-XiaoruiNeural', label: 'Azure Xiaorui' },
  { value: 'zh-CN-YunyangNeural', label: 'Azure Yunyang' },
  { value: 'zh-CN-liaoning-XiaobeiNeural', label: 'Azure Xiaobei' },
];

export const SPEECH_PROVIDER_OPTIONS = [
  { value: 'auto', label: 'Auto' },
  { value: 'browser_speech', label: 'Browser' },
  { value: 'azure_speech', label: 'Azure' },
  { value: 'minimax_speech', label: 'MiniMax' },
  { value: 'doubao_speech', label: 'Doubao' },
];

export const VOICE_MODE_OPTIONS = [
  { value: 'manual', label: 'Manual' },
  { value: 'single_turn', label: 'Single turn' },
  { value: 'continuous', label: 'Continuous' },
];

export const TRANSCRIPTION_PROVIDER_ORDER = [
  'azure_transcription',
  'doubao_transcription',
  'browser_transcription',
];

export const SPEECH_PROVIDER_ORDER = [
  'azure_speech',
  'minimax_speech',
  'doubao_speech',
  'browser_speech',
];

export function getProviderDisplayName(providerKey) {
  const labels = {
    browser_speech: 'Browser speech',
    azure_speech: 'Azure speech',
    minimax_speech: 'MiniMax speech',
    doubao_speech: 'Doubao speech',
    browser_transcription: 'Browser transcription',
    azure_transcription: 'Azure transcription',
    doubao_transcription: 'Doubao transcription',
  };
  return labels[providerKey] || providerKey;
}
