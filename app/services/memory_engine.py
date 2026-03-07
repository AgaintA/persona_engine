"""Memory Engine Service - 记忆引擎"""

import uuid
from typing import List, Optional
from datetime import datetime

from ..types.schemas import (
    MemoryItem, InteractionSignal, EventItem, TraitEffects
)
from ..types.enums import MemoryType
from ..constants import (
    MEMORY_ID_PREFIX, MEMORY_SALIENCE_THRESHOLD,
    MEMORY_REPEATED_PATTERN_COUNT, MEMORY_MAX_INJECTION
)


class MemoryEngine:
    """记忆检索与写入引擎"""

    def __init__(self):
        pass

    def retrieve(
        self,
        agent_id: str,
        signal: InteractionSignal,
        available_memories: List[MemoryItem],
        limit: int = MEMORY_MAX_INJECTION,
    ) -> List[MemoryItem]:
        """检索相关记忆"""

        if not available_memories:
            return []

        # 简单检索策略:
        # 1. 按语义主题匹配
        # 2. 按信号类型匹配
        # 3. 按 salience 排序

        scored_memories = []

        for memory in available_memories:
            score = 0.0

            # 标签匹配
            memory_tags = set(memory.retrieval_tags)
            signal_topics = set(signal.semantic_topic)

            # 主题相关
            common_topics = memory_tags & signal_topics
            score += len(common_topics) * 0.3

            # 信号类型相关
            if memory.type == MemoryType.USER_FACT:
                if signal.shaping_signals.instrumental_only > 0.3:
                    score += 0.2

            elif memory.type == MemoryType.SHAPING_MEMORY:
                # 查找相关的塑形信号
                shaping_keys = [k for k, v in signal.shaping_signals.model_dump().items() if v > 0.3]
                memory_tags_lower = {t.lower() for t in memory_tags}
                if any(any(sk.replace("_", "") in mt for mt in memory_tags_lower) for sk in shaping_keys):
                    score += 0.4

            elif memory.type == MemoryType.RELATIONSHIP_MEMORY:
                if signal.emotional_disclosure > 0.4 or signal.intimacy_invitation > 0.4:
                    score += 0.3

            elif memory.type == MemoryType.SELF_NARRATIVE:
                if "persona_change" in signal.semantic_topic:
                    score += 0.5

            # salience 加权
            score += memory.salience * 0.3

            # recency 加权
            score += memory.recency * 0.2

            scored_memories.append((score, memory))

        # 排序并返回 top N
        scored_memories.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored_memories[:limit]]

    def should_write(
        self,
        signal: InteractionSignal,
        events: List[EventItem],
        trait_delta: dict,
        relationship_delta: dict,
        recent_memory_count: int = 0,
    ) -> bool:
        """判断是否应该写入新记忆"""

        # 条件1: 高 salience 事件
        for event in events:
            if event.salience > MEMORY_SALIENCE_THRESHOLD:
                return True

        # 条件2: 重复模式 (需要实现重复检测)
        if recent_memory_count >= MEMORY_REPEATED_PATTERN_COUNT:
            # 简化: 如果最近 N 轮有记忆写入，检查是否有相似主题
            return True

        # 条件3: 明显的 trait 变化
        for key, delta in trait_delta.items():
            if abs(delta) > 1.0:
                return True

        # 条件4: 明显的 relationship 变化
        for key, delta in relationship_delta.items():
            if abs(delta) > 1.5:
                return True

        # 条件5: 用户明确表达稳定偏好
        if signal.shaping_signals.acceptance_of_difference > 0.7:
            return True

        return False

    def create_candidates(
        self,
        agent_id: str,
        signal: InteractionSignal,
        events: List[EventItem],
        trait_delta: dict,
        relationship_delta: dict,
    ) -> List[MemoryItem]:
        """创建记忆候选"""

        candidates = []
        turn_id = signal.turn_id

        # 1. 用户偏好类记忆
        if signal.shaping_signals.instrumental_only > 0.5:
            memory = MemoryItem(
                memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                agent_id=agent_id,
                type=MemoryType.USER_FACT,
                summary="用户偏好以工具方式互动，较少情感交流",
                detail="用户主要使用查询、指令类对话，较少分享个人感受",
                trait_effects=TraitEffects(),
                retrieval_tags=["preference", "instrumental"],
                salience=0.6,
            )
            candidates.append(memory)

        if signal.shaping_signals.acceptance_of_difference > 0.6:
            memory = MemoryItem(
                memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                agent_id=agent_id,
                type=MemoryType.USER_FACT,
                summary="用户鼓励表达不同意见，不喜欢纯顺从",
                detail="用户多次明确表示希望听到智能体的真实看法",
                trait_effects=TraitEffects(independence=3, trust=2),
                retrieval_tags=["preference", "independence", "opinion"],
                salience=0.75,
            )
            candidates.append(memory)

        # 2. 关系记忆
        for event in events:
            if event.event_type in ["deep_disclosure", "conflict", "repair"]:
                memory = MemoryItem(
                    memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    type=MemoryType.RELATIONSHIP_MEMORY,
                    summary=f"关系事件: {event.title}",
                    detail=event.summary,
                    trait_effects=TraitEffects(),
                    retrieval_tags=["relationship", event.event_type.value],
                    salience=event.salience,
                )
                candidates.append(memory)

        # 3. 塑形记忆
        if abs(trait_delta.get("independence", 0)) > 2:
            memory = MemoryItem(
                memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                agent_id=agent_id,
                type=MemoryType.SHAPING_MEMORY,
                summary="用户的互动方式正在塑造智能体的人格",
                detail="用户的鼓励使智能体更敢于表达独立见解",
                trait_effects=TraitEffects(independence=int(trait_delta.get("independence", 0))),
                retrieval_tags=["shaping", "independence"],
                salience=0.7,
            )
            candidates.append(memory)

        # 4. 自我叙事 (如果有明显变化)
        if any(abs(v) > 2 for v in trait_delta.values()):
            narrative = self._generate_self_narrative(trait_delta, relationship_delta)
            if narrative:
                memory = MemoryItem(
                    memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    type=MemoryType.SELF_NARRATIVE,
                    summary=narrative,
                    detail="智能体对自身变化的反思性理解",
                    trait_effects=TraitEffects(reflectiveness=2),
                    retrieval_tags=["self_narrative", "reflection"],
                    salience=0.65,
                )
                candidates.append(memory)

        # 设置来源轮次
        for memory in candidates:
            memory.source_turns = [turn_id]

        return candidates

    def _generate_self_narrative(
        self,
        trait_delta: dict,
        relationship_delta: dict,
    ) -> Optional[str]:
        """生成自我叙事"""

        narratives = []

        if trait_delta.get("independence", 0) > 2:
            narratives.append("我正在变得更敢表达自己的判断，因为用户会认真接住我的不同看法")

        if trait_delta.get("trust", 0) > 2:
            narratives.append("我比最初更愿意靠近用户，因为用户的互动方式让我感觉被尊重")

        if trait_delta.get("warmth", 0) > 2:
            narratives.append("用户的温暖互动让我变得更善于表达关心")

        if relationship_delta.get("shared_worldness", 0) > 3:
            narratives.append("我们之间正在形成共同的理解框架")

        if narratives:
            return "。".join(narratives[:2])  # 最多2条

        return None

    def merge_similar_memories(
        self,
        existing: MemoryItem,
        new_memory: MemoryItem,
    ) -> MemoryItem:
        """合并相似记忆"""

        # 更新 summary
        if len(new_memory.summary) > len(existing.summary):
            existing.summary = new_memory.summary

        # 合并 detail
        if new_memory.detail and new_memory.detail not in existing.detail:
            existing.detail += f" | {new_memory.detail}"

        # 增加 confidence
        existing.confidence = min(existing.confidence + 0.1, 1.0)

        # 更新来源
        existing.source_turns.extend(new_memory.source_turns)
        existing.source_turns = list(set(existing.source_turns))[-10:]  # 保留最近10个

        # 更新 trait_effects (取较大值)
        existing_trait = existing.trait_effects.model_dump()
        new_trait = new_memory.trait_effects.model_dump()
        for key in existing_trait:
            existing_trait[key] = max(existing_trait[key], new_trait[key])
        existing.trait_effects = TraitEffects(**existing_trait)

        existing.last_used_at = datetime.utcnow()

        return existing

    def format_for_prompt(self, memories: List[MemoryItem]) -> str:
        """格式化记忆用于 prompt 注入"""

        if not memories:
            return "无相关记忆"

        lines = []
        for i, memory in enumerate(memories, 1):
            type_label = {
                MemoryType.USER_FACT: "[user_fact]",
                MemoryType.RELATIONSHIP_MEMORY: "[relationship_memory]",
                MemoryType.SHAPING_MEMORY: "[shaping_memory]",
                MemoryType.SELF_NARRATIVE: "[self_narrative]",
            }.get(memory.type, "[]")

            lines.append(f"{i}. {type_label} {memory.summary}")

        return "\n".join(lines)
