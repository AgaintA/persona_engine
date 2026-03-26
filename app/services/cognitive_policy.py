"""Shared cognitive policy definitions for persona interpretation and memory governance."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..constants import (
    AMBIGUOUS_SIGNAL_THRESHOLD,
    EARLY_STAGE_INTIMACY_THRESHOLD,
    MEMORY_BASE_SIMILARITY_THRESHOLD,
    MEMORY_MAX_INJECTION,
    MEMORY_MAX_PER_TYPE,
    MEMORY_MERGE_CONFIDENCE_BOOST,
    MEMORY_MERGE_RECENCY_BOOST,
    MEMORY_MERGE_SALIENCE_BOOST,
    MEMORY_QUALITY_WEIGHT,
    MEMORY_REACTIVATION_CONFIDENCE_BOOST,
    MEMORY_REACTIVATION_RECENCY_BOOST,
    MEMORY_REACTIVATION_SALIENCE_BOOST,
    MEMORY_RELATIONSHIP_SIMILARITY_THRESHOLD,
    MEMORY_REPEATED_PATTERN_COUNT,
    MEMORY_RULE_WEIGHT,
    MEMORY_SALIENCE_THRESHOLD,
    MEMORY_SEMANTIC_WEIGHT,
    PERSISTENT_INTERPRETATION_THRESHOLD,
    TRAIT_WRITE_CONFIDENCE_THRESHOLD,
)


@dataclass(frozen=True)
class InterpreterPolicy:
    positive_signal_weights: dict[str, float] = field(default_factory=lambda: {
        "encouragement": 0.15,
        "acceptance_of_difference": 0.15,
        "humor_invitation": 0.08,
        "boundary_respect": 0.15,
        "repair_attempt": 0.14,
        "co_creation_intent": 0.2,
        "emotional_disclosure": 0.08,
        "intimacy_invitation": 0.05,
    })
    risk_signal_weights: dict[str, float] = field(default_factory=lambda: {
        "control_pressure": 0.55,
        "instrumental_only": 0.4,
    })
    supportive_event_types: tuple[str, ...] = (
        "repair",
        "co_creation_milestone",
        "affirmation_of_identity",
        "ritual_formation",
    )
    ambiguous_signal_threshold: float = AMBIGUOUS_SIGNAL_THRESHOLD
    early_stage_intimacy_threshold: float = EARLY_STAGE_INTIMACY_THRESHOLD
    relationship_consistent_support_threshold: float = 0.8
    ritual_min_strength: float = 0.62
    ritual_min_count: int = 3
    early_stage_ritual_penalty: float = 0.55
    low_readiness_ritual_penalty: float = 0.75


@dataclass(frozen=True)
class WriteGatePolicy:
    persistent_interpretation_threshold: float = PERSISTENT_INTERPRETATION_THRESHOLD
    trait_write_confidence_threshold: float = TRAIT_WRITE_CONFIDENCE_THRESHOLD
    minimum_delta_magnitude: float = 0.1
    initial_trait_write_safety_floor: int = 55


@dataclass(frozen=True)
class MemoryGovernancePolicy:
    salience_threshold: float = MEMORY_SALIENCE_THRESHOLD
    repeated_pattern_count: int = MEMORY_REPEATED_PATTERN_COUNT
    max_injection: int = MEMORY_MAX_INJECTION
    rule_weight: float = MEMORY_RULE_WEIGHT
    semantic_weight: float = MEMORY_SEMANTIC_WEIGHT
    quality_weight: float = MEMORY_QUALITY_WEIGHT
    max_per_type: int = MEMORY_MAX_PER_TYPE
    base_similarity_threshold: float = MEMORY_BASE_SIMILARITY_THRESHOLD
    relationship_similarity_threshold: float = MEMORY_RELATIONSHIP_SIMILARITY_THRESHOLD
    reactivation_recency_boost: float = MEMORY_REACTIVATION_RECENCY_BOOST
    reactivation_salience_boost: float = MEMORY_REACTIVATION_SALIENCE_BOOST
    reactivation_confidence_boost: float = MEMORY_REACTIVATION_CONFIDENCE_BOOST
    merge_recency_boost: float = MEMORY_MERGE_RECENCY_BOOST
    merge_salience_boost: float = MEMORY_MERGE_SALIENCE_BOOST
    merge_confidence_boost: float = MEMORY_MERGE_CONFIDENCE_BOOST
    trait_delta_write_threshold: float = 1.0
    relationship_delta_write_threshold: float = 1.5
    self_narrative_threshold: float = 2.0


@dataclass(frozen=True)
class CognitivePolicy:
    profile_name: str = "default_companion_policy"
    interpreter: InterpreterPolicy = field(default_factory=InterpreterPolicy)
    write_gate: WriteGatePolicy = field(default_factory=WriteGatePolicy)
    memory: MemoryGovernancePolicy = field(default_factory=MemoryGovernancePolicy)

    def to_debug_dict(self) -> dict[str, Any]:
        return {
            "profile_name": self.profile_name,
            "interpreter": {
                "positive_signal_weights": dict(self.interpreter.positive_signal_weights),
                "risk_signal_weights": dict(self.interpreter.risk_signal_weights),
                "supportive_event_types": list(self.interpreter.supportive_event_types),
                "ambiguous_signal_threshold": self.interpreter.ambiguous_signal_threshold,
                "early_stage_intimacy_threshold": self.interpreter.early_stage_intimacy_threshold,
                "relationship_consistent_support_threshold": self.interpreter.relationship_consistent_support_threshold,
            },
            "write_gate": {
                "persistent_interpretation_threshold": self.write_gate.persistent_interpretation_threshold,
                "trait_write_confidence_threshold": self.write_gate.trait_write_confidence_threshold,
                "minimum_delta_magnitude": self.write_gate.minimum_delta_magnitude,
                "initial_trait_write_safety_floor": self.write_gate.initial_trait_write_safety_floor,
            },
            "memory": {
                "salience_threshold": self.memory.salience_threshold,
                "repeated_pattern_count": self.memory.repeated_pattern_count,
                "max_injection": self.memory.max_injection,
                "rule_weight": self.memory.rule_weight,
                "semantic_weight": self.memory.semantic_weight,
                "quality_weight": self.memory.quality_weight,
                "max_per_type": self.memory.max_per_type,
                "base_similarity_threshold": self.memory.base_similarity_threshold,
                "relationship_similarity_threshold": self.memory.relationship_similarity_threshold,
            },
        }


def build_default_cognitive_policy() -> CognitivePolicy:
    return CognitivePolicy()
