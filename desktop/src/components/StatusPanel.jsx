import React from 'react';

const MOOD_LABELS = {
  calm: 'Calm',
  engaged: 'Engaged',
  softened: 'Softened',
  guarded: 'Guarded',
  playful: 'Playful',
  reflective: 'Reflective',
  heavy: 'Heavy',
  neutral: 'Stable',
};

const STAGE_LABELS = {
  init: 'Init',
  familiar: 'Familiar',
  bonding: 'Bonding',
  stable_bonding: 'Stable Bond',
  differentiated_companion: 'Companion',
};

function StatusItem({ icon, label, value }) {
  return (
    <div className="status-item">
      <span className="status-icon">{icon}</span>
      <span className="status-value">
        {label} {value}
      </span>
    </div>
  );
}

const StatusPanel = ({ profile }) => {
  if (!profile) {
    return (
      <div className="status-bar">
        <span style={{ color: '#94a3b8' }}>Loading status...</span>
      </div>
    );
  }

  const currentState = profile.current_state || {};
  const relationship = profile.relationship || {};
  const mood = currentState.mood || 'neutral';

  return (
    <div className="status-bar">
      <StatusItem icon="M" label="Mood" value={MOOD_LABELS[mood] || 'Stable'} />
      <StatusItem icon="E" label="Energy" value={currentState.energy || 0} />
      <StatusItem icon="C" label="Closeness" value={currentState.closeness || 0} />
      <StatusItem icon="S" label="Stage" value={STAGE_LABELS[relationship.stage] || 'Init'} />
      <StatusItem icon="T" label="Turns" value={profile.total_turns || 0} />
    </div>
  );
};

export default StatusPanel;
