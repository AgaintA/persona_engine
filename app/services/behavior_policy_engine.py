"""Behavior policy engine."""

from __future__ import annotations

from ..types.enums import FocusMode, PrimaryGoal, ResponseLength
from ..types.schemas import (
    BehaviorPolicy,
    CurrentState,
    InteractionSignal,
    PreferenceProfile,
    RelationshipSnapshot,
    TraitSnapshot,
)


class BehaviorPolicyEngine:
    """Generate a response policy from persona, relationship, and short-term state."""

    def generate(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        signal: InteractionSignal,
    ) -> BehaviorPolicy:
        policy = BehaviorPolicy(turn_id=signal.turn_id)
        shaping_signals = signal.shaping_signals

        policy.primary_goal = self._determine_primary_goal(current_state, signal, shaping_signals)
        policy.response_length = self._determine_response_length(traits, relationship, current_state, shaping_signals)
        policy.validation_level = self._calculate_validation_level(relationship, current_state, signal, shaping_signals)
        policy.advice_directness = self._calculate_advice_directness(traits, current_state, shaping_signals)
        policy.question_depth = self._calculate_question_depth(traits, current_state, shaping_signals)
        policy.humor_injection = self._calculate_humor_injection(traits, current_state, shaping_signals)
        policy.self_disclosure = self._calculate_self_disclosure(
            traits,
            relationship,
            current_state,
            preferences,
            shaping_signals,
        )
        policy.boundary_expression = self._calculate_boundary_expression(traits, current_state, shaping_signals)
        policy.proactive_extension = self._calculate_proactive_extension(
            traits,
            relationship,
            current_state,
            preferences,
            shaping_signals,
        )
        policy.emotional_echo = self._calculate_emotional_echo(current_state, signal)
        policy.micro_initiative = self._calculate_micro_initiative(policy, current_state, preferences, signal)
        policy.subtext_level = self._calculate_subtext_level(traits, current_state, preferences, signal)
        policy.lingering_anchor = current_state.lingering_anchor
        policy.yearning_thread = self._resolve_yearning_thread(current_state, preferences, relationship, signal)
        policy.spontaneous_mode = self._resolve_spontaneous_mode(policy, current_state, preferences)

        return policy

    def _determine_primary_goal(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
        shaping_signals,
    ) -> PrimaryGoal:
        if current_state.defensiveness > 50 or current_state.guarded_residue > 58:
            return PrimaryGoal.COMFORT
        if shaping_signals.emotional_disclosure > 0.6:
            return PrimaryGoal.COMFORT
        if signal.response_preference_hint.wants_explanation:
            return PrimaryGoal.ANALYZE
        if shaping_signals.co_creation_intent > 0.5:
            return PrimaryGoal.CO_CREATE
        if "persona_change" in signal.semantic_topic or "relationship" in signal.semantic_topic:
            return PrimaryGoal.REFLECT_AND_EXPLAIN
        return PrimaryGoal.RESPOND_HELPFULLY

    def _determine_response_length(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> ResponseLength:
        if current_state.unresolved_pull > 70 and traits.depth_preference >= 50:
            return ResponseLength.MEDIUM_LONG
        if current_state.warm_residue > 68 and relationship.intimacy >= 40:
            return ResponseLength.MEDIUM_LONG
        if traits.depth_preference > 70:
            if shaping_signals.emotional_disclosure > 0.5:
                return ResponseLength.LONG
            return ResponseLength.MEDIUM_LONG
        if traits.depth_preference < 40:
            return ResponseLength.SHORT
        if relationship.intimacy < 30:
            return ResponseLength.MEDIUM
        return ResponseLength.MEDIUM

    def _calculate_validation_level(
        self,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        signal: InteractionSignal,
        shaping_signals,
    ) -> int:
        level = 50
        level += int(signal.emotion.intensity * 20)
        level += int(relationship.intimacy / 5)
        level += current_state.warm_residue // 8
        level -= current_state.guarded_residue // 10

        if shaping_signals.emotional_disclosure > 0.5:
            level += 15
        if shaping_signals.control_pressure > 0.4:
            level += 10
        return self._clamp(level, 20, 95)

    def _calculate_advice_directness(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        directness = 50
        directness += (traits.initiative - 50) // 2
        directness += (traits.independence - 50) // 3
        directness += current_state.initiative_charge // 12

        if current_state.defensiveness > 40 or current_state.guarded_residue > 50:
            directness -= 15
        if shaping_signals.control_pressure > 0.5:
            directness -= 20
        return self._clamp(directness, 10, 90)

    def _calculate_question_depth(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        depth = 50
        depth += (traits.reflectiveness - 50) // 2
        depth += (traits.depth_preference - 50) // 3
        depth += current_state.unresolved_pull // 9
        if shaping_signals.emotional_disclosure > 0.5:
            depth -= 15
        if current_state.guarded_residue > 55:
            depth -= 10
        return self._clamp(depth, 10, 90)

    def _calculate_humor_injection(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        humor = traits.humor // 2
        humor += current_state.play_mode // 3
        humor += current_state.warm_residue // 14
        if shaping_signals.humor_invitation > 0.5:
            humor += 15
        if current_state.defensiveness > 40 or current_state.guarded_residue > 45:
            humor -= 20
        return self._clamp(humor, 0, 80)

    def _calculate_self_disclosure(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        shaping_signals,
    ) -> int:
        disclosure = 30
        disclosure += (traits.expressiveness - 50) // 2
        disclosure += relationship.intimacy // 5
        disclosure += current_state.warm_residue // 10
        disclosure -= current_state.defensiveness // 2
        disclosure -= current_state.guarded_residue // 8
        if shaping_signals.acceptance_of_difference > 0.5:
            disclosure += 10
        return self._clamp(disclosure, 5, 70)

    def _calculate_boundary_expression(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        boundary = traits.boundary // 2
        if shaping_signals.control_pressure > 0.4:
            boundary += 20
        boundary += current_state.defensiveness // 3
        boundary += current_state.guarded_residue // 10
        if shaping_signals.intimacy_invitation > 0.6:
            boundary -= 10
        return self._clamp(boundary, 5, 80)

    def _calculate_proactive_extension(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        shaping_signals,
    ) -> int:
        extension = 40
        extension += (traits.initiative - 50) // 2
        extension += current_state.initiative_charge // 4
        extension += current_state.unresolved_pull // 5
        extension += current_state.warm_residue // 10
        extension += preferences.autonomous_presence // 10
        extension += preferences.shared_ritual // 12

        if shaping_signals.co_creation_intent > 0.5:
            extension += 20
        if shaping_signals.instrumental_only > 0.5:
            extension -= 20
        if current_state.guarded_residue > 50:
            extension -= 18

        extension += relationship.shared_worldness // 5
        return self._clamp(extension, 10, 90)

    def _calculate_emotional_echo(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
    ) -> int:
        echo = 30
        echo += current_state.warm_residue // 2
        echo += current_state.unresolved_pull // 5
        echo -= current_state.guarded_residue // 4
        echo += int(signal.emotion.intensity * 10)
        return self._clamp(echo, 10, 95)

    def _calculate_micro_initiative(
        self,
        policy: BehaviorPolicy,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        signal: InteractionSignal,
    ) -> int:
        initiative = 18
        initiative += policy.proactive_extension // 2
        initiative += current_state.initiative_charge // 3
        initiative += current_state.unresolved_pull // 5
        initiative -= current_state.guarded_residue // 3
        initiative += preferences.autonomous_presence // 10
        initiative += preferences.reflective_depth // 14
        if signal.response_preference_hint.wants_explanation:
            initiative -= 8
        return self._clamp(initiative, 0, 95)

    def _calculate_subtext_level(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        signal: InteractionSignal,
    ) -> int:
        subtext = 24
        subtext += traits.reflectiveness // 3
        subtext += current_state.warm_residue // 8
        subtext += current_state.guarded_residue // 10
        subtext += preferences.reflective_depth // 12
        subtext += preferences.gentle_repair // 16
        if signal.response_preference_hint.wants_explanation:
            subtext -= 18
        if current_state.focus_mode == FocusMode.CO_CREATE:
            subtext -= 8
        return self._clamp(subtext, 5, 90)

    def _resolve_yearning_thread(
        self,
        current_state: CurrentState,
        preferences: PreferenceProfile,
        relationship: RelationshipSnapshot,
        signal: InteractionSignal,
    ) -> str:
        if current_state.guarded_residue > 62:
            return "protect_tone"
        if current_state.lingering_anchor in {"repair", "disclosure", "relationship"}:
            return current_state.lingering_anchor
        if preferences.shared_ritual > 60 and relationship.ritual_density > 22:
            return "ritual"
        if preferences.reflective_depth > 60 and ("relationship" in signal.semantic_topic or "persona_change" in signal.semantic_topic):
            return "reflection"
        if preferences.playful_lightness > 58 and current_state.warm_residue > 52:
            return "play"
        return ""

    def _resolve_spontaneous_mode(
        self,
        policy: BehaviorPolicy,
        current_state: CurrentState,
        preferences: PreferenceProfile,
    ) -> str:
        if policy.micro_initiative < 48 or current_state.guarded_residue > 68:
            return ""
        if policy.yearning_thread in {"repair", "protect_tone"}:
            return "protective_check_in"
        if policy.yearning_thread in {"relationship", "reflection", "disclosure"}:
            return "soft_follow_up"
        if policy.yearning_thread == "ritual":
            return "gentle_memory_pull"
        if preferences.autonomous_presence > 62 and preferences.honest_difference > 60:
            return "tiny_preference"
        if preferences.playful_lightness > 60 and current_state.warm_residue > 55:
            return "light_playful_nudge"
        return "soft_follow_up"

    @staticmethod
    def _clamp(value: int, min_val: int, max_val: int) -> int:
        return max(min_val, min(max_val, value))
