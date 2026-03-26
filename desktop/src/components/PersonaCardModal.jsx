import React, { useEffect, useMemo, useState } from 'react';
import { SPEECH_PROVIDER_OPTIONS, VOICE_PRESETS } from '../constants/audioOptions';
import PersonaCardForm from './PersonaCardForm';

const ONBOARDING_STEPS = ['identity', 'voice_stage', 'ready'];

function ProviderBadge({ provider, active = false }) {
  const configured = provider?.configured;
  return (
    <div className={`provider-badge-card ${active ? 'active' : ''} ${configured ? 'configured' : 'unconfigured'}`}>
      <div className="provider-badge-head">
        <strong>{provider?.display_name || provider?.provider || 'Provider'}</strong>
        <span>{configured ? 'Ready' : 'Not ready'}</span>
      </div>
      <div className="provider-badge-meta">
        {(provider?.capabilities || []).slice(0, 3).join(' · ') || 'No extra capabilities'}
      </div>
    </div>
  );
}

const PersonaCardModal = ({
  open,
  value,
  audioState,
  stageState,
  modelCatalogState,
  onChange,
  onChangeSpeechProvider,
  onChangeSpeechRate,
  onChangeVoiceName,
  onPreviewVoice,
  onChangeStageModel,
  onSave,
  onClose,
  saving = false,
  error = '',
  t = (key, fallback) => fallback || key,
}) => {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    if (open) {
      setStepIndex(0);
    }
  }, [open]);

  const activeStep = ONBOARDING_STEPS[stepIndex];
  const availableModels = modelCatalogState?.items || [];
  const selectedModel = availableModels.find((item) => item.url === stageState?.modelUrl) || availableModels[0] || null;
  const providerEntries = useMemo(() => {
    const items = Object.entries(audioState?.providerStatus || {});
    return items
      .filter(([, provider]) => provider?.category === 'speech')
      .map(([providerKey, provider]) => ({
        providerKey,
        ...provider,
      }));
  }, [audioState?.providerStatus]);

  const canMoveNext = activeStep !== 'identity'
    || Boolean(String(value?.displayName || '').trim());

  if (!open) {
    return null;
  }

  return (
    <div className="persona-modal-backdrop">
      <div className="persona-modal persona-modal-wide">
        <div className="persona-modal-copy">
          <div className="persona-modal-eyebrow">{t('personaModal.eyebrow', 'First launch')}</div>
          <h2>{t('personaModal.title', 'Persona card')}</h2>
          <p>
            {activeStep === 'identity'
              ? t('personaModal.description', 'Only stable identity facts such as name, age, and occupation are configured here. They do not rewrite the persona core. You can edit them later in Setting.')
              : activeStep === 'voice_stage'
                ? t('personaModal.voiceStageDescription', 'Pick a voice route and a default stage model. These are presentation settings, not personality settings.')
                : t('personaModal.readyDescription', 'Review the stable identity and presentation defaults, then start talking to the companion.')}
          </p>
        </div>

        <div className="persona-steps">
          {ONBOARDING_STEPS.map((step, index) => (
            <button
              key={step}
              type="button"
              className={`persona-step ${index === stepIndex ? 'active' : ''} ${index < stepIndex ? 'done' : ''}`}
              onClick={() => setStepIndex(index)}
              disabled={saving}
            >
              <span>{index + 1}</span>
              <strong>
                {step === 'identity'
                  ? t('personaModal.stepIdentity', 'Identity')
                  : step === 'voice_stage'
                    ? t('personaModal.stepVoiceStage', 'Voice & stage')
                    : t('personaModal.stepReady', 'Ready')}
              </strong>
            </button>
          ))}
        </div>

        {activeStep === 'identity' ? (
          <PersonaCardForm
            value={value}
            onChange={onChange}
            saving={saving}
            error={error}
            title={t('personaModal.basicIdentity', 'Basic identity')}
            subtitle={t('personaModal.keepFactsOnly', 'Keep it to non-personality facts.')}
            showSaveButton={false}
            t={t}
          />
        ) : null}

        {activeStep === 'voice_stage' ? (
          <div className="persona-onboarding-grid">
            <section className="persona-onboarding-card">
              <div className="persona-onboarding-title">{t('personaModal.voiceTitle', 'Voice')}</div>
              <div className="persona-onboarding-subtitle">{t('personaModal.voiceSubtitle', 'Choose the speech provider, default voice, and playback pace.')}</div>

              <label className="profile-field">
                <span>{t('settings.voice.speechProvider', 'Speech provider')}</span>
                <select
                  value={audioState?.preferredProvider || 'auto'}
                  onChange={(event) => onChangeSpeechProvider?.(event.target.value)}
                >
                  {SPEECH_PROVIDER_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>

              <label className="profile-field">
                <span>{t('settings.voice.voiceName', 'Voice name')}</span>
                <div className="profile-inline-field">
                  <select
                    value={audioState?.voiceName || VOICE_PRESETS[0].value}
                    onChange={(event) => onChangeVoiceName?.(event.target.value)}
                  >
                    {VOICE_PRESETS.map((voice) => (
                      <option key={voice.value} value={voice.value}>{voice.label}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="profile-inline-button"
                    onClick={onPreviewVoice}
                    disabled={!audioState?.enabled}
                  >
                    {t('settings.voice.preview', 'Preview')}
                  </button>
                </div>
              </label>

              <label className="profile-slider">
                <span>{t('settings.voice.speechRate', 'Speech rate')}</span>
                <input
                  type="range"
                  min="0.1"
                  max="1.15"
                  step="0.01"
                  value={audioState?.speechRate || 0.72}
                  onChange={(event) => onChangeSpeechRate?.(Number(event.target.value))}
                />
                <strong>{Number(audioState?.speechRate || 0.72).toFixed(2)}x</strong>
              </label>

              <div className="provider-badge-grid">
                {providerEntries.map((provider) => (
                  <ProviderBadge
                    key={provider.providerKey}
                    provider={provider}
                    active={(audioState?.preferredProvider === 'auto'
                      ? provider.providerKey === audioState?.defaultProvider
                      : provider.providerKey === audioState?.preferredProvider)}
                  />
                ))}
              </div>
            </section>

            <section className="persona-onboarding-card">
              <div className="persona-onboarding-title">{t('personaModal.stageTitle', 'Stage')}</div>
              <div className="persona-onboarding-subtitle">{t('personaModal.stageSubtitle', 'Pick the default Live2D model and startup scale.')}</div>

              <label className="profile-field">
                <span>{t('personaModal.stageModel', 'Default model')}</span>
                <select
                  value={stageState?.modelUrl || ''}
                  onChange={(event) => onChangeStageModel?.(event.target.value)}
                  disabled={modelCatalogState?.loading || availableModels.length === 0}
                >
                  {availableModels.map((item) => (
                    <option key={item.url} value={item.url}>{item.label}</option>
                  ))}
                </select>
              </label>

              <div className="persona-summary-card">
                <div className="persona-summary-row">
                  <span>{t('personaModal.modelStatus', 'Model catalog')}</span>
                  <strong>
                    {modelCatalogState?.loading
                      ? t('personaModal.loadingModels', 'Loading...')
                      : modelCatalogState?.error
                        ? t('personaModal.modelCatalogFallback', 'Fallback catalog')
                        : t('personaModal.modelsReady', 'Ready')}
                  </strong>
                </div>
                <div className="persona-summary-row">
                  <span>{t('settings.stage.avatarScale', 'Avatar scale')}</span>
                  <strong>{Number(stageState?.scaleMultiplier || 0.5).toFixed(2)}x</strong>
                </div>
                <div className="persona-summary-note">
                  {selectedModel?.label
                    ? `${t('personaModal.selectedModel', 'Selected model')}: ${selectedModel.label}`
                    : t('personaModal.noModelYet', 'A model will be assigned once the catalog is ready.')}
                </div>
              </div>
            </section>
          </div>
        ) : null}

        {activeStep === 'ready' ? (
          <div className="persona-onboarding-grid persona-onboarding-grid-summary">
            <section className="persona-onboarding-card persona-summary-card">
              <div className="persona-onboarding-title">{t('personaModal.summaryIdentity', 'Identity summary')}</div>
              <div className="persona-summary-row">
                <span>{t('personaModal.name', 'Name')}</span>
                <strong>{String(value?.displayName || '').trim() || '小一'}</strong>
              </div>
              <div className="persona-summary-row">
                <span>{t('personaModal.age', 'Age')}</span>
                <strong>{value?.age || '—'}</strong>
              </div>
              <div className="persona-summary-row">
                <span>{t('personaModal.occupation', 'Occupation')}</span>
                <strong>{value?.occupation || '—'}</strong>
              </div>
            </section>

            <section className="persona-onboarding-card persona-summary-card">
              <div className="persona-onboarding-title">{t('personaModal.summaryPresentation', 'Presentation summary')}</div>
              <div className="persona-summary-row">
                <span>{t('settings.voice.speechProvider', 'Speech provider')}</span>
                <strong>{audioState?.preferredProvider === 'auto' ? 'Auto' : audioState?.preferredProvider || 'Auto'}</strong>
              </div>
              <div className="persona-summary-row">
                <span>{t('settings.voice.voiceName', 'Voice name')}</span>
                <strong>{VOICE_PRESETS.find((voice) => voice.value === audioState?.voiceName)?.label || audioState?.voiceName || '—'}</strong>
              </div>
              <div className="persona-summary-row">
                <span>{t('personaModal.stageModel', 'Default model')}</span>
                <strong>{selectedModel?.label || '—'}</strong>
              </div>
              <div className="persona-summary-row">
                <span>{t('settings.stage.avatarScale', 'Avatar scale')}</span>
                <strong>{Number(stageState?.scaleMultiplier || 0.5).toFixed(2)}x</strong>
              </div>
            </section>
          </div>
        ) : null}

        {error ? <div className="persona-card-error">{error}</div> : null}

        <div className="persona-modal-actions">
          <button
            type="button"
            className="persona-modal-later"
            onClick={onClose}
            disabled={saving}
          >
            {t('personaModal.later', 'Later')}
          </button>

          <div className="persona-modal-nav">
            {stepIndex > 0 ? (
              <button
                type="button"
                className="profile-pill-button secondary"
                onClick={() => setStepIndex((prev) => Math.max(0, prev - 1))}
                disabled={saving}
              >
                {t('personaModal.back', 'Back')}
              </button>
            ) : null}

            {stepIndex < (ONBOARDING_STEPS.length - 1) ? (
              <button
                type="button"
                className="profile-pill-button persona-card-save"
                onClick={() => setStepIndex((prev) => Math.min(ONBOARDING_STEPS.length - 1, prev + 1))}
                disabled={!canMoveNext || saving}
              >
                {t('personaModal.next', 'Next')}
              </button>
            ) : (
              <button
                type="button"
                className="profile-pill-button persona-card-save"
                onClick={onSave}
                disabled={saving}
              >
                {saving ? t('personaModal.saving', 'Saving...') : t('personaModal.saveProfile', 'Save profile')}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PersonaCardModal;
