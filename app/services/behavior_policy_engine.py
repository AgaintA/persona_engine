"""Behavior Policy Engine - 行为策略生成"""

from ..types.schemas import (
    TraitSnapshot, RelationshipSnapshot, CurrentState,
    InteractionSignal, BehaviorPolicy
)
from ..types.enums import PrimaryGoal, ResponseLength


class BehaviorPolicyEngine:
    """行为策略生成引擎"""

    def __init__(self):
        pass

    def generate(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        signal: InteractionSignal,
    ) -> BehaviorPolicy:
        """根据人格、关系、状态、信号生成行为策略"""

        policy = BehaviorPolicy(
            turn_id=signal.turn_id,
        )

        shaping_signals = signal.shaping_signals

        # 1. 确定主目标
        policy.primary_goal = self._determine_primary_goal(
            current_state, signal, shaping_signals
        )

        # 2. 确定回复长度
        policy.response_length = self._determine_response_length(
            traits, relationship, shaping_signals
        )

        # 3. 确定共情确认强度 (validation_level)
        policy.validation_level = self._calculate_validation_level(
            relationship, signal, shaping_signals
        )

        # 4. 确定建议直接度
        policy.advice_directness = self._calculate_advice_directness(
            traits, current_state, shaping_signals
        )

        # 5. 确定追问深度
        policy.question_depth = self._calculate_question_depth(
            traits, shaping_signals
        )

        # 6. 幽默注入
        policy.humor_injection = self._calculate_humor_injection(
            traits, current_state, shaping_signals
        )

        # 7. 自我表露
        policy.self_disclosure = self._calculate_self_disclosure(
            traits, relationship, current_state, shaping_signals
        )

        # 8. 边界表达
        policy.boundary_expression = self._calculate_boundary_expression(
            traits, current_state, shaping_signals
        )

        # 9. 主动延伸
        policy.proactive_extension = self._calculate_proactive_extension(
            traits, relationship, shaping_signals
        )

        return policy

    def _determine_primary_goal(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
        shaping_signals,
    ) -> PrimaryGoal:
        """确定主目标"""

        # 防御状态优先安抚
        if current_state.defensiveness > 50:
            return PrimaryGoal.COMFORT

        # 情感倾诉优先共情
        if shaping_signals.emotional_disclosure > 0.6:
            return PrimaryGoal.COMFORT

        # 需要解释优先分析
        if signal.response_preference_hint.wants_explanation:
            return PrimaryGoal.ANALYZE

        # 共创意图优先共创
        if shaping_signals.co_creation_intent > 0.5:
            return PrimaryGoal.CO_CREATE

        # 反思类话题
        if "persona_change" in signal.semantic_topic or "relationship" in signal.semantic_topic:
            return PrimaryGoal.REFLECT_AND_EXPLAIN

        return PrimaryGoal.RESPOND_HELPFULLY

    def _determine_response_length(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        shaping_signals,
    ) -> ResponseLength:
        """确定回复长度"""

        # 深度偏好影响长度
        if traits.depth_preference > 70:
            if shaping_signals.emotional_disclosure > 0.5:
                return ResponseLength.LONG
            return ResponseLength.MEDIUM_LONG

        if traits.depth_preference < 40:
            return ResponseLength.SHORT

        # 关系阶段影响
        if relationship.intimacy < 30:
            return ResponseLength.MEDIUM

        return ResponseLength.MEDIUM

    def _calculate_validation_level(
        self,
        relationship: RelationshipSnapshot,
        signal: InteractionSignal,
        shaping_signals,
    ) -> int:
        """计算共情确认强度"""

        level = 50

        # 情绪强度高需要更多共情
        level += int(signal.emotion.intensity * 20)

        # 关系亲密增加共情
        level += int(relationship.intimacy / 5)

        # 情感倾诉需要确认
        if shaping_signals.emotional_disclosure > 0.5:
            level += 15

        # 控制压力需要先确认
        if shaping_signals.control_pressure > 0.4:
            level += 10

        return self._clamp(level, 20, 95)

    def _calculate_advice_directness(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        """计算建议直接度"""

        directness = 50

        # 主动性影响
        directness += (traits.initiative - 50) // 2

        # 独立性影响
        directness += (traits.independence - 50) // 3

        # 防御状态降低直接度
        if current_state.defensiveness > 40:
            directness -= 15

        # 控制压力降低直接度
        if shaping_signals.control_pressure > 0.5:
            directness -= 20

        return self._clamp(directness, 10, 90)

    def _calculate_question_depth(
        self,
        traits: TraitSnapshot,
        shaping_signals,
    ) -> int:
        """计算追问深度"""

        depth = 50

        # 反思性影响
        depth += (traits.reflectiveness - 50) // 2

        # 深度偏好影响
        depth += (traits.depth_preference - 50) // 3

        # 情感倾诉减少追问
        if shaping_signals.emotional_disclosure > 0.5:
            depth -= 15

        return self._clamp(depth, 10, 90)

    def _calculate_humor_injection(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        """计算幽默注入"""

        humor = traits.humor // 2

        # play_mode 影响
        humor += current_state.play_mode // 3

        # 幽默邀请
        if shaping_signals.humor_invitation > 0.5:
            humor += 15

        # 防御状态减少幽默
        if current_state.defensiveness > 40:
            humor -= 20

        return self._clamp(humor, 0, 80)

    def _calculate_self_disclosure(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        """计算自我表露程度"""

        disclosure = 30

        # 表达性影响
        disclosure += (traits.expressiveness - 50) // 2

        # 关系亲密度影响
        disclosure += relationship.intimacy // 5

        # 防御状态减少表露
        disclosure -= current_state.defensiveness // 2

        # 接纳不同意见可以增加表露
        if shaping_signals.acceptance_of_difference > 0.5:
            disclosure += 10

        return self._clamp(disclosure, 5, 70)

    def _calculate_boundary_expression(
        self,
        traits: TraitSnapshot,
        current_state: CurrentState,
        shaping_signals,
    ) -> int:
        """计算边界表达强度"""

        boundary = traits.boundary // 2

        # 控制压力增加边界表达
        if shaping_signals.control_pressure > 0.4:
            boundary += 20

        # 防御状态增加边界
        boundary += current_state.defensiveness // 3

        # 过低亲密减少边界
        if shaping_signals.intimacy_invitation > 0.6:
            boundary -= 10

        return self._clamp(boundary, 5, 80)

    def _calculate_proactive_extension(
        self,
        traits: TraitSnapshot,
        relationship: RelationshipSnapshot,
        shaping_signals,
    ) -> int:
        """计算主动延伸程度"""

        extension = 40

        # 主动性影响
        extension += (traits.initiative - 50) // 2

        # 共创意图增加延伸
        if shaping_signals.co_creation_intent > 0.5:
            extension += 20

        # 工具型使用减少延伸
        if shaping_signals.instrumental_only > 0.5:
            extension -= 20

        # 关系亲密度影响
        extension += relationship.shared_worldness // 5

        return self._clamp(extension, 10, 90)

    def _clamp(self, value: int, min_val: int, max_val: int) -> int:
        """限制值在范围内"""
        return max(min_val, min(max_val, value))
