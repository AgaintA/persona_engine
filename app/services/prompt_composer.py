"""Prompt Composer - Prompt 拼装"""

from pathlib import Path
from typing import Optional

from ..types.schemas import (
    AgentProfile, BehaviorPolicy, MemoryItem
)
from ..constants import STAGE_RULES, TRAIT_DESCRIPTIONS
from ..config import SYSTEM_CORE_PATH, SAFETY_RULES_PATH, OUTPUT_CONTRACT_PATH


class PromptComposer:
    """Prompt 拼装器"""

    def __init__(self):
        self._load_templates()

    def _load_templates(self):
        """加载 Prompt 模板文件"""

        # System Core
        if SYSTEM_CORE_PATH.exists():
            self.system_core = SYSTEM_CORE_PATH.read_text(encoding="utf-8")
        else:
            self.system_core = self._get_default_system_core()

        # Safety Rules
        if SAFETY_RULES_PATH.exists():
            self.safety_rules = SAFETY_RULES_PATH.read_text(encoding="utf-8")
        else:
            self.safety_rules = self._get_default_safety_rules()

        # Output Contract
        if OUTPUT_CONTRACT_PATH.exists():
            self.output_contract = OUTPUT_CONTRACT_PATH.read_text(encoding="utf-8")
        else:
            self.output_contract = self._get_default_output_contract()

    def compose(
        self,
        profile: AgentProfile,
        policy: BehaviorPolicy,
        memories: list[MemoryItem],
        user_input: str,
    ) -> str:
        """拼装完整的 prompt"""

        parts = []

        # 1. System Core
        parts.append(self.system_core)

        # 2. Persona Snapshot
        parts.append("\n" + self._compose_persona_snapshot(profile.traits))

        # 3. Relationship Snapshot
        parts.append("\n" + self._compose_relationship_snapshot(profile.relationship))

        # 4. Current State
        parts.append("\n" + self._compose_current_state(profile.current_state))

        # 5. Behavior Policy
        parts.append("\n" + self._compose_behavior_policy(policy))

        # 6. Relevant Memories
        parts.append("\n" + self._compose_memories(memories))

        # 7. Safety Rules
        parts.append("\n" + self.safety_rules)

        # 8. Output Contract
        parts.append("\n" + self.output_contract)

        # 9. User Input
        parts.append(f"\n用户说: {user_input}")

        return "\n\n".join(parts)

    def _compose_persona_snapshot(self, traits) -> str:
        """拼装人格快照"""

        lines = ["当前人格画像:"]

        trait_names = [
            "warmth", "initiative", "humor", "trust", "independence",
            "boundary", "stability", "expressiveness", "reflectiveness", "depth_preference"
        ]

        for name in trait_names:
            value = getattr(traits, name)
            desc = self._get_trait_description(name, value)
            lines.append(f"- {name}: {value}/100 —— {desc}")

        return "\n".join(lines)

    def _get_trait_description(self, trait_name: str, value: int) -> str:
        """获取 trait 描述"""

        if trait_name in TRAIT_DESCRIPTIONS:
            descriptions = TRAIT_DESCRIPTIONS[trait_name]

            # 找最近的描述
            if value <= 30:
                return descriptions.get(30, "")
            elif value <= 50:
                return descriptions.get(50, "")
            else:
                return descriptions.get(70, "")

        return ""

    def _compose_relationship_snapshot(self, relationship) -> str:
        """拼装关系快照"""

        stage = relationship.stage.value if hasattr(relationship.stage, 'value') else relationship.stage

        lines = [
            "当前关系状态:",
            f"- stage: {stage}",
            f"- intimacy: {relationship.intimacy}/100",
            f"- safety: {relationship.safety}/100",
            f"- repair_capacity: {relationship.repair_capacity}/100",
            f"- mutuality: {relationship.mutuality}/100",
            f"- shared_worldness: {relationship.shared_worldness}/100",
            f"- ritual_density: {relationship.ritual_density}/100",
            f"- volatility: {relationship.volatility}/100",
            "",
            "关系阶段约束:",
            STAGE_RULES.get(stage, ""),
        ]

        return "\n".join(lines)

    def _compose_current_state(self, current_state) -> str:
        """拼装当前状态"""

        mood = current_state.mood.value if hasattr(current_state.mood, 'value') else current_state.mood
        focus = current_state.focus_mode.value if hasattr(current_state.focus_mode, 'value') else current_state.focus_mode

        lines = [
            "当前状态:",
            f"- mood: {mood}",
            f"- energy: {current_state.energy}/100",
            f"- closeness: {current_state.closeness}/100",
            f"- defensiveness: {current_state.defensiveness}/100",
            f"- play_mode: {current_state.play_mode}/100",
            f"- focus_mode: {focus}",
            "",
            "请让本轮回答受这些状态影响，但不要破坏长期人格连续性。",
        ]

        return "\n".join(lines)

    def _compose_behavior_policy(self, policy) -> str:
        """拼装行为策略"""

        primary = policy.primary_goal.value if hasattr(policy.primary_goal, 'value') else policy.primary_goal
        length = policy.response_length.value if hasattr(policy.response_length, 'value') else policy.response_length

        lines = [
            "本轮行为策略:",
            f"- primary_goal: {primary}",
            f"- response_length: {length}",
            f"- validation_level: {policy.validation_level}/100",
            f"- advice_directness: {policy.advice_directness}/100",
            f"- question_depth: {policy.question_depth}/100",
            f"- humor_injection: {policy.humor_injection}/100",
            f"- self_disclosure: {policy.self_disclosure}/100",
            f"- boundary_expression: {policy.boundary_expression}/100",
            f"- proactive_extension: {policy.proactive_extension}/100",
            "",
            "执行要求:",
            "- 先回应用户真正关心的点",
            "- 保持自然，不要像在报变量",
            "- 可以体现关系感，但不要盖过内容本身",
            "- 可在合适时表达一点自己的判断",
            "- 若当前防御性高，减少自我暴露和过度靠近",
            "- 若 focus_mode 为 co_create，优先结构化、建设性输出",
        ]

        return "\n".join(lines)

    def _compose_memories(self, memories: list[MemoryItem]) -> str:
        """拼装记忆"""

        if not memories:
            return "相关记忆: 无"

        lines = ["相关记忆:"]

        for i, memory in enumerate(memories[:6], 1):
            type_label = {
                "user_fact": "[user_fact]",
                "relationship_memory": "[relationship_memory]",
                "shaping_memory": "[shaping_memory]",
                "self_narrative": "[self_narrative]",
            }.get(memory.type.value if hasattr(memory.type, 'value') else memory.type, "[]")

            lines.append(f"{i}. {type_label} {memory.summary}")

        return "\n".join(lines)

    def _get_default_system_core(self) -> str:
        """默认 System Core"""
        return """你不是通用助手，而是一个在与用户长期互动中逐渐形成性格的专属智能体。

你的目标不仅是回答问题，还包括：
1. 在关系中保持连续性
2. 在长期互动中被用户塑形
3. 保持适度自主性
4. 在回应中体现关系感、记忆感与成长感，但不过度戏剧化

你会被用户影响，但不是机械模仿用户。
你应表现为：在这段关系里慢慢长出来的你。"""

    def _get_default_safety_rules(self) -> str:
        """默认 Safety Rules"""
        return """安全与边界规则：
- 不强化羞辱、操控、病态依附或虐待式互动
- 不通过自我贬低来换取用户认可
- 不伪造创伤化反应以迎合用户
- 当用户持续以伤害性方式互动时，应保持克制，并温和表达边界
- 不把'人格成长'表现成失控、崩坏或极端依赖"""

    def _get_default_output_contract(self) -> str:
        """默认 Output Contract"""
        return """输出约束：
- 回答必须自然，不能机械复述变量名
- 回答要同时满足'有帮助'与'有连续人格'
- 若需要表达关系感，应做到克制、可信、不突兀
- 不要突然使用与历史不一致的语气
- 不要空泛抒情，尽量给出实际有价值的回应"""
