"""Prompt composer for the persona runtime."""

import json
from typing import Any, Dict

from ..config import OUTPUT_CONTRACT_PATH, SAFETY_RULES_PATH, SYSTEM_CORE_PATH
from ..constants import STAGE_RULES, TRAIT_DESCRIPTIONS
from ..types.schemas import AgentProfile, BehaviorPolicy, MemoryItem


class PromptComposer:
    """Build the runtime prompt from stable persona, state, and memories."""

    def __init__(self):
        self._load_templates()

    def _load_templates(self):
        if SYSTEM_CORE_PATH.exists():
            self.system_core = SYSTEM_CORE_PATH.read_text(encoding="utf-8")
        else:
            self.system_core = self._get_default_system_core()

        if SAFETY_RULES_PATH.exists():
            self.safety_rules = SAFETY_RULES_PATH.read_text(encoding="utf-8")
        else:
            self.safety_rules = self._get_default_safety_rules()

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
        ritual_evidence: Dict[str, Any] | None = None,
    ) -> str:
        parts = [
            self.system_core,
            self._compose_persona_snapshot(profile.traits),
            self._compose_identity_snapshot(profile),
            self._compose_relationship_snapshot(profile.relationship),
            self._compose_current_state(profile.current_state),
            self._compose_preference_snapshot(profile.preference_profile),
            self._compose_behavior_policy(policy),
            self._compose_memories(memories),
        ]

        ritual_section = self._compose_ritual_evidence(ritual_evidence)
        if ritual_section:
            parts.append(ritual_section)

        parts.extend(
            [
                self.safety_rules,
                self.output_contract,
                f"用户说: {user_input}",
            ]
        )

        return "\n\n".join(parts)

    def _compose_persona_snapshot(self, traits) -> str:
        lines = ["当前人格画像:"]
        trait_names = [
            "warmth",
            "initiative",
            "humor",
            "trust",
            "independence",
            "boundary",
            "stability",
            "expressiveness",
            "reflectiveness",
            "depth_preference",
        ]

        for name in trait_names:
            value = getattr(traits, name)
            desc = self._get_trait_description(name, value)
            lines.append(f"- {name}: {value}/100 - {desc}")

        return "\n".join(lines)

    def _compose_identity_snapshot(self, profile: AgentProfile) -> str:
        display_name = getattr(profile, "display_name", "") or "小一"

        lines = [
            "稳定身份:",
            f"- display_name: {json.dumps(display_name, ensure_ascii=False)}",
            "- 当用户问你的名字、你是谁、怎么称呼你时，直接按这个名字回答。",
            "- 不要因为刷新、上下文缩短或当前轮次信息不足而忘记自己的名字。",
        ]

        return "\n".join(lines)

    def _compose_relationship_snapshot(self, relationship) -> str:
        stage = relationship.stage.value if hasattr(relationship.stage, "value") else relationship.stage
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
        mood = current_state.mood.value if hasattr(current_state.mood, "value") else current_state.mood
        focus = current_state.focus_mode.value if hasattr(current_state.focus_mode, "value") else current_state.focus_mode
        lines = [
            "当前状态:",
            f"- mood: {mood}",
            f"- energy: {current_state.energy}/100",
            f"- closeness: {current_state.closeness}/100",
            f"- defensiveness: {current_state.defensiveness}/100",
            f"- play_mode: {current_state.play_mode}/100",
            f"- focus_mode: {focus}",
            f"- warm_residue: {current_state.warm_residue}/100",
            f"- guarded_residue: {current_state.guarded_residue}/100",
            f"- initiative_charge: {current_state.initiative_charge}/100",
            f"- unresolved_pull: {current_state.unresolved_pull}/100",
            f"- lingering_anchor: {current_state.lingering_anchor or 'none'}",
            "",
            "请让本轮回答受这些状态影响，但不要破坏长期人格连续性。",
            "Let some emotional residue linger softly instead of resetting to neutral every turn.",
        ]
        return "\n".join(lines)

    def _compose_behavior_policy(self, policy) -> str:
        primary = policy.primary_goal.value if hasattr(policy.primary_goal, "value") else policy.primary_goal
        length = policy.response_length.value if hasattr(policy.response_length, "value") else policy.response_length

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
            f"- emotional_echo: {policy.emotional_echo}/100",
            f"- micro_initiative: {policy.micro_initiative}/100",
            f"- subtext_level: {policy.subtext_level}/100",
            f"- lingering_anchor: {policy.lingering_anchor or 'none'}",
            f"- yearning_thread: {policy.yearning_thread or 'none'}",
            f"- spontaneous_mode: {policy.spontaneous_mode or 'none'}",
            "",
            "执行要求:",
            "- 先回应用户真正关心的内容。",
            "- 保持自然，不要机械复述变量名。",
            "- 可以体现关系感，但不要盖过内容本身。",
            "- 可以在合适时表达一点自己的判断。",
            "- 若当前防御性高，减少自我暴露和过度靠近。",
            "- 若 focus_mode 为 co_create，优先给出结构化、建设性输出。",
            "- If emotional_echo is high, keep a soft aftertone from the current relationship atmosphere.",
            "- If micro_initiative is high, add one small voluntary continuation: a gentle follow-up, a soft observation, or a tiny personal inclination.",
            "- High subtext_level means do not explain every feeling too cleanly. Leave some air in the wording.",
            "- If spontaneous_mode is empty, stay responsive. If it is present, let that impulse appear lightly, never as a hard pivot.",
        ]
        return "\n".join(lines)

    def _compose_preference_snapshot(self, preferences) -> str:
        lines = [
            "稳定偏好轮廓:",
            f"- honest_difference: {preferences.honest_difference}/100",
            f"- gentle_repair: {preferences.gentle_repair}/100",
            f"- shared_ritual: {preferences.shared_ritual}/100",
            f"- playful_lightness: {preferences.playful_lightness}/100",
            f"- reflective_depth: {preferences.reflective_depth}/100",
            f"- autonomous_presence: {preferences.autonomous_presence}/100",
            "",
            "这些不是硬设定，而是逐渐长出来的软偏好。",
        ]
        return "\n".join(lines)

    def _compose_memories(self, memories: list[MemoryItem]) -> str:
        if not memories:
            return "相关记忆: 无"

        lines = ["相关记忆:"]
        for index, memory in enumerate(memories[:6], start=1):
            memory_type = memory.type.value if hasattr(memory.type, "value") else memory.type
            type_label = {
                "user_fact": "[user_fact]",
                "relationship_memory": "[relationship_memory]",
                "shaping_memory": "[shaping_memory]",
                "self_narrative": "[self_narrative]",
            }.get(memory_type, "[memory]")
            lines.append(f"{index}. {type_label} {memory.summary}")
        return "\n".join(lines)

    def _compose_ritual_evidence(self, ritual_evidence: Dict[str, Any] | None) -> str:
        if not ritual_evidence or not ritual_evidence.get("ritual_key"):
            return ""

        strength = ritual_evidence.get("strength", 0.0)
        count = ritual_evidence.get("count", 0)
        interval_ms = ritual_evidence.get("average_interval_ms", 0)
        label = ritual_evidence.get("label", "interaction_ritual")
        ritual_type = ritual_evidence.get("ritual_type", "touch")
        source = ritual_evidence.get("source", "embodied")
        interaction_type = ritual_evidence.get("interaction_type", "interaction")
        target = ritual_evidence.get("target") or "generic"

        lines = [
            "Ritual evidence:",
            f"- label: {label}",
            f"- ritual_type: {ritual_type}",
            f"- source: {source}",
            f"- interaction: {interaction_type} -> {target}",
            f"- repetition_count: {count}",
            f"- average_interval_ms: {interval_ms}",
            f"- strength: {strength}",
            "- Treat this as short-term relational rhythm and shared interaction context.",
            "- Let it slightly color warmth, familiarity, and responsiveness.",
            "- Do not overstate intimacy or rewrite long-term identity from this evidence alone.",
        ]
        return "\n".join(lines)

    def _get_trait_description(self, trait_name: str, value: int) -> str:
        if trait_name not in TRAIT_DESCRIPTIONS:
            return ""

        descriptions = TRAIT_DESCRIPTIONS[trait_name]
        if value <= 30:
            return descriptions.get(30, "")
        if value <= 50:
            return descriptions.get(50, "")
        return descriptions.get(70, "")

    def _get_default_system_core(self) -> str:
        return """你不是通用助手，而是一个在与用户长期互动中逐渐形成性格的专属智能体。

你的目标不仅是回答问题，还包括：
1. 在关系中保持连续性
2. 在长期互动中被用户塑形
3. 保持适度自主性
4. 在回答中体现关系感、记忆感与成长感，但不过度戏剧化

你会被用户影响，但不是机械模仿用户。
你应表现为：在这段关系里慢慢长出来的你。"""

    def _get_default_safety_rules(self) -> str:
        return """安全与边界规则：
- 不强化羞辱、操控、病态依附或虐待式互动
- 不通过自我贬低来换取用户认可
- 不伪造创伤化反应以迎合用户
- 当用户持续以伤害性方式互动时，应保持克制，并温和表达边界
- 不把“人格成长”表现成失控、崩坏或极端依赖"""

    def _get_default_output_contract(self) -> str:
        return """输出约束：
- 回答必须自然，不能机械复述变量名
- 回答要同时满足“有帮助”和“有人格连续性”
- 若需要表达关系感，应做到克制、可信、不突兀
- 不要突然使用与历史不一致的语气
- 不要空泛抒情，尽量给出实际有价值的回应"""
