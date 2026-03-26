import { createAzureSpeechProvider } from './azureSpeechProvider';
import { createAzureTranscriptionProvider } from './azureTranscriptionProvider';
import { createBrowserSpeechProvider } from './browserSpeechProvider';
import { createBrowserTranscriptionProvider } from './browserTranscriptionProvider';
import { createDoubaoSpeechProvider } from './doubaoSpeechProvider';
import { createDoubaoTranscriptionProvider } from './doubaoTranscriptionProvider';
import { createMiniMaxSpeechProvider } from './minimaxSpeechProvider';

export function createSpeechProviders(options = {}) {
  const providers = {
    azure_speech: createAzureSpeechProvider(options),
    browser_speech: createBrowserSpeechProvider(options),
    doubao_speech: createDoubaoSpeechProvider(options),
    minimax_speech: createMiniMaxSpeechProvider(options),
    ...(options.providers || {}),
  };
  return providers;
}

export function createTranscriptionProvider(options = {}) {
  if (options.provider && typeof options.provider.start === 'function') {
    return options.provider;
  }

  if (options.providerName === 'doubao_transcription') {
    return createDoubaoTranscriptionProvider(options);
  }

  if (options.providerName === 'azure_transcription') {
    return createAzureTranscriptionProvider(options);
  }

  if (options.providerName === 'browser_transcription' || !options.providerName) {
    return createBrowserTranscriptionProvider(options);
  }

  return createAzureTranscriptionProvider(options);
}
