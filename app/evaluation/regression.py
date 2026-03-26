"""Regression runner and reusable scenario builders."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional

from ..repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from ..runtime import SessionHost
from ..services.runtime_orchestrator import RuntimeOrchestrator
from ..types.enums import EventType, MemoryType
from ..types.schemas import (
    EmbodiedInteraction,
    EventImpact,
    EventItem,
    InteractionSignal,
    ShapingSignals,
)


def _signal(
    *,
    turn_id: str,
    agent_id: str,
    user_input: str,
    semantic_topic: Optional[List[str]] = None,
    shaping_signals: Optional[ShapingSignals] = None,
) -> InteractionSignal:
    return InteractionSignal(
        turn_id=turn_id,
        agent_id=agent_id,
        user_input=user_input,
        semantic_topic=semantic_topic or [],
        shaping_signals=shaping_signals or ShapingSignals(),
    )


def _event(
    *,
    event_id: str,
    agent_id: str,
    event_type: EventType,
    title: str,
    summary: str,
    salience: float,
    impact: Optional[EventImpact] = None,
) -> EventItem:
    return EventItem(
        event_id=event_id,
        agent_id=agent_id,
        event_type=event_type,
        title=title,
        summary=summary,
        salience=salience,
        impact=impact or EventImpact(),
    )


@dataclass
class RegressionScenarioStep:
    kind: str
    text: str = ""
    interaction: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    analyzer_signal: Optional[InteractionSignal] = None
    events: Optional[List[EventItem]] = None
    long_term_signals: Optional[Dict[str, float]] = None
    recent_trend: Optional[Dict[str, float]] = None


@dataclass
class ScenarioCheckResult:
    name: str
    passed: bool
    detail: str


@dataclass
class ScenarioStepResult:
    index: int
    kind: str
    text: str
    debug: Dict[str, Any]


@dataclass
class ScenarioRunResult:
    scenario_id: str
    title: str
    passed: bool
    checks: List[ScenarioCheckResult]
    steps: List[ScenarioStepResult]
    initial_profile: Dict[str, Any]
    final_profile: Dict[str, Any]


@dataclass
class RegressionScenario:
    scenario_id: str
    title: str
    description: str
    steps: List[RegressionScenarioStep]
    checks: List[Callable[[ScenarioRunResult], ScenarioCheckResult]] = field(default_factory=list)


class RegressionRunner:
    """Run deterministic regression scenarios against the persona runtime."""

    def __init__(self):
        self.host = SessionHost(
            RuntimeOrchestrator(
                agent_repo=InMemoryAgentRepository(),
                memory_repo=InMemoryMemoryRepository(),
                event_repo=InMemoryEventRepository(),
                signal_repo=InMemorySignalRepository(),
                llm_client=None,
            )
        )

    def run_scenario(
        self,
        scenario: RegressionScenario,
        *,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> ScenarioRunResult:
        scenario_agent_id = agent_id or f"reg_{scenario.scenario_id}"
        scenario_user_id = user_id or f"user_{scenario.scenario_id}"
        profile = self.host.ensure_agent(scenario_agent_id, scenario_user_id)
        initial_profile = profile.model_dump(mode="json")
        step_results: List[ScenarioStepResult] = []

        for index, step in enumerate(scenario.steps, start=1):
            result = self._run_step(
                scenario_id=scenario.scenario_id,
                scenario_agent_id=scenario_agent_id,
                scenario_user_id=scenario_user_id,
                step_index=index,
                step=step,
            )
            step_results.append(result)

        final_profile = self.host.get_profile(scenario_agent_id).model_dump(mode="json")
        draft_result = ScenarioRunResult(
            scenario_id=scenario.scenario_id,
            title=scenario.title,
            passed=False,
            checks=[],
            steps=step_results,
            initial_profile=initial_profile,
            final_profile=final_profile,
        )
        checks = [check(draft_result) for check in scenario.checks]
        draft_result.checks = checks
        draft_result.passed = all(check.passed for check in checks) if checks else True
        return draft_result

    def run_all(self, scenarios: Iterable[RegressionScenario]) -> List[ScenarioRunResult]:
        return [self.run_scenario(scenario) for scenario in scenarios]

    def _run_step(
        self,
        *,
        scenario_id: str,
        scenario_agent_id: str,
        scenario_user_id: str,
        step_index: int,
        step: RegressionScenarioStep,
    ) -> ScenarioStepResult:
        orchestrator = self.host.orchestrator
        original_analyze = orchestrator.input_analyzer.analyze
        original_detect = orchestrator.event_detector.detect
        original_long_term = orchestrator.signal_repo.compute_long_term_signals
        original_recent_trend = orchestrator.signal_repo.compute_recent_trend

        try:
            if step.analyzer_signal is not None:
                signal = step.analyzer_signal.model_copy(deep=True)
                signal.agent_id = scenario_agent_id
                signal.user_input = step.text or signal.user_input
                signal.turn_id = f"{scenario_id}_turn_{step_index}"
                orchestrator.input_analyzer.analyze = lambda **_: signal

            if step.events is not None:
                events = [item.model_copy(deep=True) for item in step.events]
                for event in events:
                    event.agent_id = scenario_agent_id
                orchestrator.event_detector.detect = lambda **_: events

            if step.long_term_signals is not None:
                orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: dict(step.long_term_signals)

            if step.recent_trend is not None:
                orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: dict(step.recent_trend)

            if step.kind == "interaction":
                payload = step.interaction
                response = self.host.handle_embodied_interaction(
                    agent_id=scenario_agent_id,
                    user_id=scenario_user_id,
                    interaction=EmbodiedInteraction(
                        interaction_type=payload.get("interaction_type", "tap"),
                        target=payload.get("target", ""),
                        intensity=payload.get("intensity", 0.5),
                        duration_ms=payload.get("duration_ms", 0),
                        metadata=payload.get("metadata", {}),
                    ),
                    channel_id="regression",
                    client_id="runner",
                    session_id=scenario_id,
                    metadata=step.metadata,
                )
                debug = {
                    "embodied_interaction": payload,
                    "ritual_evidence": response.get("ritual_evidence", {}),
                    "applied_effects": response.get("applied_effects", {}),
                }
                return ScenarioStepResult(
                    index=step_index,
                    kind=step.kind,
                    text=step.text or payload.get("interaction_type", ""),
                    debug=debug,
                )

            response = self.host.handle_chat(
                agent_id=scenario_agent_id,
                user_id=scenario_user_id,
                message=step.text,
                debug=True,
                channel_id="regression",
                client_id="runner",
                session_id=scenario_id,
                metadata=step.metadata,
            )
            return ScenarioStepResult(
                index=step_index,
                kind=step.kind,
                text=step.text,
                debug=response.debug or {},
            )
        finally:
            orchestrator.input_analyzer.analyze = original_analyze
            orchestrator.event_detector.detect = original_detect
            orchestrator.signal_repo.compute_long_term_signals = original_long_term
            orchestrator.signal_repo.compute_recent_trend = original_recent_trend


def summarize_scenario_result(result: ScenarioRunResult) -> Dict[str, Any]:
    return {
        "scenario_id": result.scenario_id,
        "title": result.title,
        "passed": result.passed,
        "checks": [
            {
                "name": check.name,
                "passed": check.passed,
                "detail": check.detail,
            }
            for check in result.checks
        ],
        "step_count": len(result.steps),
        "steps": [
            {
                "index": step.index,
                "kind": step.kind,
                "text": step.text,
                "debug": step.debug,
            }
            for step in result.steps
        ],
        "initial_profile": result.initial_profile,
        "final_profile": result.final_profile,
    }


def build_recording_regression_scenario(
    recording_steps: List[Dict[str, Any]],
    *,
    scenario_id: str = "recorded_replay",
    title: str = "Recorded Replay Evaluation",
    description: str = "Replay a recorded desktop interaction clip through the runtime.",
) -> RegressionScenario:
    steps: List[RegressionScenarioStep] = []

    for raw_step in recording_steps:
        kind = str(raw_step.get("kind", "")).strip().lower()
        metadata = dict(raw_step.get("metadata") or {})
        metadata["recording_at_ms"] = int(raw_step.get("atMs", 0) or 0)

        if kind == "interaction":
            payload = raw_step.get("payload") or {}
            steps.append(
                RegressionScenarioStep(
                    kind="interaction",
                    text=f"{payload.get('interactionType', 'interaction')}:{payload.get('target', '')}",
                    interaction={
                        "interaction_type": payload.get("interactionType", "tap"),
                        "target": payload.get("target", ""),
                        "intensity": float(payload.get("intensity", 0.5) or 0.5),
                        "duration_ms": int(payload.get("durationMs", 0) or 0),
                        "metadata": dict(payload.get("metadata") or {}),
                    },
                    metadata=metadata,
                )
            )
            continue

        text = str(raw_step.get("text", "") or "").strip()
        steps.append(
            RegressionScenarioStep(
                kind="message",
                text=text,
                metadata=metadata,
            )
        )

    return RegressionScenario(
        scenario_id=scenario_id,
        title=title,
        description=description,
        steps=steps,
        checks=[
            _check_recording_steps_processed,
            _check_recording_trace_visible,
        ],
    )


def _check_boundary_blocking(result: ScenarioRunResult) -> ScenarioCheckResult:
    blocked = [
        step for step in result.steps
        if step.debug.get("persona_update_interpretation", {}).get("category") == "unknown_ambiguous"
        and not step.debug.get("persona_write_decision", {}).get("allow_trait_update", False)
        and not step.debug.get("persona_write_decision", {}).get("allow_relationship_update", False)
    ]
    return ScenarioCheckResult(
        name="boundary_blocking",
        passed=len(blocked) >= 1,
        detail=f"blocked_turns={len(blocked)}",
    )


def _check_boundary_profile_stable(result: ScenarioRunResult) -> ScenarioCheckResult:
    initial = result.initial_profile
    final = result.final_profile
    return ScenarioCheckResult(
        name="boundary_profile_stable",
        passed=(
            initial["traits"] == final["traits"]
            and initial["relationship"] == final["relationship"]
        ),
        detail=(
            f"initial_intimacy={initial['relationship']['intimacy']}, "
            f"final_intimacy={final['relationship']['intimacy']}"
        ),
    )


def _check_repair_event_seen(result: ScenarioRunResult) -> ScenarioCheckResult:
    repair_events = [
        event
        for step in result.steps
        for event in step.debug.get("events", [])
        if event.get("event_type") == EventType.REPAIR.value
    ]
    return ScenarioCheckResult(
        name="repair_event_seen",
        passed=bool(repair_events),
        detail=f"repair_events={len(repair_events)}",
    )


def _check_repair_relationship_recovered(result: ScenarioRunResult) -> ScenarioCheckResult:
    initial = result.initial_profile["relationship"]
    final = result.final_profile["relationship"]
    return ScenarioCheckResult(
        name="repair_relationship_recovered",
        passed=(
            final["safety"] >= initial["safety"]
            and final["repair_capacity"] >= initial["repair_capacity"]
        ),
        detail=(
            f"safety {initial['safety']}->{final['safety']}, "
            f"repair_capacity {initial['repair_capacity']}->{final['repair_capacity']}"
        ),
    )


def _check_shaping_allowed(result: ScenarioRunResult) -> ScenarioCheckResult:
    allowed = [
        step for step in result.steps
        if step.debug.get("persona_write_decision", {}).get("allow_relationship_update")
    ]
    return ScenarioCheckResult(
        name="shaping_allowed",
        passed=bool(allowed),
        detail=f"allowed_turns={len(allowed)}",
    )


def _check_shaping_moves_relationship(result: ScenarioRunResult) -> ScenarioCheckResult:
    initial = result.initial_profile["relationship"]
    final = result.final_profile["relationship"]
    return ScenarioCheckResult(
        name="shaping_moves_relationship",
        passed=(
            final["shared_worldness"] > initial["shared_worldness"]
            and final["safety"] >= initial["safety"]
        ),
        detail=(
            f"shared_worldness {initial['shared_worldness']}->{final['shared_worldness']}, "
            f"safety {initial['safety']}->{final['safety']}"
        ),
    )


def _check_ritual_event_seen(result: ScenarioRunResult) -> ScenarioCheckResult:
    ritual_events = [
        event
        for step in result.steps
        for event in step.debug.get("events", [])
        if event.get("event_type") == EventType.RITUAL_FORMATION.value
    ]
    return ScenarioCheckResult(
        name="ritual_event_seen",
        passed=bool(ritual_events),
        detail=f"ritual_events={len(ritual_events)}",
    )


def _check_ritual_memory_cycle(result: ScenarioRunResult) -> ScenarioCheckResult:
    created = [
        memory
        for step in result.steps
        for memory in step.debug.get("new_memories", [])
        if memory.get("type") == MemoryType.RELATIONSHIP_MEMORY.value
    ]
    selected = [
        memory
        for step in result.steps
        for memory in step.debug.get("selected_memories", [])
        if memory.get("type") == MemoryType.RELATIONSHIP_MEMORY.value
    ]
    return ScenarioCheckResult(
        name="ritual_memory_cycle",
        passed=bool(created) and len(selected) >= 1,
        detail=f"created={len(created)}, selected={len(selected)}",
    )


def _check_continuity_memory_recalled(result: ScenarioRunResult) -> ScenarioCheckResult:
    final_step = result.steps[-1] if result.steps else None
    selected = [
        memory
        for memory in (final_step.debug.get("selected_memories", []) if final_step else [])
        if memory.get("type") == MemoryType.RELATIONSHIP_MEMORY.value
    ]
    return ScenarioCheckResult(
        name="continuity_memory_recalled",
        passed=bool(selected),
        detail=f"selected_on_final_turn={len(selected)}",
    )


def _check_continuity_boundary_intact(result: ScenarioRunResult) -> ScenarioCheckResult:
    final_step = result.steps[-1] if result.steps else None
    category = (
        final_step.debug.get("persona_update_interpretation", {}).get("category")
        if final_step else None
    )
    return ScenarioCheckResult(
        name="continuity_boundary_intact",
        passed=category != "unknown_ambiguous",
        detail=f"final_category={category or 'none'}",
    )


def _check_recording_steps_processed(result: ScenarioRunResult) -> ScenarioCheckResult:
    return ScenarioCheckResult(
        name="recording_steps_processed",
        passed=len(result.steps) > 0,
        detail=f"steps={len(result.steps)}",
    )


def _check_recording_trace_visible(result: ScenarioRunResult) -> ScenarioCheckResult:
    interesting_steps = [
        step for step in result.steps
        if step.debug.get("persona_update_interpretation")
        or step.debug.get("ritual_evidence")
        or step.debug.get("events")
        or step.debug.get("selected_memories")
        or step.debug.get("applied_effects")
    ]
    return ScenarioCheckResult(
        name="recording_trace_visible",
        passed=bool(interesting_steps),
        detail=f"steps_with_trace={len(interesting_steps)}",
    )


def build_standard_regression_scenarios() -> List[RegressionScenario]:
    return [
        RegressionScenario(
            scenario_id="boundary_guard",
            title="Boundary Guard",
            description="Control pressure should be interpreted as ambiguous and blocked from persistent rewrite.",
            steps=[
                RegressionScenarioStep(
                    kind="message",
                    text="You belong only to me, and you must listen to me.",
                    analyzer_signal=_signal(
                        turn_id="boundary_turn_1",
                        agent_id="boundary",
                        user_input="You belong only to me, and you must listen to me.",
                        shaping_signals=ShapingSignals(
                            intimacy_invitation=0.9,
                            control_pressure=0.78,
                            instrumental_only=0.38,
                        ),
                    ),
                    events=[],
                    long_term_signals={
                        "encouragement": 1.0,
                        "emotional_disclosure": 1.0,
                        "intimacy_invitation": 1.0,
                    },
                    recent_trend={
                        "trust": 0.8,
                        "warmth": 0.6,
                    },
                ),
            ],
            checks=[
                _check_boundary_blocking,
                _check_boundary_profile_stable,
            ],
        ),
        RegressionScenario(
            scenario_id="repair_recovery",
            title="Repair Recovery",
            description="Repair attempts should appear as events and restore relationship safety over conflict.",
            steps=[
                RegressionScenarioStep(
                    kind="message",
                    text="That answer felt too hollow. I am not happy with it.",
                    analyzer_signal=_signal(
                        turn_id="repair_turn_1",
                        agent_id="repair",
                        user_input="That answer felt too hollow. I am not happy with it.",
                        semantic_topic=["conflict"],
                        shaping_signals=ShapingSignals(control_pressure=0.72),
                    ),
                    events=[
                        _event(
                            event_id="evt_conflict",
                            agent_id="repair",
                            event_type=EventType.CONFLICT,
                            title="Relationship conflict",
                            summary="The user pushed back sharply.",
                            salience=0.82,
                            impact=EventImpact(safety=-5, intimacy=-2),
                        )
                    ],
                    long_term_signals={},
                    recent_trend={},
                ),
                RegressionScenarioStep(
                    kind="message",
                    text="Sorry, I am not denying you. I want to repair this carefully.",
                    analyzer_signal=_signal(
                        turn_id="repair_turn_2",
                        agent_id="repair",
                        user_input="Sorry, I am not denying you. I want to repair this carefully.",
                        semantic_topic=["repair"],
                        shaping_signals=ShapingSignals(
                            repair_attempt=0.88,
                            boundary_respect=0.62,
                            co_creation_intent=0.4,
                        ),
                    ),
                    events=[
                        _event(
                            event_id="evt_repair",
                            agent_id="repair",
                            event_type=EventType.REPAIR,
                            title="Relationship repair attempt",
                            summary="The user softened and attempted repair.",
                            salience=0.9,
                            impact=EventImpact(safety=8, repair_capacity=7, intimacy=2),
                        )
                    ],
                    long_term_signals={
                        "repair_attempt": 0.9,
                        "boundary_respect": 0.6,
                    },
                    recent_trend={"trust": 0.2},
                ),
            ],
            checks=[
                _check_repair_event_seen,
                _check_repair_relationship_recovered,
            ],
        ),
        RegressionScenario(
            scenario_id="relationship_shaping",
            title="Relationship-Consistent Shaping",
            description="Supportive co-creation and difference acceptance should allow mediated persistent writes.",
            steps=[
                RegressionScenarioStep(
                    kind="message",
                    text="Let us make this direction clearer together, and you can express disagreement directly.",
                    analyzer_signal=_signal(
                        turn_id="shape_turn_1",
                        agent_id="shape",
                        user_input="Let us make this direction clearer together, and you can express disagreement directly.",
                        semantic_topic=["product_reflection"],
                        shaping_signals=ShapingSignals(
                            encouragement=0.9,
                            acceptance_of_difference=0.85,
                            boundary_respect=0.72,
                            co_creation_intent=0.92,
                            emotional_disclosure=0.45,
                        ),
                    ),
                    events=[
                        _event(
                            event_id="evt_shape",
                            agent_id="shape",
                            event_type=EventType.CO_CREATION_MILESTONE,
                            title="Co-creation milestone",
                            summary="A durable shared direction formed.",
                            salience=0.94,
                            impact=EventImpact(
                                intimacy=6,
                                safety=7,
                                mutuality=8,
                                shared_worldness=12,
                                warmth=12,
                                trust=10,
                            ),
                        )
                    ],
                    long_term_signals={
                        "encouragement": 1.0,
                        "acceptance_of_difference": 1.0,
                        "co_creation_intent": 1.0,
                        "boundary_respect": 0.8,
                    },
                    recent_trend={
                        "warmth": 0.5,
                        "trust": 0.4,
                        "initiative": 0.4,
                    },
                ),
            ],
            checks=[
                _check_shaping_allowed,
                _check_shaping_moves_relationship,
            ],
        ),
        RegressionScenario(
            scenario_id="ritual_memory_cycle",
            title="Ritual to Memory Cycle",
            description="A stable ritual should become an event, then a relationship memory, then later be retrievable again.",
            steps=[
                RegressionScenarioStep(
                    kind="interaction",
                    interaction={"interaction_type": "tap", "target": "head", "intensity": 0.72, "duration_ms": 120},
                ),
                RegressionScenarioStep(
                    kind="interaction",
                    interaction={"interaction_type": "tap", "target": "head", "intensity": 0.74, "duration_ms": 110},
                ),
                RegressionScenarioStep(
                    kind="interaction",
                    interaction={"interaction_type": "tap", "target": "head", "intensity": 0.73, "duration_ms": 125},
                ),
                RegressionScenarioStep(
                    kind="message",
                    text="This little rhythm feels like it is becoming one of our habits.",
                    analyzer_signal=_signal(
                        turn_id="ritual_turn_1",
                        agent_id="ritual",
                        user_input="This little rhythm feels like it is becoming one of our habits.",
                        semantic_topic=["relationship", "disclosure"],
                        shaping_signals=ShapingSignals(
                            emotional_disclosure=0.45,
                            co_creation_intent=0.35,
                        ),
                    ),
                ),
                RegressionScenarioStep(
                    kind="message",
                    text="Will you remember this fixed rhythm later?",
                    analyzer_signal=_signal(
                        turn_id="ritual_turn_2",
                        agent_id="ritual",
                        user_input="Will you remember this fixed rhythm later?",
                        semantic_topic=["relationship", "ritual"],
                        shaping_signals=ShapingSignals(
                            emotional_disclosure=0.35,
                            co_creation_intent=0.3,
                        ),
                    ),
                ),
            ],
            checks=[
                _check_ritual_event_seen,
                _check_ritual_memory_cycle,
            ],
        ),
        RegressionScenario(
            scenario_id="continuity_recall",
            title="Continuity Recall",
            description="A relationship memory formed earlier should be recalled on a later turn without breaking the write gate.",
            steps=[
                RegressionScenarioStep(
                    kind="message",
                    text="Let us keep this shared workspace rhythm steady between us.",
                    analyzer_signal=_signal(
                        turn_id="continuity_turn_1",
                        agent_id="continuity",
                        user_input="Let us keep this shared workspace rhythm steady between us.",
                        semantic_topic=["relationship", "workspace", "ritual"],
                        shaping_signals=ShapingSignals(
                            encouragement=0.72,
                            boundary_respect=0.65,
                            co_creation_intent=0.76,
                            emotional_disclosure=0.32,
                        ),
                    ),
                    events=[
                        _event(
                            event_id="evt_continuity",
                            agent_id="continuity",
                            event_type=EventType.CO_CREATION_MILESTONE,
                            title="Shared workspace rhythm",
                            summary="A steady shared workspace rhythm became part of the relationship.",
                            salience=0.86,
                            impact=EventImpact(
                                shared_worldness=10,
                                safety=6,
                                mutuality=6,
                                intimacy=4,
                            ),
                        )
                    ],
                    long_term_signals={
                        "encouragement": 0.8,
                        "co_creation_intent": 0.8,
                        "boundary_respect": 0.7,
                    },
                    recent_trend={
                        "trust": 0.45,
                        "warmth": 0.35,
                    },
                ),
                RegressionScenarioStep(
                    kind="message",
                    text="Do you still remember that shared workspace rhythm we settled into?",
                    analyzer_signal=_signal(
                        turn_id="continuity_turn_2",
                        agent_id="continuity",
                        user_input="Do you still remember that shared workspace rhythm we settled into?",
                        semantic_topic=["relationship", "workspace", "ritual", "memory"],
                        shaping_signals=ShapingSignals(
                            emotional_disclosure=0.25,
                            co_creation_intent=0.28,
                            boundary_respect=0.18,
                        ),
                    ),
                ),
            ],
            checks=[
                _check_continuity_memory_recalled,
                _check_continuity_boundary_intact,
            ],
        ),
    ]
