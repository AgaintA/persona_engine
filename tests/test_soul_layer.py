"""Tests for emotional residue and micro-initiative policy."""

from app.services.behavior_policy_engine import BehaviorPolicyEngine
from app.services.preference_engine import PreferenceEngine
from app.services.prompt_composer import PromptComposer
from app.services.state_engine import StateEngine
from app.types.enums import EmotionalValence, FocusMode, Mood, ResponseLength
from app.types.schemas import (
    AgentProfile,
    BehaviorPolicy,
    Emotion,
    InteractionSignal,
    RelationshipSnapshot,
    ShapingSignals,
    TraitSnapshot,
)


class TestSoulLayer:
    def test_state_engine_builds_emotional_residue_and_anchor(self):
        engine = StateEngine()
        current = AgentProfile(agent_id="agent_soul", user_id="user_soul").current_state
        current.warm_residue = 14
        current.guarded_residue = 12
        current.initiative_charge = 20
        current.unresolved_pull = 15
        current.focus_mode = FocusMode.ASSIST

        signal = InteractionSignal(
            turn_id="turn_soul_1",
            agent_id="agent_soul",
            user_input="I want to talk honestly and keep building this with you.",
            semantic_topic=["relationship", "disclosure"],
            emotion=Emotion(
                primary="vulnerable",
                intensity=0.74,
                valence=EmotionalValence.NEUTRAL_POSITIVE,
            ),
            shaping_signals=ShapingSignals(
                emotional_disclosure=0.78,
                co_creation_intent=0.82,
                acceptance_of_difference=0.63,
                boundary_respect=0.58,
                repair_attempt=0.52,
            ),
        )

        updated = engine.update(current, signal)

        assert updated.warm_residue > current.warm_residue
        assert updated.initiative_charge > current.initiative_charge
        assert updated.unresolved_pull > current.unresolved_pull
        assert updated.lingering_anchor in {"repair", "relationship", "disclosure"}
        assert updated.focus_mode in {FocusMode.COMFORT, FocusMode.REFLECT, FocusMode.CO_CREATE}

    def test_behavior_policy_uses_residue_for_micro_initiative(self):
        engine = BehaviorPolicyEngine()
        traits = TraitSnapshot(initiative=64, reflectiveness=70, depth_preference=68, expressiveness=61)
        relationship = RelationshipSnapshot(intimacy=48, shared_worldness=52, safety=61)
        current_state = AgentProfile(agent_id="agent_policy", user_id="user_policy").current_state
        preferences = AgentProfile(agent_id="agent_policy", user_id="user_policy").preference_profile
        preferences.shared_ritual = 64
        preferences.reflective_depth = 71
        preferences.autonomous_presence = 68
        current_state.mood = Mood.SOFTENED
        current_state.warm_residue = 72
        current_state.guarded_residue = 14
        current_state.initiative_charge = 68
        current_state.unresolved_pull = 76
        current_state.lingering_anchor = "relationship"

        signal = InteractionSignal(
            turn_id="turn_policy_1",
            agent_id="agent_policy",
            user_input="I still want to understand what this means between us.",
            semantic_topic=["relationship"],
            emotion=Emotion(primary="curious", intensity=0.66, valence=EmotionalValence.NEUTRAL_POSITIVE),
            shaping_signals=ShapingSignals(
                emotional_disclosure=0.52,
                co_creation_intent=0.58,
                acceptance_of_difference=0.45,
            ),
        )

        policy = engine.generate(traits, relationship, current_state, preferences, signal)

        assert policy.response_length in {ResponseLength.MEDIUM_LONG, ResponseLength.LONG}
        assert policy.proactive_extension > 55
        assert policy.emotional_echo > 50
        assert policy.micro_initiative > 55
        assert policy.subtext_level > 35
        assert policy.lingering_anchor == "relationship"
        assert policy.yearning_thread in {"relationship", "reflection"}
        assert policy.spontaneous_mode in {"soft_follow_up", "gentle_memory_pull", "tiny_preference"}

    def test_preference_engine_accumulates_soft_preferences(self):
        engine = PreferenceEngine()
        current = AgentProfile(agent_id="agent_pref", user_id="user_pref").preference_profile
        state = AgentProfile(agent_id="agent_pref", user_id="user_pref").current_state
        state.warm_residue = 62

        signal = InteractionSignal(
            turn_id="turn_pref_1",
            agent_id="agent_pref",
            user_input="I like that you keep your own view and still stay gentle.",
            semantic_topic=["relationship"],
            emotion=Emotion(primary="warm", intensity=0.6, valence=EmotionalValence.POSITIVE),
            shaping_signals=ShapingSignals(
                acceptance_of_difference=0.72,
                repair_attempt=0.55,
                boundary_respect=0.6,
                co_creation_intent=0.52,
            ),
        )

        updated = engine.update(
            current_preferences=current,
            signal=signal,
            events=[],
            relationship=RelationshipSnapshot(shared_worldness=38, ritual_density=24),
            current_state=state,
        )

        assert updated.honest_difference > current.honest_difference
        assert updated.gentle_repair > current.gentle_repair
        assert updated.shared_ritual > current.shared_ritual
        assert updated.autonomous_presence > current.autonomous_presence

    def test_prompt_composer_exposes_soul_policy_fields(self):
        composer = PromptComposer()
        profile = AgentProfile(agent_id="agent_prompt", user_id="user_prompt")
        profile.current_state.warm_residue = 66
        profile.current_state.guarded_residue = 14
        profile.current_state.initiative_charge = 58
        profile.current_state.unresolved_pull = 62
        profile.current_state.lingering_anchor = "disclosure"
        profile.preference_profile.reflective_depth = 68
        profile.preference_profile.shared_ritual = 61

        policy = BehaviorPolicy(
            turn_id="turn_prompt_1",
            emotional_echo=73,
            micro_initiative=69,
            subtext_level=58,
            lingering_anchor="disclosure",
            yearning_thread="disclosure",
            spontaneous_mode="soft_follow_up",
        )

        prompt = composer.compose(
            profile=profile,
            policy=policy,
            memories=[],
            user_input="Tell me what stayed with you from earlier.",
        )

        assert "warm_residue" in prompt
        assert "micro_initiative" in prompt
        assert "subtext_level" in prompt
        assert "lingering_anchor: disclosure" in prompt
        assert "shared_ritual" in prompt
        assert "spontaneous_mode: soft_follow_up" in prompt
