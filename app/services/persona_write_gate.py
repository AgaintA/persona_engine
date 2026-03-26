"""Write gate for persistent persona updates."""

from __future__ import annotations

from ..types.enums import RelationshipStage
from ..types.schemas import (
    PersonaUpdateInterpretation,
    PersonaWriteDecision,
    RelationshipDelta,
    RelationshipSnapshot,
    TraitDelta,
    TraitSnapshot,
)
from .cognitive_policy import CognitivePolicy, build_default_cognitive_policy


class PersonaWriteGate:
    """Authorize writes to persistent traits and relationship state."""

    def __init__(self, policy: CognitivePolicy | None = None):
        self.policy = policy or build_default_cognitive_policy()

    def decide(
        self,
        current_relationship: RelationshipSnapshot,
        interpretation: PersonaUpdateInterpretation,
        trait_delta: TraitDelta,
        relationship_delta: RelationshipDelta,
    ) -> PersonaWriteDecision:
        """Decide whether persistent traits/relationship may be written."""

        trait_values = trait_delta.model_dump()
        relationship_values = relationship_delta.model_dump()
        trait_magnitude = max(abs(value) for value in trait_values.values())
        relationship_magnitude = max(abs(value) for value in relationship_values.values())
        changed_trait_fields = [
            name
            for name, value in trait_values.items()
            if abs(value) >= self.policy.write_gate.minimum_delta_magnitude
        ]
        changed_relationship_fields = [
            name
            for name, value in relationship_values.items()
            if abs(value) >= self.policy.write_gate.minimum_delta_magnitude
        ]

        allow_relationship_update = False
        allow_trait_update = False
        rationale = "persistent write blocked by default"
        trace = [
            f"interpretation={interpretation.category}",
            f"confidence={interpretation.confidence:.3f}",
            f"trait_magnitude={trait_magnitude:.3f}",
            f"relationship_magnitude={relationship_magnitude:.3f}",
            f"relationship_stage={current_relationship.stage.value}",
            f"relationship_safety={current_relationship.safety}",
        ]
        thresholds = {
            "persistent_interpretation_threshold": self.policy.write_gate.persistent_interpretation_threshold,
            "trait_write_confidence_threshold": self.policy.write_gate.trait_write_confidence_threshold,
            "minimum_delta_magnitude": self.policy.write_gate.minimum_delta_magnitude,
        }

        if interpretation.category == "relationship_consistent_shaping":
            allow_relationship_update = (
                interpretation.confidence >= self.policy.write_gate.persistent_interpretation_threshold
                and relationship_magnitude >= self.policy.write_gate.minimum_delta_magnitude
            )
            trace.append(
                "relationship_gate="
                f"{str(interpretation.confidence >= self.policy.write_gate.persistent_interpretation_threshold).lower()}"
                f"/{str(relationship_magnitude >= self.policy.write_gate.minimum_delta_magnitude).lower()}"
            )
            allow_trait_update = (
                interpretation.confidence >= self.policy.write_gate.trait_write_confidence_threshold
                and trait_magnitude >= self.policy.write_gate.minimum_delta_magnitude
                and (
                    current_relationship.stage != RelationshipStage.INIT
                    or current_relationship.safety >= self.policy.write_gate.initial_trait_write_safety_floor
                )
            )
            trace.append(
                "trait_gate="
                f"{str(interpretation.confidence >= self.policy.write_gate.trait_write_confidence_threshold).lower()}"
                f"/{str(trait_magnitude >= self.policy.write_gate.minimum_delta_magnitude).lower()}"
                f"/{str(current_relationship.stage != RelationshipStage.INIT or current_relationship.safety >= self.policy.write_gate.initial_trait_write_safety_floor).lower()}"
            )
            rationale = "relationship-consistent shaping passed mediated write gate"
        elif interpretation.category == "transient_influence":
            rationale = "signals treated as short-term influence only"
            trace.append("blocked=transient_influence")
        elif interpretation.category == "unknown_ambiguous":
            rationale = "ambiguous shaping evidence blocked from persistent rewrite"
            trace.append("blocked=unknown_ambiguous")

        trace.append(f"allow_trait_update={str(allow_trait_update).lower()}")
        trace.append(f"allow_relationship_update={str(allow_relationship_update).lower()}")

        return PersonaWriteDecision(
            allow_trait_update=allow_trait_update,
            allow_relationship_update=allow_relationship_update,
            blocked_traits=[] if allow_trait_update else changed_trait_fields,
            blocked_relationship_fields=[] if allow_relationship_update else changed_relationship_fields,
            rationale=rationale,
            interpretation_category=interpretation.category,
            trait_magnitude=trait_magnitude,
            relationship_magnitude=relationship_magnitude,
            thresholds=thresholds,
            decision_trace=trace,
        )

    def enforce(
        self,
        current_traits: TraitSnapshot,
        proposed_traits: TraitSnapshot,
        current_relationship: RelationshipSnapshot,
        proposed_relationship: RelationshipSnapshot,
        trait_delta: TraitDelta,
        relationship_delta: RelationshipDelta,
        decision: PersonaWriteDecision,
    ) -> tuple[TraitSnapshot, RelationshipSnapshot, TraitDelta, RelationshipDelta]:
        """Apply write decision to persistent outputs."""

        effective_traits = proposed_traits
        effective_relationship = proposed_relationship
        effective_trait_delta = trait_delta
        effective_relationship_delta = relationship_delta

        if not decision.allow_trait_update:
            effective_traits = current_traits.model_copy(deep=True)
            effective_trait_delta = TraitDelta()

        if not decision.allow_relationship_update:
            effective_relationship = current_relationship.model_copy(deep=True)
            effective_relationship_delta = RelationshipDelta()

        return (
            effective_traits,
            effective_relationship,
            effective_trait_delta,
            effective_relationship_delta,
        )
