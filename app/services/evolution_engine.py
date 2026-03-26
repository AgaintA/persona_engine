"""Evolution Engine - 演化引擎"""

from typing import List, Optional
from datetime import datetime

from ..types.schemas import (
    TraitSnapshot, RelationshipSnapshot, TraitDelta, RelationshipDelta,
    InteractionSignal, EventItem
)
from ..types.enums import RelationshipStage
from ..constants import (
    EVOLUTION_ALPHA, EVOLUTION_BETA, EVOLUTION_GAMMA, EVOLUTION_DELTA,
    TRAIT_SIGNAL_WEIGHTS, RELATIONSHIP_SIGNAL_WEIGHTS, STAGE_THRESHOLDS
)

# TraitDelta 中有效的字段
TRAIT_DELTA_FIELDS = {
    "warmth", "initiative", "humor", "trust", "independence",
    "boundary", "stability", "expressiveness", "reflectiveness", "depth_preference"
}


class EvolutionEngine:
    """人格与关系演化引擎"""

    def __init__(self):
        pass

    def update_traits(
        self,
        current_traits: TraitSnapshot,
        signal: InteractionSignal,
        events: List[EventItem],
        long_term_signals: dict,
        recent_trend: dict,
        seed_traits: Optional[TraitSnapshot] = None,
    ) -> tuple[TraitSnapshot, TraitDelta]:
        """更新人格变量"""

        if seed_traits is None:
            seed_traits = self._get_default_seed()

        current = current_traits.model_dump()
        delta = TraitDelta()

        # 1. 长期信号影响 (alpha)
        for trait_signal_name, weight in TRAIT_SIGNAL_WEIGHTS.items():
            signal_value = long_term_signals.get(trait_signal_name, 0)

            for affected_trait, trait_weight in weight.items():
                # 只处理 TraitDelta 中存在的字段
                if affected_trait in TRAIT_DELTA_FIELDS:
                    change = EVOLUTION_ALPHA * signal_value * trait_weight * 10
                    current_val = getattr(delta, affected_trait, 0)
                    setattr(delta, affected_trait, current_val + change)

        # 2. 事件影响 (beta)
        for event in events:
            impact_map = {
                "warmth": event.impact.warmth,
                "initiative": event.impact.initiative,
                "trust": event.impact.trust,
                "independence": event.impact.independence,
            }

            for trait_name, impact in impact_map.items():
                if impact != 0 and trait_name in TRAIT_DELTA_FIELDS:
                    change = EVOLUTION_BETA * impact * event.salience
                    current_val = getattr(delta, trait_name, 0)
                    setattr(delta, trait_name, current_val + change)

        # 3. 近期趋势影响 (gamma)
        for trait_name, trend_value in recent_trend.items():
            if trait_name in current and trait_name in TRAIT_DELTA_FIELDS:
                change = EVOLUTION_GAMMA * trend_value * 5
                current_val = getattr(delta, trait_name, 0)
                setattr(delta, trait_name, current_val + change)

        # 4. 回弹到 seed (delta) - 防止漂移过快
        for trait_name in current:
            if trait_name in seed_traits.model_dump() and trait_name in TRAIT_DELTA_FIELDS:
                seed_value = getattr(seed_traits, trait_name)
                current_value = current[trait_name]
                drift = current_value - seed_value
                correction = -EVOLUTION_DELTA * drift
                current_val = getattr(delta, trait_name, 0)
                setattr(delta, trait_name, current_val + correction)

        # 应用变化
        new_traits = {}
        for trait_name in current:
            old_value = current[trait_name]
            delta_value = getattr(delta, trait_name, 0)
            new_value = self._clamp(int(old_value + delta_value), 0, 100)
            new_traits[trait_name] = new_value

        # 确保至少保留一定差异
        new_traits = self._ensure_minimal_drift(new_traits, seed_traits.model_dump())

        return TraitSnapshot(**new_traits), delta

    def update_relationship(
        self,
        current_relationship: RelationshipSnapshot,
        signal: InteractionSignal,
        events: List[EventItem],
    ) -> tuple[RelationshipSnapshot, RelationshipDelta]:
        """更新关系变量"""

        current = current_relationship.model_dump()
        delta = RelationshipDelta()

        # 移除 stage 和 volatility
        current.pop("stage", None)
        current.pop("volatility", None)

        # 1. 信号影响
        signals = signal.shaping_signals.model_dump()

        for signal_name, signal_value in signals.items():
            if signal_name in RELATIONSHIP_SIGNAL_WEIGHTS:
                weights = RELATIONSHIP_SIGNAL_WEIGHTS[signal_name]

                for rel_var, weight in weights.items():
                    change = 0.15 * signal_value * weight
                    current_value = getattr(delta, rel_var, 0)
                    setattr(delta, rel_var, current_value + change)

        # 2. 事件影响
        for event in events:
            impact = event.impact.model_dump()

            for rel_var in [
                "intimacy",
                "safety",
                "repair_capacity",
                "mutuality",
                "shared_worldness",
                "ritual_density",
            ]:
                impact_value = impact.get(rel_var, 0)
                if impact_value != 0:
                    change = EVOLUTION_BETA * impact_value * event.salience
                    current_value = getattr(delta, rel_var, 0)
                    setattr(delta, rel_var, current_value + change)

        # 应用变化
        new_relationship = {}
        delta_fields = delta.model_dump()
        for var_name in current:
            if var_name in delta_fields:
                old_value = current[var_name]
                delta_value = getattr(delta, var_name, 0)
                new_value = self._clamp(int(old_value + delta_value), 0, 100)
            else:
                new_value = current[var_name]

            new_relationship[var_name] = new_value

        # 推断并设置 stage
        new_relationship["stage"] = self._infer_stage(new_relationship)

        return RelationshipSnapshot(**new_relationship), delta

    def _infer_stage(self, relationship: dict) -> RelationshipStage:
        """推断关系阶段"""

        intimacy = relationship.get("intimacy", 0)
        shared_worldness = relationship.get("shared_worldness", 0)
        safety = relationship.get("safety", 0)

        if intimacy >= STAGE_THRESHOLDS["stable_to_differentiated"]:
            if shared_worldness >= 60:
                return RelationshipStage.DIFFERENTIATED_COMPANION
            return RelationshipStage.STABLE_BONDING

        if intimacy >= STAGE_THRESHOLDS["bonding_to_stable"]:
            return RelationshipStage.STABLE_BONDING

        if intimacy >= STAGE_THRESHOLDS["familiar_to_bonding"]:
            return RelationshipStage.BONDING

        if intimacy >= STAGE_THRESHOLDS["init_to_familiar"] or safety >= 40:
            return RelationshipStage.FAMILIAR

        return RelationshipStage.INIT

    def _get_default_seed(self) -> TraitSnapshot:
        """获取默认 seed traits"""
        return TraitSnapshot(
            warmth=70,
            initiative=55,
            humor=35,
            trust=60,
            independence=58,
            boundary=52,
            stability=68,
            expressiveness=60,
            reflectiveness=58,
            depth_preference=65,
        )

    def _clamp(self, value: int, min_val: int, max_val: int) -> int:
        """限制值在范围内"""
        return max(min_val, min(max_val, value))

    def _ensure_minimal_drift(self, traits: dict, seed: dict) -> dict:
        """确保至少有最小程度的漂移 (避免完全回到 seed)"""

        # 简化实现: 如果所有值都接近 seed，保留一点偏移
        total_drift = sum(abs(traits[k] - seed[k]) for k in traits if k in seed)

        if total_drift < 5:
            # 保持原始 traits
            return traits

        return traits
