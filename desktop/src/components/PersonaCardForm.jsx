import React from 'react';

const PersonaCardForm = ({
  value,
  onChange,
  onSave,
  saving = false,
  error = '',
  title = 'Persona card',
  subtitle = '',
  saveLabel = 'Save',
  showSaveButton = true,
  compact = false,
  t = (key, fallback) => fallback || key,
}) => {
  const handleFieldChange = (field, nextValue) => {
    onChange?.({
      ...value,
      [field]: nextValue,
    });
  };

  return (
    <div className={`persona-card-form ${compact ? 'compact' : ''}`}>
      <div className="persona-card-head">
        <div className="profile-section-title">{title}</div>
        {subtitle ? <div className="profile-section-subtitle">{subtitle}</div> : null}
      </div>

      <div className="profile-field-grid persona-card-grid">
        <label className="profile-field">
          <span>{t('personaModal.name', 'Name')}</span>
          <input
            type="text"
            maxLength={8}
            value={value?.displayName || ''}
            onChange={(event) => handleFieldChange('displayName', event.target.value)}
            placeholder={t('personaModal.namePlaceholder', 'Xiaoyi')}
          />
        </label>

        <label className="profile-field">
          <span>{t('personaModal.age', 'Age')}</span>
          <input
            type="number"
            min="0"
            max="999"
            value={value?.age ?? ''}
            onChange={(event) => handleFieldChange('age', event.target.value)}
            placeholder={t('personaModal.agePlaceholder', '22')}
          />
        </label>
      </div>

      <label className="profile-field">
        <span>{t('personaModal.occupation', 'Occupation')}</span>
        <input
          type="text"
          maxLength={16}
          value={value?.occupation || ''}
          onChange={(event) => handleFieldChange('occupation', event.target.value)}
          placeholder={t('personaModal.occupationPlaceholder', 'Companion, student, designer...')}
        />
      </label>

      {error ? <div className="persona-card-error">{error}</div> : null}

      {showSaveButton ? (
        <div className="persona-card-actions">
          <button
            type="button"
            className="profile-pill-button persona-card-save"
            onClick={onSave}
            disabled={saving}
          >
            {saving ? t('personaModal.saving', 'Saving...') : saveLabel}
          </button>
        </div>
      ) : null}
    </div>
  );
};

export default PersonaCardForm;
