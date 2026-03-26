"""Runtime orchestrator for the persona engine."""

from __future__ import annotations

from typing import Optional

from ..constants import MEMORY_REPEATED_PATTERN_COUNT
from ..plugins import PluginManager
from ..repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from ..time_utils import utc_now
from ..types.schemas import AgentProfile, TraitSnapshot, TurnRequest, TurnResponse
from .behavior_policy_engine import BehaviorPolicyEngine
from .cognitive_policy import CognitivePolicy, build_default_cognitive_policy
from .drift_detector import DriftDetector
from .emotional_contagion import EmotionalContagion
from .event_detector import EventDetector
from .evolution_engine import EvolutionEngine
from .input_analyzer import InputAnalyzer
from .memory_engine import MemoryEngine
from .memory_enhancer import MemoryEnhancer
from .persona_update_interpreter import PersonaUpdateInterpreter
from .persona_write_gate import PersonaWriteGate
from .post_processor import PostProcessor
from .preference_engine import PreferenceEngine
from .prompt_composer import PromptComposer
from .state_engine import StateEngine
from .style_analyzer import StyleAnalyzer


class RuntimeOrchestrator:
    """Coordinate analysis, retrieval, generation, and persistence."""

    def __init__(
        self,
        agent_repo: InMemoryAgentRepository,
        memory_repo: InMemoryMemoryRepository,
        event_repo: InMemoryEventRepository,
        signal_repo: InMemorySignalRepository,
        llm_client=None,
        plugin_manager: PluginManager | None = None,
        cognitive_policy: CognitivePolicy | None = None,
    ):
        self.agent_repo = agent_repo
        self.memory_repo = memory_repo
        self.event_repo = event_repo
        self.signal_repo = signal_repo

        self.cognitive_policy = cognitive_policy or build_default_cognitive_policy()

        self.input_analyzer = InputAnalyzer(llm_client)
        self.event_detector = EventDetector()
        self.state_engine = StateEngine()
        self.memory_engine = MemoryEngine(policy=self.cognitive_policy)
        self.policy_engine = BehaviorPolicyEngine()
        self.prompt_composer = PromptComposer()
        self.evolution_engine = EvolutionEngine()
        self.post_processor = PostProcessor()

        self.drift_detector = DriftDetector()
        self.emotional_contagion = EmotionalContagion(contagion_strength=0.4)
        self.memory_enhancer = MemoryEnhancer()
        self.persona_update_interpreter = PersonaUpdateInterpreter(policy=self.cognitive_policy)
        self.persona_write_gate = PersonaWriteGate(policy=self.cognitive_policy)
        self.preference_engine = PreferenceEngine()
        self.style_analyzer = StyleAnalyzer()
        self.plugin_manager = plugin_manager or PluginManager()

        self.llm_client = llm_client

    def process_turn(self, request: TurnRequest, debug: bool = False) -> TurnResponse:
        plugin_trace = {
            "before_input_analyze": [],
            "before_prompt_compose": [],
            "after_response": [],
            "before_persist_persona": [],
        }
        ritual_evidence = request.metadata.get("ritual_evidence") if request.metadata else None

        profile = self.agent_repo.get(request.agent_id)
        if not profile:
            profile = self.agent_repo.create(request.agent_id, request.user_id)
        profile.meta.cognitive_profile = self.cognitive_policy.profile_name
        profile_before_turn = profile.model_dump(mode="json")

        request, plugin_trace["before_input_analyze"] = self.plugin_manager.run_before_input_analyze(
            request=request,
            profile=profile,
        )

        turn_count = profile.meta.total_turns + 1
        history_payload = [message.model_dump() for message in request.history]
        signal = self.input_analyzer.analyze(
            user_input=request.user_input,
            agent_id=request.agent_id,
            history=history_payload,
            turn_count=turn_count,
        )

        contagion_effect = self.emotional_contagion.apply_contagion(
            current_mood=profile.current_state.mood,
            user_emotion_valence=signal.emotion.valence,
            user_emotion_type=signal.emotion.primary,
            intensity=signal.emotion.intensity,
        )

        self.drift_detector.add_signal(
            {
                "shaping_signals": signal.shaping_signals.model_dump(),
                "turn": turn_count,
            }
        )
        drift_strengths = self.drift_detector.detect_drift()
        drift_summary = self.drift_detector.get_drift_summary()

        ritual_event_candidate = request.metadata.get("ritual_event_candidate") if request.metadata else None
        events = self.event_detector.detect(
            signal=signal,
            profile=profile,
            history=history_payload,
            ritual_evidence=ritual_event_candidate,
        )
        for event in events:
            self.memory_enhancer.record_event(
                event_type=event.event_type.value,
                salience=event.salience,
                impact=event.impact.model_dump(),
            )

        new_state = self.state_engine.update(
            current_state=profile.current_state,
            signal=signal,
        )
        if contagion_effect:
            if "energy_delta" in contagion_effect:
                new_state.energy = max(20, min(100, new_state.energy + contagion_effect["energy_delta"]))
            if "closeness_delta" in contagion_effect:
                new_state.closeness = max(10, min(95, new_state.closeness + contagion_effect["closeness_delta"]))

        updated_preferences = self.preference_engine.update(
            current_preferences=profile.preference_profile,
            signal=signal,
            events=events,
            relationship=profile.relationship,
            current_state=new_state,
        )

        available_memories = self.memory_repo.list_by_agent(request.agent_id)
        relevant_memories = self.memory_engine.retrieve(
            agent_id=request.agent_id,
            signal=signal,
            available_memories=available_memories,
        )
        available_memory_map = {memory.memory_id: memory for memory in available_memories}
        for memory_id in self.memory_engine.get_last_cached_memory_ids():
            cached_memory = available_memory_map.get(memory_id)
            if cached_memory:
                self.memory_repo.update(cached_memory)
        for memory in self.memory_engine.reactivate_memories(relevant_memories):
            self.memory_repo.update(memory)

        persistent_narrative = self.memory_enhancer.get_persistent_narrative()

        policy = self.policy_engine.generate(
            traits=profile.traits,
            relationship=profile.relationship,
            current_state=new_state,
            preferences=updated_preferences,
            signal=signal,
        )

        self.style_analyzer.add_message(request.user_input, signal.model_dump())
        user_style = self.style_analyzer.analyze_style()
        style_description = self.style_analyzer.get_style_description()

        prompt = self.prompt_composer.compose(
            profile=profile,
            policy=policy,
            memories=relevant_memories,
            user_input=request.user_input,
            ritual_evidence=ritual_evidence,
        )
        if drift_summary and "正在" in drift_summary:
            prompt += f"\n\n[系统提示: {drift_summary}]"
        if persistent_narrative:
            prompt += f"\n\n[关系背景: {persistent_narrative}]"
        if style_description and len(self.style_analyzer.history) >= 3:
            prompt += f"\n\n[用户风格: {style_description}]"

        plugin_sections, plugin_trace["before_prompt_compose"] = self.plugin_manager.run_before_prompt_compose(
            request=request,
            profile=profile,
            signal=signal,
            policy=policy,
            memories=relevant_memories,
            prompt=prompt,
        )
        if plugin_sections:
            prompt += "\n\n" + "\n\n".join(section for section in plugin_sections if section)

        if self.llm_client:
            response_text = self.llm_client.generate(prompt)
        else:
            response_text = "我正在思考如何回应你..."

        response_text = self.post_processor.process(
            response=response_text,
            profile=profile,
            signal=signal,
        )

        if contagion_effect and contagion_effect.get("mood_shift"):
            empathy = self.emotional_contagion.get_empathy_response(
                signal.emotion.valence,
                signal.emotion.primary,
            )
            if empathy and empathy not in response_text:
                response_text = f"{empathy} {response_text}"

        if len(self.style_analyzer.history) >= 2:
            response_text = self.style_analyzer.adapt_response_style(response_text, user_style)

        response_text, plugin_trace["after_response"] = self.plugin_manager.run_after_response(
            response_text=response_text,
            request=request,
            profile=profile,
            signal=signal,
            policy=policy,
            memories=relevant_memories,
        )

        long_term_signals = self.signal_repo.compute_long_term_signals(request.agent_id)
        recent_trend = self.signal_repo.compute_recent_trend(request.agent_id)

        boosted_traits = profile.traits.model_dump()
        for trait_name in boosted_traits:
            boost = self.memory_enhancer.calculate_memory_boost(trait_name)
            if boost > 0:
                boosted_traits[trait_name] = min(100, int(boosted_traits[trait_name] + boost * 10))
        boosted_trait_snapshot = TraitSnapshot(**boosted_traits)

        new_traits, trait_delta = self.evolution_engine.update_traits(
            current_traits=boosted_trait_snapshot,
            signal=signal,
            events=events,
            long_term_signals=long_term_signals,
            recent_trend=recent_trend,
        )
        new_relationship, relationship_delta = self.evolution_engine.update_relationship(
            current_relationship=profile.relationship,
            signal=signal,
            events=events,
        )

        interpretation = self.persona_update_interpreter.interpret(
            profile=profile,
            signal=signal,
            events=events,
            drift_strengths=drift_strengths,
            ritual_evidence=ritual_evidence,
        )
        write_decision = self.persona_write_gate.decide(
            current_relationship=profile.relationship,
            interpretation=interpretation,
            trait_delta=trait_delta,
            relationship_delta=relationship_delta,
        )
        write_decision, plugin_trace["before_persist_persona"] = self.plugin_manager.run_before_persist_persona(
            decision=write_decision,
            trait_delta=trait_delta,
            relationship_delta=relationship_delta,
            request=request,
            profile=profile,
            signal=signal,
            interpretation=interpretation,
        )

        new_traits, new_relationship, trait_delta, relationship_delta = self.persona_write_gate.enforce(
            current_traits=profile.traits,
            proposed_traits=new_traits,
            current_relationship=profile.relationship,
            proposed_relationship=new_relationship,
            trait_delta=trait_delta,
            relationship_delta=relationship_delta,
            decision=write_decision,
        )

        profile.traits = new_traits
        profile.relationship = new_relationship
        profile.current_state = new_state
        profile.preference_profile = updated_preferences
        profile.meta.total_turns = turn_count
        profile.meta.last_active_at = utc_now()
        self.agent_repo.update(profile)
        profile_after_turn = profile.model_dump(mode="json")

        self.signal_repo.create(signal)
        for event in events:
            self.event_repo.create(event)

        should_write = self.memory_engine.should_write(
            signal=signal,
            events=events,
            trait_delta=trait_delta.model_dump(),
            relationship_delta=relationship_delta.model_dump(),
            recent_memory_count=len(
                self.memory_repo.list_by_agent(
                    request.agent_id,
                    memory_type=None,
                    limit=MEMORY_REPEATED_PATTERN_COUNT,
                )
            ),
        )

        new_memories = []
        updated_memories = []
        if should_write:
            memory_candidates = self.memory_engine.create_candidates(
                agent_id=request.agent_id,
                signal=signal,
                events=events,
                trait_delta=trait_delta.model_dump(),
                relationship_delta=relationship_delta.model_dump(),
            )
            create_memories, merge_updates = self.memory_engine.govern_candidates(
                agent_id=request.agent_id,
                candidates=memory_candidates,
                existing_memories=self.memory_repo.list_by_agent(request.agent_id, limit=200),
            )
            for memory in merge_updates:
                self.memory_repo.update(memory)
                updated_memories.append(memory)
            for memory in create_memories:
                self.memory_repo.create(memory)
                new_memories.append(memory)

        debug_info = None
        if debug:
            debug_info = {
                "signal": signal.model_dump(),
                "events": [event.model_dump() for event in events],
                "behavior_policy": policy.model_dump(),
                "selected_memories": [memory.model_dump() for memory in relevant_memories],
                "memory_retrieval_trace": [
                    trace.model_dump(mode="json")
                    for trace in self.memory_engine.get_last_retrieval_trace()
                ],
                "trait_delta": trait_delta.model_dump(),
                "relationship_delta": relationship_delta.model_dump(),
                "updated_traits": new_traits.model_dump(),
                "updated_relationship": new_relationship.model_dump(),
                "updated_preferences": updated_preferences.model_dump(),
                "new_memories": [memory.model_dump() for memory in new_memories],
                "updated_memories": [memory.model_dump() for memory in updated_memories],
                "memory_write_trace": [
                    trace.model_dump(mode="json")
                    for trace in self.memory_engine.get_last_write_trace()
                ],
                "drift_summary": drift_summary,
                "drift_strengths": drift_strengths,
                "contagion_effect": contagion_effect,
                "persistent_narrative": persistent_narrative,
                "ritual_evidence": ritual_evidence,
                "persona_update_interpretation": interpretation.model_dump(),
                "persona_write_decision": write_decision.model_dump(),
                "cognitive_policy": self.cognitive_policy.to_debug_dict(),
                "user_style": user_style,
                "plugin_trace": plugin_trace,
                "request_metadata": request.metadata,
                "profile_before_turn": profile_before_turn,
                "profile_after_turn": profile_after_turn,
                "turn_profile_diff": self._build_profile_diff(
                    profile_before_turn,
                    profile_after_turn,
                ),
            }

        return TurnResponse(
            response_text=response_text,
            agent_id=request.agent_id,
            turn_id=signal.turn_id,
            debug=debug_info,
        )

    def reset_agent(self, agent_id: str) -> Optional[AgentProfile]:
        profile = self.agent_repo.reset(agent_id)
        if profile:
            self.memory_repo.delete_by_agent(agent_id)
            self.event_repo.delete_by_agent(agent_id)
            self.signal_repo.delete_by_agent(agent_id)

            self.drift_detector = DriftDetector()
            self.emotional_contagion = EmotionalContagion(contagion_strength=0.4)
            self.memory_enhancer = MemoryEnhancer()
            self.memory_engine = MemoryEngine(policy=self.cognitive_policy)
            self.persona_update_interpreter = PersonaUpdateInterpreter(policy=self.cognitive_policy)
            self.persona_write_gate = PersonaWriteGate(policy=self.cognitive_policy)
            self.preference_engine = PreferenceEngine()
            self.style_analyzer = StyleAnalyzer()
        return profile

    def _build_profile_diff(self, before: dict, after: dict) -> dict:
        diff = {
            "traits": {},
            "relationship": {},
            "current_state": {},
        }

        for section in ("traits", "relationship", "current_state"):
            before_section = before.get(section, {})
            after_section = after.get(section, {})
            for key, before_value in before_section.items():
                after_value = after_section.get(key)
                if after_value != before_value:
                    diff[section][key] = {
                        "before": before_value,
                        "after": after_value,
                    }

        return diff
