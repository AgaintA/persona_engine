"""Event Detector Service - 事件检测"""

import uuid
from typing import List, Optional

from ..types.schemas import EventItem, EventImpact, InteractionSignal, AgentProfile
from ..types.enums import EventType, EmotionalValence
from ..constants import EVENT_ID_PREFIX


class EventDetector:
    """关键事件检测器"""

    def __init__(self):
        pass

    def detect(
        self,
        signal: InteractionSignal,
        profile: AgentProfile,
        history: List[dict],
    ) -> List[EventItem]:
        """检测当前轮次是否触发关键事件"""

        events = []
        shaping_signals = signal.shaping_signals
        topics = signal.semantic_topic

        # 1. 深度倾诉事件
        if shaping_signals.emotional_disclosure > 0.6 and signal.emotion.intensity > 0.6:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.DEEP_DISCLOSURE,
                title="深度情感倾诉",
                summary=f"用户分享了较深的情感体验",
                impact=EventImpact(intimacy=5, safety=3),
                salience=shaping_signals.emotional_disclosure * signal.emotion.intensity,
                valence=signal.emotion.valence,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        # 2. 共创里程碑事件
        if shaping_signals.co_creation_intent > 0.7 and "product_reflection" in topics:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.CO_CREATION_MILESTONE,
                title="共同定义产品方向",
                summary="用户与智能体共同讨论并定义了产品方向",
                impact=EventImpact(shared_worldness=8, mutuality=5, initiative=3),
                salience=shaping_signals.co_creation_intent,
                valence=EmotionalValence.POSITIVE,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        # 3. 冲突事件
        if shaping_signals.control_pressure > 0.6 or "conflict" in topics:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.CONFLICT,
                title="关系冲突",
                summary="用户表达了不满或控制意图",
                impact=EventImpact(safety=-5, intimacy=-2),
                salience=shaping_signals.control_pressure,
                valence=EmotionalValence.NEGATIVE,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        # 4. 修复事件
        if shaping_signals.repair_attempt > 0.5:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.REPAIR,
                title="关系修复",
                summary="用户尝试修复关系或澄清误会",
                impact=EventImpact(safety=6, repair_capacity=5, intimacy=2),
                salience=shaping_signals.repair_attempt,
                valence=EmotionalValence.POSITIVE,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        # 5. 接纳不同意见事件 (人格反思)
        if shaping_signals.acceptance_of_difference > 0.7:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.AFFIRMATION_OF_IDENTITY,
                title="肯定智能体独立性",
                summary="用户鼓励智能体表达不同看法",
                impact=EventImpact(independence=4, trust=3),
                salience=shaping_signals.acceptance_of_difference,
                valence=EmotionalValence.POSITIVE,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        # 6. 人格反思事件
        if "persona_change" in topics:
            event = self._create_event(
                agent_id=profile.agent_id,
                event_type=EventType.PERSONA_REFLECTION,
                title="人格变化讨论",
                summary="用户提及智能体的人格变化",
                salience=0.6,
                valence=EmotionalValence.NEUTRAL,
                source_turns=[signal.turn_id],
            )
            events.append(event)

        return events

    def _create_event(
        self,
        agent_id: str,
        event_type: EventType,
        title: str,
        summary: str,
        impact: EventImpact,
        salience: float,
        valence: EmotionalValence,
        source_turns: List[str],
    ) -> EventItem:
        """创建事件对象"""
        event_id = f"{EVENT_ID_PREFIX}{uuid.uuid4().hex[:8]}"

        return EventItem(
            event_id=event_id,
            agent_id=agent_id,
            event_type=event_type,
            title=title,
            summary=summary,
            impact=impact,
            salience=min(salience, 1.0),  # 限制在 0-1
            emotional_valence=valence,
            source_turns=source_turns,
        )

    def infer_stage(self, relationship: dict) -> str:
        """推断当前关系阶段"""
        intimacy = relationship.get("intimacy", 0)
        shared_worldness = relationship.get("shared_worldness", 0)
        safety = relationship.get("safety", 0)

        if intimacy >= 80 and shared_worldness >= 60:
            return "differentiated_companion"
        elif intimacy >= 70:
            return "stable_bonding"
        elif intimacy >= 50:
            return "bonding"
        elif intimacy >= 25 or safety >= 40:
            return "familiar"
        else:
            return "init"
