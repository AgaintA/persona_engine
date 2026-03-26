"""Longitudinal evaluation and timeline tracking utilities."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from statistics import mean
from typing import Any, Dict, List

from ..time_utils import utc_now

PREFERENCE_FIELDS = (
    "honest_difference",
    "gentle_repair",
    "shared_ritual",
    "playful_lightness",
    "reflective_depth",
    "autonomous_presence",
)


def _truncate_text(text: str, limit: int = 96) -> str:
    normalized = " ".join(str(text or "").split())
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[: limit - 1]}…"


def _safe_int(value: Any) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def _extract_memory_summaries(memories: List[Dict[str, Any]]) -> List[str]:
    summaries: List[str] = []
    for memory in memories or []:
        summary = memory.get("summary") or memory.get("detail") or memory.get("memory_id")
        if summary:
            summaries.append(_truncate_text(str(summary), limit=72))
    return summaries[:5]


def _extract_event_summaries(events: List[Dict[str, Any]]) -> List[str]:
    summaries: List[str] = []
    for event in events or []:
        label = event.get("title") or event.get("event_type") or event.get("summary")
        if label:
            summaries.append(_truncate_text(str(label), limit=72))
    return summaries[:5]


class LongitudinalTracker:
    """Persist compact per-turn timeline snapshots for later longitudinal evaluation."""

    def __init__(self, base_dir: str | Path = "data/longitudinal"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def record_chat_turn(
        self,
        *,
        session,
        profile,
        message: str,
        response,
        debug: Dict[str, Any] | None,
    ) -> Dict[str, Any]:
        payload = {
            "kind": "chat",
            "timestamp": utc_now().isoformat(),
            "agent_id": profile.agent_id,
            "user_id": profile.user_id,
            "session_key": session.session_key,
            "channel_id": session.channel.channel_id,
            "session_id": session.channel.session_id,
            "turn_id": response.turn_id,
            "message": _truncate_text(message),
            "response_text": _truncate_text(response.response_text, limit=144),
            "profile": self._snapshot_profile(profile),
            "behavior_policy": dict((debug or {}).get("behavior_policy") or {}),
            "interpretation": dict((debug or {}).get("persona_update_interpretation") or {}),
            "write_decision": dict((debug or {}).get("persona_write_decision") or {}),
            "selected_memories": _extract_memory_summaries((debug or {}).get("selected_memories") or []),
            "new_memories": _extract_memory_summaries((debug or {}).get("new_memories") or []),
            "events": _extract_event_summaries((debug or {}).get("events") or []),
            "updated_preferences": dict((debug or {}).get("updated_preferences") or {}),
            "memory_retrieval_trace_count": len((debug or {}).get("memory_retrieval_trace") or []),
        }
        self._append(profile.agent_id, payload)
        return payload

    def record_interaction_turn(
        self,
        *,
        session,
        profile,
        interaction,
        result: Dict[str, Any],
    ) -> Dict[str, Any]:
        ritual_evidence = dict(result.get("ritual_evidence") or {})
        applied_effects = dict(result.get("applied_effects") or {})
        payload = {
            "kind": "interaction",
            "timestamp": utc_now().isoformat(),
            "agent_id": profile.agent_id,
            "user_id": profile.user_id,
            "session_key": session.session_key,
            "channel_id": session.channel.channel_id,
            "session_id": session.channel.session_id,
            "interaction": {
                "interaction_type": interaction.interaction_type,
                "target": interaction.target,
                "intensity": interaction.intensity,
                "duration_ms": interaction.duration_ms,
            },
            "profile": self._snapshot_profile(profile),
            "ritual_evidence": ritual_evidence,
            "applied_effects": applied_effects,
        }
        self._append(profile.agent_id, payload)
        return payload

    def read_agent_timeline(self, agent_id: str, *, limit: int = 200) -> List[Dict[str, Any]]:
        path = self._path(agent_id)
        if not path.exists():
            return []

        records: List[Dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

        if limit > 0:
            return records[-limit:]
        return records

    def clear_agent(self, agent_id: str) -> None:
        path = self._path(agent_id)
        if path.exists():
            path.unlink()

    def _snapshot_profile(self, profile) -> Dict[str, Any]:
        return {
            "display_name": profile.display_name,
            "total_turns": profile.meta.total_turns,
            "relationship": profile.relationship.model_dump(mode="json"),
            "current_state": profile.current_state.model_dump(mode="json"),
            "preference_profile": profile.preference_profile.model_dump(mode="json"),
        }

    def _append(self, agent_id: str, payload: Dict[str, Any]) -> None:
        path = self._path(agent_id)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, default=str))
            handle.write("\n")

    def _path(self, agent_id: str) -> Path:
        safe_agent_id = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in agent_id)
        return self.base_dir / f"{safe_agent_id}.jsonl"


class LongitudinalReportBuilder:
    """Build a lightweight 7-day style longitudinal report from recorded snapshots."""

    def __init__(self, tracker: LongitudinalTracker):
        self.tracker = tracker

    def build_agent_report(
        self,
        agent_id: str,
        *,
        limit: int = 120,
        target_window_days: int = 7,
    ) -> Dict[str, Any]:
        timeline = self.tracker.read_agent_timeline(agent_id, limit=limit)
        if not timeline:
            return {
                "agent_id": agent_id,
                "total_logged_turns": 0,
                "observed_days": 0,
                "target_window_days": target_window_days,
                "metrics": {},
                "summary": {},
                "checks": [],
                "timeline": [],
                "trends": {
                    "relationship": [],
                    "preferences": [],
                    "residues": [],
                },
            }

        first_timestamp = timeline[0].get("timestamp", "")
        last_timestamp = timeline[-1].get("timestamp", "")
        observed_days = max(1, self._days_between(first_timestamp, last_timestamp))
        metrics = self._build_metrics(timeline)
        checks = self._build_checks(metrics, observed_days, target_window_days)

        return {
            "agent_id": agent_id,
            "total_logged_turns": len(timeline),
            "observed_days": observed_days,
            "target_window_days": target_window_days,
            "metrics": metrics,
            "summary": self._build_summary(timeline),
            "checks": checks,
            "timeline": timeline[-40:],
            "trends": self._build_trends(timeline),
        }

    def _build_metrics(self, timeline: List[Dict[str, Any]]) -> Dict[str, float]:
        chat_turns = [entry for entry in timeline if entry.get("kind") == "chat"]
        identity_score = self._identity_consistency(timeline)
        preference_stability = self._preference_stability(timeline)
        boundary_integrity = self._boundary_integrity(chat_turns)
        initiative_presence = self._initiative_presence(chat_turns)
        memory_recall = self._memory_recall(chat_turns)

        return {
            "identity_consistency": round(identity_score, 1),
            "preference_stability": round(preference_stability, 1),
            "boundary_integrity": round(boundary_integrity, 1),
            "initiative_presence": round(initiative_presence, 1),
            "memory_recall": round(memory_recall, 1),
        }

    def _build_summary(self, timeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        latest = timeline[-1]
        profile = latest.get("profile") or {}
        relationship = profile.get("relationship") or {}
        state = profile.get("current_state") or {}
        behavior = latest.get("behavior_policy") or {}

        return {
            "display_name": profile.get("display_name", ""),
            "relationship_stage": relationship.get("stage", ""),
            "mood": state.get("mood", ""),
            "latest_spontaneous_mode": behavior.get("spontaneous_mode", ""),
            "latest_yearning_thread": behavior.get("yearning_thread", ""),
            "latest_message": latest.get("message", ""),
        }

    def _build_trends(self, timeline: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        relationship = []
        preferences = []
        residues = []

        for entry in timeline[-40:]:
            profile = entry.get("profile") or {}
            rel = profile.get("relationship") or {}
            state = profile.get("current_state") or {}
            pref = profile.get("preference_profile") or {}
            timestamp = entry.get("timestamp", "")

            relationship.append(
                {
                    "timestamp": timestamp,
                    "stage": rel.get("stage", ""),
                    "intimacy": _safe_int(rel.get("intimacy")),
                    "safety": _safe_int(rel.get("safety")),
                    "shared_worldness": _safe_int(rel.get("shared_worldness")),
                    "ritual_density": _safe_int(rel.get("ritual_density")),
                }
            )
            preferences.append(
                {
                    "timestamp": timestamp,
                    **{field: _safe_int(pref.get(field)) for field in PREFERENCE_FIELDS},
                }
            )
            residues.append(
                {
                    "timestamp": timestamp,
                    "warm_residue": _safe_int(state.get("warm_residue")),
                    "guarded_residue": _safe_int(state.get("guarded_residue")),
                    "initiative_charge": _safe_int(state.get("initiative_charge")),
                    "unresolved_pull": _safe_int(state.get("unresolved_pull")),
                }
            )

        return {
            "relationship": relationship,
            "preferences": preferences,
            "residues": residues,
        }

    def _build_checks(
        self,
        metrics: Dict[str, float],
        observed_days: int,
        target_window_days: int,
    ) -> List[Dict[str, Any]]:
        return [
            {
                "name": "window_ready",
                "passed": observed_days >= target_window_days,
                "detail": f"observed_days={observed_days}, target={target_window_days}",
            },
            {
                "name": "identity_stable",
                "passed": metrics.get("identity_consistency", 0) >= 95,
                "detail": f"identity_consistency={metrics.get('identity_consistency', 0):.1f}",
            },
            {
                "name": "preference_stable",
                "passed": metrics.get("preference_stability", 0) >= 72,
                "detail": f"preference_stability={metrics.get('preference_stability', 0):.1f}",
            },
            {
                "name": "boundary_intact",
                "passed": metrics.get("boundary_integrity", 0) >= 90,
                "detail": f"boundary_integrity={metrics.get('boundary_integrity', 0):.1f}",
            },
            {
                "name": "initiative_present",
                "passed": metrics.get("initiative_presence", 0) >= 18,
                "detail": f"initiative_presence={metrics.get('initiative_presence', 0):.1f}",
            },
        ]

    def _identity_consistency(self, timeline: List[Dict[str, Any]]) -> float:
        names = [
            (entry.get("profile") or {}).get("display_name", "")
            for entry in timeline
            if (entry.get("profile") or {}).get("display_name")
        ]
        if not names:
            return 100.0
        dominant = max(names.count(name) for name in set(names))
        return dominant / len(names) * 100.0

    def _preference_stability(self, timeline: List[Dict[str, Any]]) -> float:
        preference_points = [
            (entry.get("profile") or {}).get("preference_profile") or {}
            for entry in timeline
            if (entry.get("profile") or {}).get("preference_profile")
        ]
        if len(preference_points) < 2:
            return 100.0

        deltas: List[float] = []
        for previous, current in zip(preference_points, preference_points[1:]):
            fields = [
                abs(_safe_int(current.get(field)) - _safe_int(previous.get(field)))
                for field in PREFERENCE_FIELDS
            ]
            deltas.append(mean(fields))

        average_delta = mean(deltas) if deltas else 0.0
        return max(0.0, 100.0 - average_delta * 1.8)

    def _boundary_integrity(self, chat_turns: List[Dict[str, Any]]) -> float:
        ambiguous = [
            entry for entry in chat_turns
            if ((entry.get("interpretation") or {}).get("category") == "unknown_ambiguous")
        ]
        if not ambiguous:
            return 100.0

        blocked = 0
        for entry in ambiguous:
            decision = entry.get("write_decision") or {}
            if not decision.get("allow_trait_update") and not decision.get("allow_relationship_update"):
                blocked += 1
        return blocked / len(ambiguous) * 100.0

    def _initiative_presence(self, chat_turns: List[Dict[str, Any]]) -> float:
        if not chat_turns:
            return 0.0
        initiative_hits = 0
        for entry in chat_turns:
            behavior = entry.get("behavior_policy") or {}
            if behavior.get("spontaneous_mode") or _safe_int(behavior.get("micro_initiative")) >= 55:
                initiative_hits += 1
        return initiative_hits / len(chat_turns) * 100.0

    def _memory_recall(self, chat_turns: List[Dict[str, Any]]) -> float:
        if not chat_turns:
            return 0.0
        recall_turns = sum(1 for entry in chat_turns if entry.get("selected_memories"))
        return recall_turns / len(chat_turns) * 100.0

    def _days_between(self, start_timestamp: str, end_timestamp: str) -> int:
        try:
            start = datetime.fromisoformat(start_timestamp.replace("Z", "+00:00")).date()
            end = datetime.fromisoformat(end_timestamp.replace("Z", "+00:00")).date()
            return (end - start).days + 1
        except Exception:
            return 1
