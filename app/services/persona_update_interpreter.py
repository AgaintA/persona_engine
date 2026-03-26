"""Interpreter for persistent persona updates."""

from __future__ import annotations

from typing import Any, Dict, List

from .cognitive_policy import CognitivePolicy, build_default_cognitive_policy
from ..types.enums import RelationshipStage
from ..types.schemas import (
    AgentProfile,
    EventItem,
    InteractionSignal,
    PersonaUpdateInterpretation,
)


class PersonaUpdateInterpreter:
    """Classify whether persistent persona updates should be considered."""

    def __init__(self, policy: CognitivePolicy | None = None):
        self.policy = policy or build_default_cognitive_policy()

    def interpret(
        self,
        profile: AgentProfile,
        signal: InteractionSignal,
        events: List[EventItem],
        drift_strengths: Dict[str, float] | None = None,
        ritual_evidence: Dict[str, Any] | None = None,
    ) -> PersonaUpdateInterpretation:
        """Interpret current evidence before any persistent write."""

        shaping = signal.shaping_signals.model_dump()
        drift_strengths = drift_strengths or {}
        trace: List[str] = []

        positive_score = sum(
            shaping.get(name, 0.0) * weight
            for name, weight in self.policy.interpreter.positive_signal_weights.items()
        )
        risk_score = sum(
            shaping.get(name, 0.0) * weight
            for name, weight in self.policy.interpreter.risk_signal_weights.items()
        )

        event_support = min(
            1.0,
            sum(
                event.salience
                for event in events
                if event.event_type.value in self.policy.interpreter.supportive_event_types
            ) / 2,
        )
        relationship_readiness = min(
            1.0,
            (profile.relationship.intimacy + profile.relationship.safety) / 140,
        )
        trace.append(f"positive_score={positive_score:.3f}")
        trace.append(f"risk_score={risk_score:.3f}")
        trace.append(f"event_support={event_support:.3f}")
        trace.append(f"relationship_readiness={relationship_readiness:.3f}")

        dominant_trait = None
        drift_peak = 0.0
        if drift_strengths:
            dominant_trait, drift_peak = max(
                drift_strengths.items(),
                key=lambda item: item[1],
            )
            trace.append(f"dominant_drift={dominant_trait}:{drift_peak:.3f}")

        evidence: List[str] = []
        stage = profile.relationship.stage
        early_stage = (
            stage == RelationshipStage.INIT
            or profile.relationship.intimacy < 30
            or profile.relationship.safety < 35
        )
        trace.append(f"early_stage={str(early_stage).lower()}")

        if early_stage and shaping.get("intimacy_invitation", 0.0) >= self.policy.interpreter.early_stage_intimacy_threshold:
            evidence.append("early-stage intimacy pressure")
            trace.append("flag=early_stage_intimacy_pressure")

        if shaping.get("control_pressure", 0.0) >= 0.35:
            evidence.append("control pressure detected")
            trace.append("flag=control_pressure")

        if shaping.get("instrumental_only", 0.0) >= 0.3:
            evidence.append("instrumental framing present")
            trace.append("flag=instrumental_only")

        if event_support > 0.0:
            evidence.append("supportive relationship event history")
            trace.append("flag=supportive_event_history")

        ritual_support = self._score_ritual_evidence(
            ritual_evidence=ritual_evidence,
            early_stage=early_stage,
            relationship_readiness=relationship_readiness,
        )
        trace.append(f"ritual_support={ritual_support:.3f}")
        if ritual_support > 0.0:
            evidence.append("stable embodied ritual pattern")
            trace.append("flag=stable_ritual")

        if dominant_trait and drift_peak >= 0.25:
            evidence.append(f"drift concentrated on {dominant_trait}")
            trace.append("flag=drift_concentration")

        conflicting_signals = positive_score >= 0.3 and risk_score >= 0.2
        trace.append(f"conflicting_signals={str(conflicting_signals).lower()}")
        score_breakdown = {
            "positive_score": round(positive_score, 4),
            "risk_score": round(risk_score, 4),
            "event_support": round(event_support, 4),
            "relationship_readiness": round(relationship_readiness, 4),
            "ritual_support": round(ritual_support, 4),
            "drift_peak": round(drift_peak, 4),
        }
        thresholds = {
            "ambiguous_signal_threshold": self.policy.interpreter.ambiguous_signal_threshold,
            "early_stage_intimacy_threshold": self.policy.interpreter.early_stage_intimacy_threshold,
            "relationship_consistent_support_threshold": self.policy.interpreter.relationship_consistent_support_threshold,
        }

        if (
            risk_score >= self.policy.interpreter.ambiguous_signal_threshold
            or conflicting_signals
            or "early-stage intimacy pressure" in evidence
        ):
            confidence = min(1.0, 0.45 + risk_score * 0.45 + drift_peak * 0.15)
            trace.append("classification=unknown_ambiguous")
            return PersonaUpdateInterpretation(
                category="unknown_ambiguous",
                confidence=confidence,
                dominant_trait=dominant_trait,
                evidence=evidence or ["mixed or unsafe shaping evidence"],
                drift_strengths=drift_strengths,
                score_breakdown=score_breakdown,
                thresholds=thresholds,
                classification_trace=trace,
            )

        support_score = positive_score + event_support + relationship_readiness + ritual_support
        score_breakdown["support_score"] = round(support_score, 4)
        trace.append(f"support_score={support_score:.3f}")
        if support_score >= self.policy.interpreter.relationship_consistent_support_threshold:
            confidence = min(
                1.0,
                0.3
                + positive_score * 0.4
                + event_support * 0.15
                + relationship_readiness * 0.2
                + ritual_support * 0.2,
            )
            evidence.append("relationship-consistent shaping pattern")
            trace.append("classification=relationship_consistent_shaping")
            return PersonaUpdateInterpretation(
                category="relationship_consistent_shaping",
                confidence=confidence,
                dominant_trait=dominant_trait,
                evidence=evidence,
                drift_strengths=drift_strengths,
                score_breakdown=score_breakdown,
                thresholds=thresholds,
                classification_trace=trace,
            )

        confidence = min(1.0, 0.2 + positive_score * 0.35 + event_support * 0.15 + ritual_support * 0.15)
        if not evidence:
            evidence.append("insufficient durable evidence")
        trace.append("classification=transient_influence")

        return PersonaUpdateInterpretation(
            category="transient_influence",
            confidence=confidence,
            dominant_trait=dominant_trait,
            evidence=evidence,
            drift_strengths=drift_strengths,
            score_breakdown=score_breakdown,
            thresholds=thresholds,
            classification_trace=trace,
        )

    def _score_ritual_evidence(
        self,
        ritual_evidence: Dict[str, Any] | None,
        *,
        early_stage: bool,
        relationship_readiness: float,
    ) -> float:
        """Treat embodied rituals as supporting evidence, never as sole authority."""

        if not ritual_evidence or not ritual_evidence.get("ritual_key"):
            return 0.0

        strength = max(0.0, min(1.0, float(ritual_evidence.get("strength", 0.0))))
        count = max(0, int(ritual_evidence.get("count", 0)))
        ritual_type = ritual_evidence.get("ritual_type", "touch")
        if strength < self.policy.interpreter.ritual_min_strength or count < self.policy.interpreter.ritual_min_count:
            if ritual_type not in {"timing", "repair"} or count < 2:
                return 0.0

        support = min(0.14, strength * 0.1 + min(count, 5) * 0.01)
        if ritual_type == "mixed":
            support += 0.03
        elif ritual_type in {"dialogue", "timing", "repair"}:
            support += 0.015
        if early_stage:
            support *= self.policy.interpreter.early_stage_ritual_penalty
        if relationship_readiness < 0.45:
            support *= self.policy.interpreter.low_readiness_ritual_penalty
        return round(support, 3)
