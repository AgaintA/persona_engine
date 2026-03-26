import React, { useEffect, useRef, useState } from 'react';
import PersonaCardForm from './PersonaCardForm';
import {
  getProviderDisplayName,
  SPEECH_PROVIDER_OPTIONS,
  TRANSCRIPTION_PROVIDER_ORDER,
  VOICE_MODE_OPTIONS,
  VOICE_PRESETS,
} from '../constants/audioOptions';
import { LANGUAGE_OPTIONS } from '../i18n';

const CATEGORY_LABELS = {
  relationship_consistent_shaping: 'Relation-consistent shaping',
  transient_influence: 'Transient influence',
  unknown_ambiguous: 'Unknown / ambiguous',
};

const EVENT_LABELS = {
  ritual_formation: 'Ritual formation',
  co_creation_milestone: 'Co-creation milestone',
  repair: 'Repair',
  affirmation_of_identity: 'Affirmation of identity',
  deep_disclosure: 'Deep disclosure',
  conflict: 'Conflict',
  persona_reflection: 'Persona reflection',
};

const formatList = (items) => {
  if (!Array.isArray(items) || items.length === 0) {
    return 'none';
  }
  return items.join(', ');
};

const formatConfidence = (value) => {
  if (typeof value !== 'number') {
    return '--';
  }
  return `${Math.round(value * 100)}%`;
};

const formatEffects = (effects) => {
  if (!effects || typeof effects !== 'object') {
    return 'none';
  }

  const parts = Object.entries(effects)
    .filter(([, value]) => value !== 0 && value !== '' && value != null)
    .map(([key, value]) => `${key}:${value}`);

  return parts.length > 0 ? parts.join(' | ') : 'none';
};

const formatTimestamp = (timestamp) => {
  if (!timestamp) {
    return '--';
  }

  return new Date(timestamp).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
};

const formatPercent = (value) => {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return '--';
  }
  return `${Math.round(value)}%`;
};

const buildMemoryLabel = (memory) => {
  if (!memory) {
    return 'none';
  }
  return memory.summary || memory.detail || memory.memory_id || 'unnamed_memory';
};

const formatRegressionDelta = (scenario) => {
  if (!scenario?.initial_profile || !scenario?.final_profile) {
    return 'none';
  }

  const initial = scenario.initial_profile.relationship || {};
  const final = scenario.final_profile.relationship || {};
  return [
    `intimacy ${initial.intimacy ?? '--'} -> ${final.intimacy ?? '--'}`,
    `safety ${initial.safety ?? '--'} -> ${final.safety ?? '--'}`,
    `shared_worldness ${initial.shared_worldness ?? '--'} -> ${final.shared_worldness ?? '--'}`,
  ].join(' | ');
};

const formatRecordingComparison = (baseline, current) => {
  if (!baseline || !current) {
    return 'no comparison baseline';
  }

  const baseRel = baseline.final_profile?.relationship || {};
  const currRel = current.final_profile?.relationship || {};
  return [
    `intimacy ${baseRel.intimacy ?? '--'} -> ${currRel.intimacy ?? '--'}`,
    `safety ${baseRel.safety ?? '--'} -> ${currRel.safety ?? '--'}`,
    `shared_worldness ${baseRel.shared_worldness ?? '--'} -> ${currRel.shared_worldness ?? '--'}`,
  ].join(' | ');
};

const formatScalarDiff = (entry) => {
  if (!entry) {
    return 'none';
  }
  return `${entry.before} -> ${entry.after}`;
};

const collectTopDiffs = (sectionDiff, limit = 4) => (
  Object.entries(sectionDiff || {})
    .slice(0, limit)
    .map(([key, value]) => `${key}: ${formatScalarDiff(value)}`)
    .join(' | ')
);

const MetricCard = ({ label, value, hint }) => (
  <div className="profile-metric-card">
    <div className="profile-metric-label">{label}</div>
    <div className="profile-metric-value">{value}</div>
    <div className="profile-metric-hint">{hint}</div>
  </div>
);

const ProfileSection = ({ title, subtitle, children }) => (
  <section className="profile-section">
    <div className="profile-section-head">
      <div className="profile-section-title">{title}</div>
      {subtitle ? <div className="profile-section-subtitle">{subtitle}</div> : null}
    </div>
    {children}
  </section>
);

const SettingsCard = ({ title, subtitle, children }) => (
  <div className="settings-card">
    <div className="settings-card-head">
      <div className="settings-card-title">{title}</div>
      {subtitle ? <div className="settings-card-subtitle">{subtitle}</div> : null}
    </div>
    {children}
  </div>
);

const ProviderStatusCard = ({ providerKey, provider, active = false }) => (
  <div className={`provider-status-card ${active ? 'active' : ''} ${provider?.configured ? 'configured' : 'unconfigured'}`}>
    <div className="provider-status-top">
      <strong>{provider?.display_name || getProviderDisplayName(providerKey)}</strong>
      <span>{provider?.configured ? 'Ready' : 'Unavailable'}</span>
    </div>
    <div className="provider-status-meta">
      {(provider?.transport || 'unknown').replaceAll('_', ' ')}
    </div>
    <div className="provider-capabilities">
      {(provider?.capabilities || []).slice(0, 4).map((capability) => (
        <span key={`${providerKey}-${capability}`}>{capability}</span>
      ))}
    </div>
  </div>
);

const DEVELOPER_DEFAULT_OPEN = false;

const DebugPanel = ({ debugInfo, debugEnabled, t = (key, fallback) => fallback || key }) => {
  if (!debugEnabled) {
    return (
      <div className="debug-panel debug-panel-muted">
        <div className="debug-panel-title">{t('debug.disabled', 'Debug panel disabled')}</div>
      </div>
    );
  }

  if (!debugInfo) {
    return (
      <div className="debug-panel debug-panel-muted">
        <div className="debug-panel-title">{t('debug.waiting', 'Waiting for debug data')}</div>
      </div>
    );
  }

  const interpretation = debugInfo.persona_update_interpretation || {};
  const decision = debugInfo.persona_write_decision || {};
  const driftStrengths = debugInfo.drift_strengths || {};
  const embodied = debugInfo.embodied_interaction || null;
  const embodiedHistory = debugInfo.embodied_interaction_history || [];
  const ritualEvidence = debugInfo.ritual_evidence || {};
  const ritualEvents = (debugInfo.events || []).filter((event) => event.event_type === 'ritual_formation');
  const latestRitualEvent = ritualEvents[ritualEvents.length - 1] || null;
  const selectedRelationshipMemories = (debugInfo.selected_memories || []).filter(
    (memory) => memory.type === 'relationship_memory',
  );
  const newRelationshipMemories = (debugInfo.new_memories || []).filter(
    (memory) => memory.type === 'relationship_memory',
  );
  const latestRelationshipMemory = newRelationshipMemories[0] || selectedRelationshipMemories[0] || null;

  const topDrifts = Object.entries(driftStrengths)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3);
  const turnDiff = debugInfo.turn_profile_diff || {};
  const interpretationTrace = interpretation.classification_trace || [];
  const decisionTrace = decision.decision_trace || [];

  return (
    <div className="debug-panel">
      <div className="debug-panel-grid debug-panel-grid-wide">
        <div className="debug-card">
          <div className="debug-label">Interpretation</div>
          <div className="debug-value">
            {CATEGORY_LABELS[interpretation.category] || interpretation.category || 'none'}
          </div>
          <div className="debug-meta">Confidence {formatConfidence(interpretation.confidence)}</div>
        </div>

        <div className="debug-card">
          <div className="debug-label">Trait write</div>
          <div className={`debug-value ${decision.allow_trait_update ? 'allow' : 'block'}`}>
            {decision.allow_trait_update ? 'allow' : 'block'}
          </div>
          <div className="debug-meta">Blocked {formatList(decision.blocked_traits)}</div>
        </div>

        <div className="debug-card">
          <div className="debug-label">Relationship write</div>
          <div className={`debug-value ${decision.allow_relationship_update ? 'allow' : 'block'}`}>
            {decision.allow_relationship_update ? 'allow' : 'block'}
          </div>
          <div className="debug-meta">Blocked {formatList(decision.blocked_relationship_fields)}</div>
        </div>

        <div className="debug-card">
          <div className="debug-label">Embodied interaction</div>
          <div className="debug-value">
            {embodied ? `${embodied.interactionType}:${embodied.target || 'none'}` : 'none'}
          </div>
          <div className="debug-meta">
            {embodied
              ? `Intensity ${Number(embodied.intensity || 0).toFixed(2)} | ${embodied.durationMs || 0}ms`
              : 'Waiting for interaction'}
          </div>
        </div>

        <div className="debug-card">
          <div className="debug-label">Ritual evidence</div>
          <div className={`debug-value ${ritualEvidence.label ? 'allow' : ''}`}>
            {ritualEvidence.label || 'none'}
          </div>
          <div className="debug-meta">
            {ritualEvidence.strength
              ? `Strength ${Number(ritualEvidence.strength).toFixed(2)} | Count ${ritualEvidence.count || 0}`
              : 'No stable ritual detected yet'}
          </div>
        </div>

        <div className="debug-card">
          <div className="debug-label">Relationship event</div>
          <div className={`debug-value ${latestRitualEvent ? 'allow' : ''}`}>
            {latestRitualEvent
              ? (EVENT_LABELS[latestRitualEvent.event_type] || latestRitualEvent.event_type)
              : 'none'}
          </div>
          <div className="debug-meta">
            {latestRitualEvent
              ? `Salience ${Number(latestRitualEvent.salience || 0).toFixed(2)} | ${latestRitualEvent.title || 'ritual_formation'}`
              : 'No ritual event has been emitted yet'}
          </div>
        </div>
      </div>

      <div className="debug-detail-row">
        <span className="debug-detail-label">Evidence</span>
        <span className="debug-detail-value">{formatList(interpretation.evidence)}</span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Decision</span>
        <span className="debug-detail-value">{decision.rationale || 'none'}</span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Interp trace</span>
        <span className="debug-detail-value">
          {interpretationTrace.length > 0 ? interpretationTrace.join(' | ') : 'none'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Gate trace</span>
        <span className="debug-detail-value">
          {decisionTrace.length > 0 ? decisionTrace.join(' | ') : 'none'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Drift</span>
        <span className="debug-detail-value">
          {topDrifts.length > 0
            ? topDrifts.map(([name, value]) => `${name}:${value.toFixed(2)}`).join(' | ')
            : 'none'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Effects</span>
        <span className="debug-detail-value">
          {embodied ? formatEffects(embodied.appliedEffects) : 'no embodied interaction yet'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Interaction log</span>
        <span className="debug-detail-value">
          {embodiedHistory.length > 0
            ? embodiedHistory
              .slice(0, 4)
              .map((item) => `${formatTimestamp(item.timestamp)} ${item.interactionType}:${item.target || 'none'}`)
              .join(' | ')
            : 'none'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Ritual timeline</span>
        <span className="debug-detail-value">
          {ritualEvents.length > 0
            ? ritualEvents
              .slice(-3)
              .reverse()
              .map((event) => {
                const title = event.title || EVENT_LABELS[event.event_type] || event.event_type;
                return `${formatTimestamp(event.created_at)} ${title}`;
              })
              .join(' | ')
            : 'no ritual_formation event yet'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Latest event</span>
        <span className="debug-detail-value">{latestRitualEvent?.summary || 'none'}</span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Retrieved memory</span>
        <span className="debug-detail-value">
          {selectedRelationshipMemories.length > 0
            ? selectedRelationshipMemories.slice(0, 3).map((memory) => buildMemoryLabel(memory)).join(' | ')
            : 'no relationship memory retrieved this turn'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">New memory</span>
        <span className="debug-detail-value">
          {newRelationshipMemories.length > 0
            ? newRelationshipMemories.slice(0, 3).map((memory) => buildMemoryLabel(memory)).join(' | ')
            : 'no new relationship memory this turn'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Memory timeline</span>
        <span className="debug-detail-value">
          {newRelationshipMemories.length > 0
            ? newRelationshipMemories
              .slice(0, 3)
              .map((memory) => `${formatTimestamp(memory.created_at || memory.last_used_at)} ${buildMemoryLabel(memory)}`)
              .join(' | ')
            : latestRelationshipMemory
              ? `${formatTimestamp(latestRelationshipMemory.last_used_at || latestRelationshipMemory.created_at)} ${buildMemoryLabel(latestRelationshipMemory)}`
              : 'no relationship memory timeline yet'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Turn diff</span>
        <span className="debug-detail-value">
          {collectTopDiffs(turnDiff.relationship)
          || collectTopDiffs(turnDiff.current_state)
          || collectTopDiffs(turnDiff.traits)
          || 'no visible profile change this turn'}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">Rel before/after</span>
        <span className="debug-detail-value">{collectTopDiffs(turnDiff.relationship) || 'relationship unchanged'}</span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">State before/after</span>
        <span className="debug-detail-value">{collectTopDiffs(turnDiff.current_state) || 'state unchanged'}</span>
      </div>
    </div>
  );
};

const RegressionScenarioCard = ({ scenario, t = (key, fallback) => fallback || key }) => (
  <div className="regression-scenario">
    <div className="regression-scenario-head">
      <div className="regression-scenario-title">{scenario.title || scenario.scenario_id}</div>
      <div className={`debug-value ${scenario.passed ? 'allow' : 'block'}`}>
        {scenario.passed ? t('debug.pass', 'PASS') : t('debug.fail', 'FAIL')}
      </div>
    </div>
    <div className="debug-meta">
      {scenario.step_count} steps | {formatRegressionDelta(scenario)}
    </div>
    <div className="regression-checks">
      {(scenario.checks || []).map((check) => (
        <div key={`${scenario.scenario_id}-${check.name}`} className="regression-check">
          <span className={`regression-check-badge ${check.passed ? 'pass' : 'fail'}`}>
            {check.passed ? t('debug.ok', 'OK') : t('debug.no', 'NO')}
          </span>
          <span>{check.name}</span>
          <span className="regression-check-detail">{check.detail}</span>
        </div>
      ))}
    </div>
  </div>
);

const RegressionPanel = ({
  regressionState,
  recordingState,
  onRunRegression,
  onRunRecordedRegression,
  onExportRecording,
  onImportRecording,
  onSaveRecordingBaseline,
  connected,
  t = (key, fallback) => fallback || key,
}) => {
  const suiteResult = regressionState?.result || null;
  const suiteScenarios = suiteResult?.results || [];
  const recordingResult = regressionState?.recordingResult || null;
  const recordingBaseline = regressionState?.recordingBaseline || null;
  const fileInputRef = useRef(null);

  return (
    <div className="debug-panel regression-panel">
      <div className="regression-header">
        <div>
          <div className="debug-panel-title">{t('debug.regression', 'Regression')}</div>
          <div className="regression-caption">{t('debug.standardSuite', 'Standard suite plus recorded-session evaluation')}</div>
        </div>
        <div className="regression-actions">
          <button
            type="button"
            className="debug-toggle"
            onClick={onRunRegression}
            disabled={!connected || regressionState?.running}
          >
            {regressionState?.running ? t('debug.runningSuite', 'Running suite...') : t('debug.runSuite', 'Run suite')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={onRunRecordedRegression}
            disabled={!connected || regressionState?.recordingRunning || !recordingState?.hasRecording}
          >
            {regressionState?.recordingRunning ? t('debug.evaluatingRecording', 'Evaluating recording...') : t('debug.evalRecording', 'Eval recording')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={onExportRecording}
            disabled={!recordingState?.hasRecording}
          >
            {t('debug.exportRec', 'Export rec')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={() => fileInputRef.current?.click()}
          >
            {t('debug.importRec', 'Import rec')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={onSaveRecordingBaseline}
            disabled={!recordingResult}
          >
            {t('debug.saveBaseline', 'Save baseline')}
          </button>
        </div>
      </div>
      <input
        ref={fileInputRef}
        type="file"
        accept="application/json"
        style={{ display: 'none' }}
        onChange={(event) => {
          const file = event.target.files?.[0];
          onImportRecording?.(file);
          event.target.value = '';
        }}
      />

      {regressionState?.error ? <div className="regression-error">{regressionState.error}</div> : null}
      {regressionState?.recordingError ? <div className="regression-error">{regressionState.recordingError}</div> : null}

      <div className="debug-panel-grid">
        <div className="debug-card">
          <div className="debug-label">{t('debug.recordingSteps', 'Recording steps')}</div>
          <div className="debug-value">{recordingState?.stepCount || 0}</div>
          <div className="debug-meta">
            {recordingState?.active
              ? t('debug.recordingProgress', 'Recording in progress')
              : recordingState?.hasRecording
                ? `${recordingState.label || 'recording'}${recordingState.importedFrom ? ` | imported ${recordingState.importedFrom}` : ''}`
                : t('debug.noRecording', 'No recording yet')}
          </div>
        </div>

        <div className="debug-card">
          <div className="debug-label">{t('debug.suiteStatus', 'Suite status')}</div>
          <div className={`debug-value ${suiteResult?.all_passed ? 'allow' : suiteResult ? 'block' : ''}`}>
            {suiteResult ? `${suiteResult.passed_scenarios}/${suiteResult.total_scenarios}` : '--'}
          </div>
          <div className="debug-meta">
            {suiteResult ? `Fetched ${formatTimestamp(suiteResult.fetchedAt)}` : 'Run the standard suite to populate this view'}
          </div>
        </div>

        <div className="debug-card">
          <div className="debug-label">{t('debug.recordingEval', 'Recording eval')}</div>
          <div className={`debug-value ${recordingResult?.passed ? 'allow' : recordingResult ? 'block' : ''}`}>
            {recordingResult ? (recordingResult.passed ? 'PASS' : 'FAIL') : '--'}
          </div>
          <div className="debug-meta">
            {recordingResult ? `Fetched ${formatTimestamp(recordingResult.fetchedAt)}` : 'Evaluate a recorded clip to compare it with the suite'}
          </div>
        </div>

        <div className="debug-card">
          <div className="debug-label">{t('debug.compare', 'Compare')}</div>
          <div className={`debug-value ${recordingBaseline && recordingResult ? 'allow' : ''}`}>
            {recordingBaseline && recordingResult ? 'ready' : '--'}
          </div>
          <div className="debug-meta">
            {recordingBaseline ? `Baseline ${formatTimestamp(recordingBaseline.savedAt)}` : 'Save a recording evaluation as baseline'}
          </div>
        </div>
      </div>

      {suiteResult ? (
        <>
          <div className="regression-section-title">{t('debug.standardSuiteTitle', 'Standard suite')}</div>
          <div className="regression-scenarios">
            {suiteScenarios.map((scenario) => (
              <RegressionScenarioCard key={scenario.scenario_id} scenario={scenario} t={t} />
            ))}
          </div>
        </>
      ) : null}

      {recordingResult ? (
        <>
          <div className="regression-section-title">{t('debug.recordedEvalTitle', 'Recorded clip evaluation')}</div>
          <div className="regression-scenarios">
            <RegressionScenarioCard scenario={recordingResult} t={t} />
          </div>
        </>
      ) : null}

      {recordingBaseline && recordingResult ? (
        <>
          <div className="regression-section-title">{t('debug.recordingComparisonTitle', 'Recording comparison')}</div>
          <div className="regression-scenarios">
            <div className="regression-scenario">
              <div className="regression-scenario-head">
                <div className="regression-scenario-title">{t('debug.baselineVsCurrent', 'Baseline vs current')}</div>
                <div className={`debug-value ${recordingResult.passed ? 'allow' : 'block'}`}>
                  {recordingResult.passed ? t('debug.currentPass', 'CURRENT PASS') : t('debug.currentFail', 'CURRENT FAIL')}
                </div>
              </div>
              <div className="debug-meta">{formatRecordingComparison(recordingBaseline, recordingResult)}</div>
              <div className="debug-detail-row">
                <span className="debug-detail-label">Baseline</span>
                <span className="debug-detail-value">
                  {recordingBaseline.title || recordingBaseline.scenario_id} | {formatTimestamp(recordingBaseline.savedAt)}
                </span>
              </div>
              <div className="debug-detail-row">
                <span className="debug-detail-label">Current</span>
                <span className="debug-detail-value">
                  {recordingResult.title || recordingResult.scenario_id} | {formatTimestamp(recordingResult.fetchedAt)}
                </span>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
};

const LongitudinalPanel = ({
  longitudinalState,
  onRefreshLongitudinal,
  connected,
  t = (key, fallback) => fallback || key,
}) => {
  const report = longitudinalState?.report || null;
  const metrics = report?.metrics || {};
  const summary = report?.summary || {};
  const checks = report?.checks || [];
  const timeline = report?.timeline || [];

  return (
    <div className="debug-panel regression-panel">
      <div className="regression-header">
        <div>
          <div className="debug-panel-title">{t('debug.longitudinal', 'Longitudinal')}</div>
          <div className="regression-caption">{t('debug.longitudinalCaption', 'Track whether continuity survives across time, not just across one turn.')}</div>
        </div>
        <div className="regression-actions">
          <button
            type="button"
            className="debug-toggle"
            onClick={onRefreshLongitudinal}
            disabled={!connected || longitudinalState?.loading}
          >
            {longitudinalState?.loading ? t('debug.refreshingReport', 'Refreshing...') : t('debug.refreshReport', 'Refresh report')}
          </button>
        </div>
      </div>

      {longitudinalState?.error ? <div className="regression-error">{longitudinalState.error}</div> : null}

      <div className="debug-panel-grid">
        <MetricCard
          label={t('debug.identity', 'Identity')}
          value={formatPercent(metrics.identity_consistency)}
          hint={t('debug.identityHint', 'Name and stable self-reference consistency')}
        />
        <MetricCard
          label={t('debug.preference', 'Preference')}
          value={formatPercent(metrics.preference_stability)}
          hint={t('debug.preferenceHint', 'How gently soft preferences move over time')}
        />
        <MetricCard
          label={t('debug.boundary', 'Boundary')}
          value={formatPercent(metrics.boundary_integrity)}
          hint={t('debug.boundaryHint', 'Whether ambiguous pressure still gets blocked')}
        />
        <MetricCard
          label={t('debug.initiative', 'Initiative')}
          value={formatPercent(metrics.initiative_presence)}
          hint={t('debug.initiativeHint', 'How often tiny spontaneous expression appears')}
        />
        <MetricCard
          label={t('debug.memory', 'Memory')}
          value={formatPercent(metrics.memory_recall)}
          hint={t('debug.memoryHint', 'How often relational memory comes back into play')}
        />
      </div>

      <div className="debug-detail-row">
        <span className="debug-detail-label">{t('debug.observed', 'Observed')}</span>
        <span className="debug-detail-value">
          {report
            ? `${report.total_logged_turns} logged turns | ${report.observed_days}/${report.target_window_days} target days | fetched ${formatTimestamp(report.fetchedAt)}`
            : t('debug.noLongitudinal', 'No longitudinal data yet')}
        </span>
      </div>
      <div className="debug-detail-row">
        <span className="debug-detail-label">{t('debug.latest', 'Latest')}</span>
        <span className="debug-detail-value">
          {report
            ? `${summary.display_name || '--'} | ${t('debug.stage', 'stage')} ${summary.relationship_stage || '--'} | ${t('debug.mood', 'mood')} ${summary.mood || '--'} | ${t('debug.spontaneous', 'spontaneous')} ${summary.latest_spontaneous_mode || 'none'}`
            : t('debug.noSummary', 'No summary yet')}
        </span>
      </div>

      {checks.length > 0 ? (
        <>
          <div className="regression-section-title">{t('debug.windowChecks', 'Window checks')}</div>
          <div className="regression-scenarios">
            <div className="regression-scenario">
              <div className="regression-checks">
                {checks.map((check) => (
                  <div key={check.name} className="regression-check">
                    <span className={`regression-check-badge ${check.passed ? 'pass' : 'fail'}`}>
                      {check.passed ? t('debug.ok', 'OK') : t('debug.no', 'NO')}
                    </span>
                    <span>{check.name}</span>
                    <span className="regression-check-detail">{check.detail}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      ) : null}

      {timeline.length > 0 ? (
        <>
          <div className="regression-section-title">{t('debug.timeline', 'Timeline')}</div>
          <div className="longitudinal-timeline">
            {timeline.slice().reverse().map((entry, index) => (
              <div key={`${entry.timestamp || index}-${entry.kind || 'entry'}`} className="longitudinal-entry">
                <div className="longitudinal-entry-head">
                  <span className="longitudinal-entry-kind">{entry.kind}</span>
                  <span className="longitudinal-entry-time">{formatTimestamp(entry.timestamp)}</span>
                </div>
                <div className="longitudinal-entry-text">
                  {entry.message || entry.response_text || `${entry.interaction?.interaction_type || 'interaction'}:${entry.interaction?.target || 'none'}`}
                </div>
                <div className="longitudinal-entry-meta">
                  {t('debug.stage', 'stage')} {(entry.profile?.relationship?.stage || '--')}
                  {' '}| {t('debug.mood', 'mood')} {(entry.profile?.current_state?.mood || '--')}
                  {' '}| {t('debug.spontaneous', 'spontaneous')} {(entry.behavior_policy?.spontaneous_mode || 'none')}
                  {' '}| {t('debug.yearning', 'yearn')} {(entry.behavior_policy?.yearning_thread || 'none')}
                </div>
                <div className="longitudinal-entry-meta">
                  {t('debug.events', 'events')} {formatList(entry.events)}
                  {' '}| {t('debug.memories', 'memories')} {formatList(entry.selected_memories)}
                </div>
              </div>
            ))}
          </div>
        </>
      ) : null}
    </div>
  );
};

const AudioPlaygroundPanel = ({
  audioState,
  transcriptionState,
  audioPlayground,
  onChangeAudioPlaygroundText,
  onRunAudioPlaygroundPreview,
  onClearAudioCompareRows,
  onChangeTranscriptionDevice,
  onRefreshAudioDevices,
  onChangeVadStartThreshold,
  onChangeVadStopThreshold,
  onChangeMinSpeechMs,
  onChangeMaxCaptureMs,
  onToggleTranscription,
  connected,
  t = (key, fallback) => fallback || key,
}) => {
  const speechProviders = Object.entries(audioState?.providerStatus || {})
    .filter(([, provider]) => provider?.category === 'speech')
    .sort((a, b) => Number(Boolean(b[1]?.configured)) - Number(Boolean(a[1]?.configured)));
  const activeTranscriptionProvider = transcriptionState?.sessionProvider
    || transcriptionState?.lastProvider
    || 'azure_transcription';

  return (
    <div className="debug-panel regression-panel">
      <div className="regression-header">
        <div>
          <div className="debug-panel-title">{t('audio.playground.title', 'Audio playground')}</div>
          <div className="regression-caption">{t('audio.playground.subtitle', 'Probe TTS latency, microphone input, VAD thresholds, and provider fallback behavior.')}</div>
        </div>
        <div className="regression-actions">
          <button
            type="button"
            className="debug-toggle"
            onClick={() => onRunAudioPlaygroundPreview?.()}
            disabled={!audioState?.enabled}
          >
            {t('audio.playground.previewCurrent', 'Preview current')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={onToggleTranscription}
            disabled={!connected || !transcriptionState?.enabled || !transcriptionState?.supported}
          >
            {transcriptionState?.listening
              ? t('audio.playground.stopStt', 'Stop STT')
              : t('audio.playground.startStt', 'Start STT')}
          </button>
          <button
            type="button"
            className="debug-toggle"
            onClick={onClearAudioCompareRows}
            disabled={!audioPlayground?.compareRows?.length}
          >
            {t('audio.playground.clearRuns', 'Clear runs')}
          </button>
        </div>
      </div>

      <div className="debug-panel-grid">
        <MetricCard
          label={t('audio.playground.ttsLatency', 'TTS latency')}
          value={audioState?.lastLatencyMs ? `${audioState.lastLatencyMs}ms` : '--'}
          hint={t('audio.playground.ttsLatencyHint', 'Time from request dispatch to first playback frame')}
        />
        <MetricCard
          label={t('audio.playground.sttLatency', 'STT latency')}
          value={transcriptionState?.lastLatencyMs ? `${transcriptionState.lastLatencyMs}ms` : '--'}
          hint={t('audio.playground.sttLatencyHint', 'Time from capture start to final transcript')}
        />
        <MetricCard
          label={t('audio.playground.inputLevel', 'Input level')}
          value={Number(transcriptionState?.inputLevel || 0).toFixed(3)}
          hint={t('audio.playground.inputLevelHint', { value: Number(transcriptionState?.inputPeak || 0).toFixed(3) })}
        />
        <MetricCard
          label={t('audio.playground.sttProvider', 'STT provider')}
          value={getProviderDisplayName(activeTranscriptionProvider)}
          hint={transcriptionState?.speechDetected ? t('audio.playground.speechDetected', 'Speech detected') : t('audio.playground.waitingInput', 'Waiting for input')}
        />
      </div>

      <div className="settings-card-grid">
        <SettingsCard
          title={t('audio.playground.ttsTestTitle', 'TTS test')}
          subtitle={t('audio.playground.ttsTestSubtitle', 'Preview the current text through any configured speech provider and compare first-audio latency.')}
        >
          <label className="profile-field">
            <span>{t('audio.playground.testText', 'Test text')}</span>
            <textarea
              className="audio-playground-textarea"
              value={audioPlayground?.ttsText || ''}
              onChange={(event) => onChangeAudioPlaygroundText?.(event.target.value)}
              rows={3}
            />
          </label>
          <div className="provider-action-grid">
            {speechProviders.map(([providerKey, provider]) => (
              <button
                key={`preview-${providerKey}`}
                type="button"
                className="profile-pill-button"
                onClick={() => onRunAudioPlaygroundPreview?.(providerKey)}
                disabled={!provider?.configured}
              >
                {t('audio.playground.testProvider', { provider: provider?.display_name || getProviderDisplayName(providerKey) })}
              </button>
            ))}
          </div>
          <div className="provider-compare-list">
            {(audioPlayground?.compareRows || []).length > 0 ? (
              audioPlayground.compareRows.map((row) => (
                <div key={row.id} className={`provider-compare-row status-${row.status || 'idle'}`}>
                  <div className="provider-compare-head">
                    <strong>{getProviderDisplayName(row.resolvedProvider || row.requestedProvider || '')}</strong>
                    <span>{row.status || 'idle'}</span>
                  </div>
                  <div className="provider-compare-meta">
                    {t('audio.playground.latencyMeta', {
                      latency: row.latencyMs || 0,
                      transport: row.transport || '--',
                    })}
                  </div>
                  <div className="provider-compare-text">{row.text || '--'}</div>
                  {row.error ? <div className="provider-compare-error">{row.error}</div> : null}
                </div>
              ))
            ) : (
              <div className="profile-note">{t('audio.playground.noRuns', 'No preview runs yet. Trigger a provider test to collect latency samples.')}</div>
            )}
          </div>
        </SettingsCard>

        <SettingsCard
          title={t('audio.playground.sttTestTitle', 'STT test')}
          subtitle={t('audio.playground.sttTestSubtitle', 'Check microphone device, live input energy, silence commit, and the final transcript path.')}
        >
          <div className="profile-field-grid">
            <label className="profile-field">
              <span>{t('audio.playground.inputDevice', 'Input device')}</span>
              <div className="profile-inline-field">
                <select
                  value={transcriptionState?.deviceId || ''}
                  onChange={(event) => onChangeTranscriptionDevice?.(event.target.value)}
                  disabled={transcriptionState?.devicesLoading}
                >
                  {(transcriptionState?.devices || []).map((device) => (
                    <option key={device.deviceId || device.label} value={device.deviceId}>
                      {device.label}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="profile-inline-button"
                  onClick={onRefreshAudioDevices}
                  disabled={transcriptionState?.devicesLoading}
                >
                  {t('audio.playground.refreshDevices', 'Refresh')}
                </button>
              </div>
            </label>

            <div className="profile-field">
              <span>{t('audio.playground.liveMeter', 'Live meter')}</span>
              <div className="audio-level-meter">
                <div
                  className={`audio-level-fill ${transcriptionState?.speechDetected ? 'speaking' : ''}`}
                  style={{ width: `${Math.min(100, Math.max(4, Number(transcriptionState?.inputPeak || 0) * 680))}%` }}
                />
              </div>
            </div>
          </div>

          <div className="profile-slider-group">
            <label className="profile-slider">
              <span>{t('audio.playground.vadStart', 'VAD start')}</span>
              <input
                type="range"
                min="0.001"
                max="0.08"
                step="0.001"
                value={transcriptionState?.vadStartThreshold || 0.015}
                onChange={(event) => onChangeVadStartThreshold?.(Number(event.target.value))}
              />
              <strong>{Number(transcriptionState?.vadStartThreshold || 0.015).toFixed(3)}</strong>
            </label>
            <label className="profile-slider">
              <span>{t('audio.playground.vadStop', 'VAD stop')}</span>
              <input
                type="range"
                min="0.001"
                max="0.08"
                step="0.001"
                value={transcriptionState?.vadStopThreshold || 0.008}
                onChange={(event) => onChangeVadStopThreshold?.(Number(event.target.value))}
              />
              <strong>{Number(transcriptionState?.vadStopThreshold || 0.008).toFixed(3)}</strong>
            </label>
            <label className="profile-slider">
              <span>{t('audio.playground.minSpeech', 'Min speech')}</span>
              <input
                type="range"
                min="80"
                max="2000"
                step="20"
                value={transcriptionState?.minSpeechMs || 280}
                onChange={(event) => onChangeMinSpeechMs?.(Number(event.target.value))}
              />
              <strong>{transcriptionState?.minSpeechMs || 280}ms</strong>
            </label>
            <label className="profile-slider">
              <span>{t('audio.playground.maxCapture', 'Max capture')}</span>
              <input
                type="range"
                min="3000"
                max="45000"
                step="500"
                value={transcriptionState?.maxCaptureMs || 15000}
                onChange={(event) => onChangeMaxCaptureMs?.(Number(event.target.value))}
              />
              <strong>{transcriptionState?.maxCaptureMs || 15000}ms</strong>
            </label>
          </div>

          <div className="debug-detail-row">
            <span className="debug-detail-label">{t('audio.playground.lastTranscript', 'Last transcript')}</span>
            <span className="debug-detail-value">{audioPlayground?.sttCapturedText || transcriptionState?.finalText || '--'}</span>
          </div>
          <div className="debug-detail-row">
            <span className="debug-detail-label">{t('audio.playground.sessionMeta', 'Session meta')}</span>
            <span className="debug-detail-value">
              {t('audio.playground.sessionMetaValue', {
                provider: getProviderDisplayName(activeTranscriptionProvider),
                reason: transcriptionState?.lastStopReason || '--',
                trace: transcriptionState?.lastTraceId || '--',
                utterances: transcriptionState?.lastUtteranceCount || 0,
              })}
            </span>
          </div>
          {transcriptionState?.lastError ? (
            <div className="provider-compare-error">{transcriptionState.lastError}</div>
          ) : null}
        </SettingsCard>
      </div>
    </div>
  );
};

const ChatPanel = ({
  profile,
  personaCardDraft,
  personaCardSaving,
  personaCardError,
  stageState,
  modelCatalogState,
  messages,
  inputText,
  onInputChange,
  onSendMessage,
  isLoading,
  connected,
  debugEnabled,
  debugInfo,
  regressionState,
  longitudinalState,
  recordingState,
  audioState,
  audioPlayground,
  transcriptionState,
  onToggleDebug,
  onRunRegression,
  onRunRecordedRegression,
  onRefreshLongitudinal,
  onExportRecording,
  onImportRecording,
  onSaveRecordingBaseline,
  onToggleAudio,
  onChangePersonaCard,
  onSavePersonaCard,
  onChangeStageScale,
  onResetStageScale,
  onChangeStageModel,
  onImportStageModel,
  onReloadModelCatalog,
  onClearImportedModels,
  onResetStageDefaults,
  onToggleStudio,
  onChangeVoiceMode,
  onChangeSpeechRate,
  onChangeVoiceName,
  onPreviewVoice,
  onChangeSpeechProvider,
  onChangeSilenceMs,
  onChangeTranscriptionDevice,
  onRefreshAudioDevices,
  onChangeVadStartThreshold,
  onChangeVadStopThreshold,
  onChangeMinSpeechMs,
  onChangeMaxCaptureMs,
  onChangeAudioPlaygroundText,
  onRunAudioPlaygroundPreview,
  onClearAudioCompareRows,
  onStopAudio,
  onToggleTranscription,
  onToggleTranscriptionEnabled,
  onMicPressStart,
  onMicPressEnd,
  language = 'zh-CN',
  onChangeLanguage,
  t = (key, fallback) => fallback || key,
}) => {
  const [profileOpen, setProfileOpen] = useState(false);
  const messagesEndRef = useRef(null);
  const micPressRef = useRef({
    holdTimer: null,
    holdTriggered: false,
    pressStartedAt: 0,
    active: false,
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => () => {
    if (micPressRef.current.holdTimer) {
      clearTimeout(micPressRef.current.holdTimer);
    }
  }, []);

  const handleSubmit = (event) => {
    event.preventDefault();
    if (inputText.trim() && !isLoading) {
      onSendMessage(inputText);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      handleSubmit(event);
    }
  };

  const clearMicHoldTimer = () => {
    if (micPressRef.current.holdTimer) {
      clearTimeout(micPressRef.current.holdTimer);
      micPressRef.current.holdTimer = null;
    }
  };

  const beginMicPress = () => {
    if (!transcriptionState?.enabled || !transcriptionState?.supported) {
      return;
    }

    if (micPressRef.current.active) {
      return;
    }

    micPressRef.current.active = true;
    micPressRef.current.pressStartedAt = performance.now();
    micPressRef.current.holdTriggered = false;
    clearMicHoldTimer();
    micPressRef.current.holdTimer = setTimeout(() => {
      micPressRef.current.holdTimer = null;
      micPressRef.current.holdTriggered = true;
      onMicPressStart?.();
    }, 180);
  };

  const finishMicPress = () => {
    if (!micPressRef.current.active) {
      return;
    }

    const didHold = micPressRef.current.holdTriggered;
    const pressDuration = performance.now() - micPressRef.current.pressStartedAt;
    micPressRef.current.active = false;
    micPressRef.current.pressStartedAt = 0;
    clearMicHoldTimer();

    if (didHold) {
      micPressRef.current.holdTriggered = false;
      onMicPressEnd?.();
      return;
    }

    if (pressDuration < 180) {
      onToggleTranscription?.();
    }
  };

  const formatTime = (timestamp) =>
    new Date(timestamp).toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
    });

  const currentState = profile?.current_state || {};
  const relationship = profile?.relationship || {};
  const speakingState = audioState?.speaking ? t('app.speaking', 'Speaking') : transcriptionState?.listening ? t('app.listening', 'Listening') : isLoading ? t('app.thinking', 'Thinking') : t('app.ready', 'Ready');
  const displayStageScale = Number(stageState?.scaleMultiplier ?? 1).toFixed(2);
  const speechProviders = Object.entries(audioState?.providerStatus || {})
    .filter(([, provider]) => provider?.category === 'speech')
    .sort((a, b) => Number(Boolean(b[1]?.configured)) - Number(Boolean(a[1]?.configured)));
  const transcriptionProviders = Object.entries(audioState?.providerStatus || {})
    .filter(([, provider]) => provider?.category === 'transcription')
    .sort((a, b) => {
      const aRank = TRANSCRIPTION_PROVIDER_ORDER.indexOf(a[0]);
      const bRank = TRANSCRIPTION_PROVIDER_ORDER.indexOf(b[0]);
      return (aRank === -1 ? 999 : aRank) - (bRank === -1 ? 999 : bRank);
    });
  const availableModels = modelCatalogState?.items || [];
  const selectedModel = availableModels.find((item) => item.url === stageState?.modelUrl) || availableModels[0] || null;
  const filePickerRef = useRef(null);
  const catalogSummary = modelCatalogState?.summary || {};

  const openModelImportPicker = () => {
    filePickerRef.current?.click();
  };

  const handleImportModelFile = async (event) => {
    const file = event.target.files?.[0];
    if (file) {
      await onImportStageModel?.(file);
    }
    // eslint-disable-next-line no-param-reassign
    event.target.value = '';
  };

  return (
    <aside className={`chat-panel ${profileOpen ? 'with-setting' : ''}`}>
      <div className="chat-header">
        <div className="chat-header-copy">
          <div className="chat-eyebrow">
            <span className={`connection-status ${connected ? '' : 'disconnected'}`} />
            {connected ? t('app.connected', 'Connected') : t('app.offline', 'Offline')}
          </div>
          <h2>{t('app.companion', 'Companion')}</h2>
          <p>{speakingState}</p>
        </div>

        <button
          type="button"
          className={`profile-toggle ${profileOpen ? 'active' : ''}`}
          onClick={() => setProfileOpen((prev) => !prev)}
        >
          {t('chat.setting', 'Setting')}
        </button>
      </div>

      <div className="chat-body">
        <div className="chat-main">
          <div className="message-stream">
            {messages.map((message, index) => (
              <div key={index} className={`message ${message.role}`}>
                <div className="message-bubble">{message.content}</div>
                <div className="message-time">{formatTime(message.timestamp)}</div>
              </div>
            ))}

            {isLoading ? (
              <div className="message assistant">
                <div className="message-bubble">
                  <div className="loading">
                    <div className="loading-dots">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <span>{t('chat.thinking', 'Thinking...')}</span>
                  </div>
                </div>
              </div>
            ) : null}

            <div ref={messagesEndRef} />
          </div>

          <form className="input-area" onSubmit={handleSubmit}>
            <button
              type="button"
              className={`composer-side-button ${transcriptionState?.listening ? 'active' : ''}`}
              onMouseDown={beginMicPress}
              onMouseUp={finishMicPress}
              onMouseLeave={finishMicPress}
              onTouchStart={beginMicPress}
              onTouchEnd={finishMicPress}
              onTouchCancel={finishMicPress}
              disabled={!transcriptionState?.enabled || !transcriptionState?.supported}
            >
              {t('chat.mic', 'Mic')}
            </button>
            <input
              type="text"
              value={inputText}
              onChange={(event) => onInputChange(event.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={transcriptionState?.listening ? t('chat.listeningAuto', 'Listening and auto-sending...') : t('chat.typeMessage', 'Type a message...')}
              disabled={!connected || isLoading}
            />
            <button type="submit" disabled={!inputText.trim() || !connected || isLoading}>
              {t('chat.send', 'Send')}
            </button>
          </form>
        </div>

        {profileOpen ? (
          <div className="profile-drawer">
            <ProfileSection title={t('settings.title', 'Setting')} subtitle={t('settings.subtitle', 'Everything except the live stage and the chat stream lives here.')}>
              <div className="profile-metrics">
                <MetricCard
                  label={t('settings.overview.name', 'Name')}
                  value={profile?.display_name || personaCardDraft?.displayName || '\u5c0f\u4e00'}
                  hint={profile?.persona_card?.occupation || t('settings.overview.identityHint', 'identity')}
                />
                <MetricCard label={t('settings.overview.mood', 'Mood')} value={currentState.mood || 'neutral'} hint={t('settings.overview.energyHint', { value: currentState.energy ?? '--' })} />
                <MetricCard label={t('settings.overview.stage', 'Stage')} value={relationship.stage || 'init'} hint={t('settings.overview.turnsHint', { value: profile?.meta?.total_turns ?? 0 })} />
                <MetricCard label={t('settings.overview.closeness', 'Closeness')} value={relationship.intimacy ?? '--'} hint={t('settings.overview.safetyHint', { value: relationship.safety ?? '--' })} />
                <MetricCard label={t('settings.overview.sharedWorld', 'Shared world')} value={relationship.shared_worldness ?? '--'} hint={t('settings.overview.ritualHint', { value: relationship.ritual_density ?? '--' })} />
              </div>
            </ProfileSection>

            <ProfileSection title={t('settings.language.title', 'Language')} subtitle={t('settings.language.subtitle', 'Switch interface language without touching the persona core.')}>
              <label className="profile-field">
                <span>{t('settings.language.label', 'Interface language')}</span>
                <select value={language} onChange={(event) => onChangeLanguage?.(event.target.value)}>
                  {LANGUAGE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>
            </ProfileSection>

            <ProfileSection title={t('settings.persona.title', 'Persona card')} subtitle={t('settings.persona.subtitle', 'Only stable identity facts live here. They do not rewrite personality rules.')}>
              <PersonaCardForm
                value={personaCardDraft}
                onChange={onChangePersonaCard}
                onSave={onSavePersonaCard}
                saving={personaCardSaving}
                error={personaCardError}
                title={t('settings.persona.basicIdentity', 'Basic identity')}
                subtitle={t('settings.persona.basicIdentitySubtitle', 'Name, age, and occupation only.')}
                saveLabel={t('settings.persona.saveIdentity', 'Save identity')}
                compact
                t={t}
              />
            </ProfileSection>

            <ProfileSection title={t('settings.voice.title', 'Voice')} subtitle={t('settings.voice.subtitle', 'Speech, microphone, provider, and timing controls.')}>
              <div className="settings-card-grid">
                <SettingsCard
                  title={t('settings.voice.basicTitle', 'Basic')}
                  subtitle={t('settings.voice.basicSubtitle', 'Choose the default speech route, voice, and playback style.')}
                >
                  <div className="profile-field-grid">
                    <label className="profile-field">
                      <span>{t('settings.voice.speechProvider', 'Speech provider')}</span>
                      <select value={audioState?.preferredProvider || 'auto'} onChange={(event) => onChangeSpeechProvider(event.target.value)}>
                        {SPEECH_PROVIDER_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>

                    <label className="profile-field">
                      <span>{t('settings.voice.voiceMode', 'Voice mode')}</span>
                      <select value={audioState?.voiceMode || 'single_turn'} onChange={(event) => onChangeVoiceMode(event.target.value)}>
                        {VOICE_MODE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>

                    <label className="profile-field">
                      <span>{t('settings.voice.voiceName', 'Voice name')}</span>
                      <div className="profile-inline-field">
                        <select
                          value={audioState?.voiceName || VOICE_PRESETS[0].value}
                          onChange={(event) => onChangeVoiceName(event.target.value)}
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
                  </div>

                  <label className="profile-slider">
                    <span>{t('settings.voice.speechRate', 'Speech rate')}</span>
                    <input
                      type="range"
                      min="0.1"
                      max="1.15"
                      step="0.01"
                      value={audioState?.speechRate || 0.72}
                      onChange={(event) => onChangeSpeechRate(Number(event.target.value))}
                    />
                    <strong>{Number(audioState?.speechRate || 0.72).toFixed(2)}x</strong>
                  </label>
                </SettingsCard>

                <SettingsCard
                  title={t('settings.voice.advancedTitle', 'Advanced')}
                  subtitle={t('settings.voice.advancedSubtitle', 'Microphone, silence commit, and runtime transport controls.')}
                >
                  <div className="profile-field-grid">
                    <label className="profile-field">
                      <span>{t('settings.voice.inputDevice', 'Input device')}</span>
                      <div className="profile-inline-field">
                        <select
                          value={transcriptionState?.deviceId || ''}
                          onChange={(event) => onChangeTranscriptionDevice?.(event.target.value)}
                          disabled={transcriptionState?.devicesLoading}
                        >
                          {(transcriptionState?.devices || []).map((device) => (
                            <option key={device.deviceId || device.label} value={device.deviceId}>
                              {device.label}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          className="profile-inline-button"
                          onClick={onRefreshAudioDevices}
                          disabled={transcriptionState?.devicesLoading}
                        >
                          {t('settings.voice.refreshDevices', 'Refresh')}
                        </button>
                      </div>
                    </label>

                    <div className="profile-field">
                      <span>{t('settings.voice.inputMeter', 'Input meter')}</span>
                      <div className="audio-level-meter compact">
                        <div
                          className={`audio-level-fill ${transcriptionState?.speechDetected ? 'speaking' : ''}`}
                          style={{ width: `${Math.min(100, Math.max(4, Number(transcriptionState?.inputPeak || 0) * 680))}%` }}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="profile-control-grid">
                    <button type="button" className="profile-pill-button" onClick={onToggleAudio}>
                      {audioState?.enabled ? t('settings.voice.voiceEnabled', 'Voice enabled') : t('settings.voice.voiceDisabled', 'Voice disabled')}
                    </button>
                    <button
                      type="button"
                      className="profile-pill-button"
                      onClick={onToggleTranscriptionEnabled}
                    >
                      {transcriptionState?.enabled ? t('settings.voice.micEnabled', 'Mic enabled') : t('settings.voice.micDisabled', 'Mic disabled')}
                    </button>
                    <button
                      type="button"
                      className="profile-pill-button"
                      onClick={onStopAudio}
                      disabled={!audioState?.speaking}
                    >
                      {t('settings.voice.stopSpeaking', 'Stop speaking')}
                    </button>
                    <button
                      type="button"
                      className="profile-pill-button"
                      onClick={onToggleTranscription}
                      disabled={!transcriptionState?.enabled || !transcriptionState?.supported}
                    >
                      {transcriptionState?.listening ? t('settings.voice.stopListening', 'Stop listening') : t('settings.voice.startListening', 'Start listening')}
                    </button>
                  </div>

                  <label className="profile-slider">
                    <span>{t('settings.voice.silenceCommit', 'Silence commit')}</span>
                    <input
                      type="range"
                      min="700"
                      max="2600"
                      step="100"
                      value={transcriptionState?.silenceMs || 1400}
                      onChange={(event) => onChangeSilenceMs(Number(event.target.value))}
                    />
                    <strong>{transcriptionState?.silenceMs || 1400}ms</strong>
                  </label>

                  <div className="profile-note">
                    {t('settings.voice.activeProvider', {
                      provider: audioState?.activeProvider || audioState?.defaultProvider || 'browser_speech',
                      queue: audioState?.queueDepth || 0,
                      voices: audioState?.voiceCount || 0,
                    })}
                  </div>
                  <div className="profile-note">
                    {t('settings.voice.liveStt', {
                      provider: getProviderDisplayName(transcriptionState?.sessionProvider || transcriptionState?.lastProvider || 'azure_transcription'),
                      latency: transcriptionState?.lastLatencyMs || 0,
                    })}
                  </div>
                </SettingsCard>

                <SettingsCard
                  title={t('settings.voice.providerStatusTitle', 'Provider status')}
                  subtitle={t('settings.voice.providerStatusSubtitle', 'Configured providers, fallback order, and capabilities.')}
                >
                  <div className="provider-status-grid">
                    {speechProviders.map(([providerKey, provider]) => (
                      <ProviderStatusCard
                        key={providerKey}
                        providerKey={providerKey}
                        provider={provider}
                        active={(audioState?.preferredProvider === 'auto'
                          ? providerKey === (audioState?.defaultProvider || 'browser_speech')
                          : providerKey === audioState?.preferredProvider)}
                      />
                    ))}
                    {transcriptionProviders.map(([providerKey, provider]) => (
                      <ProviderStatusCard
                        key={providerKey}
                        providerKey={providerKey}
                        provider={provider}
                        active={providerKey === (transcriptionState?.sessionProvider || transcriptionState?.lastProvider || 'azure_transcription')}
                      />
                    ))}
                  </div>
                </SettingsCard>
              </div>
            </ProfileSection>

            <ProfileSection title={t('settings.stage.title', 'Stage')} subtitle={t('settings.stage.subtitle', 'User-facing controls for how the companion sits on stage.')}>
              <div className="settings-card-grid">
                <SettingsCard
                  title={t('settings.stage.basicTitle', 'Basic')}
                  subtitle={t('settings.stage.basicSubtitle', 'Default model and startup scale.')}
                >
                  <label className="profile-field">
                    <span>{t('settings.stage.model', 'Model')}</span>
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

                  <label className="profile-slider">
                    <span>{t('settings.stage.avatarScale', 'Avatar scale')}</span>
                    <input
                      type="range"
                      min="0.2"
                      max="2"
                      step="0.01"
                      value={displayStageScale}
                      onChange={(event) => onChangeStageScale(Number(event.target.value))}
                    />
                    <strong>{displayStageScale}x</strong>
                  </label>

                  <div className="profile-control-grid">
                    <button type="button" className="profile-pill-button" onClick={onResetStageScale}>
                      {t('settings.stage.resetScale', 'Reset scale')}
                    </button>
                  </div>
                </SettingsCard>

                <SettingsCard
                  title={t('settings.stage.catalogTitle', 'Catalog')}
                  subtitle={t('settings.stage.catalogSubtitle', 'Track which Live2D package is currently selected.')}
                >
                  <div className="persona-summary-card compact">
                    <div className="persona-summary-row">
                      <span>{t('settings.stage.catalogState', 'Catalog state')}</span>
                      <strong>
                        {modelCatalogState?.loading
                          ? t('settings.stage.catalogLoading', 'Loading...')
                          : modelCatalogState?.error
                            ? t('settings.stage.catalogFallback', 'Fallback')
                            : t('settings.stage.catalogReady', 'Ready')}
                      </strong>
                    </div>
                    <div className="persona-summary-row">
                      <span>{t('settings.stage.currentModel', 'Current model')}</span>
                      <strong>{selectedModel?.label || '--'}</strong>
                    </div>
                    <div className="persona-summary-row">
                      <span>{t('settings.stage.catalogImported', 'Imported models')}</span>
                      <strong>{catalogSummary.importedCount || 0}</strong>
                    </div>
                    <div className="persona-summary-note">
                      {availableModels.length > 0
                        ? `${availableModels.length} ${t('settings.stage.modelCount', 'models available')}`
                        : t('settings.stage.noModels', 'No models available')}
                    </div>
                    {catalogSummary.lastImportedAt ? (
                      <div className="persona-summary-note">
                        {t('settings.stage.lastImported', 'Last imported')}: {formatTimestamp(catalogSummary.lastImportedAt)}
                      </div>
                    ) : null}
                  </div>
                </SettingsCard>
              </div>
            </ProfileSection>

            <details className="profile-subdir" open={DEVELOPER_DEFAULT_OPEN}>
              <summary>{t('settings.developer.title', 'Developer')}</summary>
              <div className="profile-subdir-body">
                <ProfileSection title={t('settings.developer.studio', 'Studio')} subtitle={t('settings.developer.studioSubtitle', 'Model, motion, expression, replay, and recording controls for development.')}>
                  <div className="profile-control-grid">
                    <button type="button" className="profile-pill-button" onClick={onToggleStudio}>
                      {stageState?.studioVisible ? t('settings.developer.hideStudio', 'Hide studio') : t('settings.developer.showStudio', 'Show studio')}
                    </button>
                    <button type="button" className="profile-pill-button" onClick={onToggleDebug}>
                      {debugEnabled ? t('settings.developer.hideDebug', 'Hide debug') : t('settings.developer.showDebug', 'Show debug')}
                    </button>
                    <button type="button" className="profile-pill-button" onClick={openModelImportPicker}>
                      {t('settings.developer.importModel', 'Import model zip')}
                    </button>
                    <button type="button" className="profile-pill-button" onClick={onReloadModelCatalog}>
                      {t('settings.developer.reloadCatalog', 'Reload catalog')}
                    </button>
                    <button type="button" className="profile-pill-button" onClick={onClearImportedModels}>
                      {t('settings.developer.clearImported', 'Clear imported')}
                    </button>
                    <button type="button" className="profile-pill-button" onClick={onResetStageDefaults}>
                      {t('settings.developer.resetStageDefaults', 'Reset stage defaults')}
                    </button>
                  </div>
                  <input
                    ref={filePickerRef}
                    type="file"
                    accept=".zip"
                    hidden
                    onChange={handleImportModelFile}
                  />
                  <div className="persona-summary-card compact">
                    <div className="persona-summary-row">
                      <span>{t('settings.developer.catalogBusy', 'Catalog task')}</span>
                      <strong>{modelCatalogState?.busy ? t('settings.developer.working', 'Working...') : t('settings.developer.idle', 'Idle')}</strong>
                    </div>
                    <div className="persona-summary-row">
                      <span>{t('settings.developer.catalogTotal', 'Total models')}</span>
                      <strong>{catalogSummary.totalCount || 0}</strong>
                    </div>
                    <div className="persona-summary-note">
                      {modelCatalogState?.error
                        ? t(`settings.errors.${modelCatalogState.error}`, modelCatalogState.error)
                        : t('settings.developer.studioHint', 'Use Studio for live tuning and these controls for registry maintenance.')}
                    </div>
                  </div>
                </ProfileSection>

                <ProfileSection title={t('settings.developer.debug', 'Debug')} subtitle={t('settings.developer.debugSubtitle', 'Internal traces, memory, gate, and embodied interaction diagnostics.')}>
                  <DebugPanel debugInfo={debugInfo} debugEnabled={debugEnabled} t={t} />
                </ProfileSection>

                <ProfileSection title={t('settings.developer.audio', 'Audio playground')} subtitle={t('settings.developer.audioSubtitle', 'Latency, VAD, microphone device, and provider fallback diagnostics.')}>
                  <AudioPlaygroundPanel
                    audioState={audioState}
                    transcriptionState={transcriptionState}
                    audioPlayground={audioPlayground}
                    onChangeAudioPlaygroundText={onChangeAudioPlaygroundText}
                    onRunAudioPlaygroundPreview={onRunAudioPlaygroundPreview}
                    onClearAudioCompareRows={onClearAudioCompareRows}
                    onChangeTranscriptionDevice={onChangeTranscriptionDevice}
                    onRefreshAudioDevices={onRefreshAudioDevices}
                    onChangeVadStartThreshold={onChangeVadStartThreshold}
                    onChangeVadStopThreshold={onChangeVadStopThreshold}
                    onChangeMinSpeechMs={onChangeMinSpeechMs}
                    onChangeMaxCaptureMs={onChangeMaxCaptureMs}
                    onToggleTranscription={onToggleTranscription}
                    connected={connected}
                    t={t}
                  />
                </ProfileSection>

                <ProfileSection title={t('settings.developer.regression', 'Regression')} subtitle={t('settings.developer.regressionSubtitle', 'Regression suite, recording evaluation, export, and baseline comparison.')}>
                  <RegressionPanel
                    regressionState={regressionState}
                    recordingState={recordingState}
                    onRunRegression={onRunRegression}
                    onRunRecordedRegression={onRunRecordedRegression}
                    onExportRecording={onExportRecording}
                    onImportRecording={onImportRecording}
                    onSaveRecordingBaseline={onSaveRecordingBaseline}
                    connected={connected}
                    t={t}
                  />
                </ProfileSection>

                <ProfileSection title={t('settings.developer.longitudinal', 'Longitudinal')} subtitle={t('settings.developer.longitudinalSubtitle', 'Time-window continuity report across many turns.')}>
                  <LongitudinalPanel
                    longitudinalState={longitudinalState}
                    onRefreshLongitudinal={onRefreshLongitudinal}
                    connected={connected}
                    t={t}
                  />
                </ProfileSection>
              </div>
            </details>
          </div>
        ) : null}
      </div>
    </aside>
  );
};

export default ChatPanel;
