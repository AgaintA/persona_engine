"""Runtime Orchestrator - 运行时编排器"""

import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime

from ..types.schemas import (
    AgentProfile, InteractionSignal, EventItem, BehaviorPolicy,
    TraitDelta, RelationshipDelta, TurnRequest, TurnResponse
)
from ..repositories import (
    InMemoryAgentRepository,
    InMemoryMemoryRepository,
    InMemoryEventRepository,
    InMemorySignalRepository,
)
from .input_analyzer import InputAnalyzer
from .event_detector import EventDetector
from .state_engine import StateEngine
from .memory_engine import MemoryEngine
from .behavior_policy_engine import BehaviorPolicyEngine
from .prompt_composer import PromptComposer
from .evolution_engine import EvolutionEngine
from .post_processor import PostProcessor
from .drift_detector import DriftDetector
from .emotional_contagion import EmotionalContagion
from .memory_enhancer import MemoryEnhancer
from .style_analyzer import StyleAnalyzer


class RuntimeOrchestrator:
    """运行时编排器 - 串联所有服务"""

    def __init__(
        self,
        agent_repo: InMemoryAgentRepository,
        memory_repo: InMemoryMemoryRepository,
        event_repo: InMemoryEventRepository,
        signal_repo: InMemorySignalRepository,
        llm_client=None,
    ):
        # 仓储
        self.agent_repo = agent_repo
        self.memory_repo = memory_repo
        self.event_repo = event_repo
        self.signal_repo = signal_repo

        # 服务
        self.input_analyzer = InputAnalyzer(llm_client)
        self.event_detector = EventDetector()
        self.state_engine = StateEngine()
        self.memory_engine = MemoryEngine()
        self.policy_engine = BehaviorPolicyEngine()
        self.prompt_composer = PromptComposer()
        self.evolution_engine = EvolutionEngine()
        self.post_processor = PostProcessor()

        # 新增: 功能增强模块
        self.drift_detector = DriftDetector()
        self.emotional_contagion = EmotionalContagion(contagion_strength=0.4)
        self.memory_enhancer = MemoryEnhancer()
        self.style_analyzer = StyleAnalyzer()

        # LLM 客户端
        self.llm_client = llm_client

    def process_turn(self, request: TurnRequest, debug: bool = False) -> TurnResponse:
        """处理单轮对话"""

        # 1. 获取或创建 Agent Profile
        profile = self.agent_repo.get(request.agent_id)
        if not profile:
            profile = self.agent_repo.create(
                agent_id=request.agent_id,
                user_id=request.user_id,
            )

        # 2. 输入分析 - 生成 InteractionSignal
        turn_count = profile.meta.total_turns + 1
        signal = self.input_analyzer.analyze(
            user_input=request.user_input,
            agent_id=request.agent_id,
            history=[h.model_dump() for h in request.history],
            turn_count=turn_count,
        )

        # 2.1 情绪感染 - 在状态更新前应用
        contagion_effect = self.emotional_contagion.apply_contagion(
            current_mood=profile.current_state.mood,
            user_emotion_valence=signal.emotion.valence,
            user_emotion_type=signal.emotion.primary,
            intensity=signal.emotion.intensity,
        )

        # 2.2 人格漂移检测
        self.drift_detector.add_signal({
            "shaping_signals": signal.shaping_signals.model_dump(),
            "turn": turn_count,
        })
        drift_summary = self.drift_detector.get_drift_summary()

        # 3. 事件检测
        events = self.event_detector.detect(
            signal=signal,
            profile=profile,
            history=[h.model_dump() for h in request.history],
        )

        # 3.1 重要事件记录到记忆强化器
        for event in events:
            self.memory_enhancer.record_event(
                event_type=event.event_type.value,
                salience=event.salience,
                impact=event.impact.model_dump(),
            )

        # 4. 更新当前状态 (包含情绪感染效果)
        new_state = self.state_engine.update(
            current_state=profile.current_state,
            signal=signal,
        )

        # 应用情绪感染的状态变化
        if contagion_effect:
            if "energy_delta" in contagion_effect:
                new_state.energy = max(20, min(100, new_state.energy + contagion_effect["energy_delta"]))
            if "closeness_delta" in contagion_effect:
                new_state.closeness = max(10, min(95, new_state.closeness + contagion_effect["closeness_delta"]))

        # 5. 检索相关记忆
        available_memories = self.memory_repo.list_by_agent(request.agent_id)
        relevant_memories = self.memory_engine.retrieve(
            agent_id=request.agent_id,
            signal=signal,
            available_memories=available_memories,
        )

        # 5.1 添加记忆强化的持久叙事
        persistent_narrative = self.memory_enhancer.get_persistent_narrative()

        # 6. 生成行为策略
        policy = self.policy_engine.generate(
            traits=profile.traits,
            relationship=profile.relationship,
            current_state=new_state,
            signal=signal,
        )

        # 6.1 记录用户风格
        self.style_analyzer.add_message(request.user_input, signal.model_dump())
        user_style = self.style_analyzer.analyze_style()
        style_description = self.style_analyzer.get_style_description()

        # 7. 拼装 Prompt
        prompt = self.prompt_composer.compose(
            profile=profile,
            policy=policy,
            memories=relevant_memories,
            user_input=request.user_input,
        )

        # 7.1 在 prompt 中加入漂移信息 (如果检测到明显漂移)
        if drift_summary and "正在" in drift_summary:
            prompt += f"\n\n[系统提示: {drift_summary}]"

        # 7.2 在 prompt 中加入持久叙事
        if persistent_narrative:
            prompt += f"\n\n[关系背景: {persistent_narrative}]"

        # 7.3 在 prompt 中加入用户风格分析
        if style_description and len(self.style_analyzer.history) >= 3:
            prompt += f"\n\n[用户风格: {style_description}]"

        # 8. 调用 LLM 生成回复
        response_text = ""
        if self.llm_client:
            response_text = self.llm_client.generate(prompt)
        else:
            # 如果没有 LLM 客户端，返回默认回复
            response_text = "我正在思考如何回应你..."

        # 9. 后处理
        response_text = self.post_processor.process(
            response=response_text,
            profile=profile,
            signal=signal,
        )

        # 9.1 添加共情回应 (如果检测到强烈情绪)
        if contagion_effect and contagion_effect.get("mood_shift"):
            empathy = self.emotional_contagion.get_empathy_response(
                signal.emotion.valence,
                signal.emotion.primary,
            )
            if empathy and empathy not in response_text:
                response_text = empathy + " " + response_text

        # 9.2 根据用户风格调整回复
        if len(self.style_analyzer.history) >= 2:
            response_text = self.style_analyzer.adapt_response_style(response_text, user_style)

        # 10. 演化更新 - 更新 traits 和 relationship
        long_term_signals = self.signal_repo.compute_long_term_signals(request.agent_id)
        recent_trend = self.signal_repo.compute_recent_trend(request.agent_id)

        # 10.1 应用记忆强化对 trait 的加成
        boosted_traits = profile.traits.model_dump()
        for trait_name in boosted_traits:
            boost = self.memory_enhancer.calculate_memory_boost(trait_name)
            if boost > 0:
                boosted_traits[trait_name] = min(100, int(boosted_traits[trait_name] + boost * 10))

        from ..types.schemas import TraitSnapshot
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

        # 11. 更新 profile
        profile.traits = new_traits
        profile.relationship = new_relationship
        profile.current_state = new_state
        profile.meta.total_turns = turn_count
        profile.meta.last_active_at = datetime.utcnow()
        self.agent_repo.update(profile)

        # 12. 保存 Signal
        self.signal_repo.create(signal)

        # 13. 保存 Events
        for event in events:
            self.event_repo.create(event)

        # 14. 记忆写入
        should_write = self.memory_engine.should_write(
            signal=signal,
            events=events,
            trait_delta=trait_delta.model_dump(),
            relationship_delta=relationship_delta.model_dump(),
        )

        new_memories = []
        if should_write:
            memory_candidates = self.memory_engine.create_candidates(
                agent_id=request.agent_id,
                signal=signal,
                events=events,
                trait_delta=trait_delta.model_dump(),
                relationship_delta=relationship_delta.model_dump(),
            )

            for candidate in memory_candidates:
                # 检查是否有相似记忆
                similar = self.memory_repo.find_similar(request.agent_id, candidate.summary)
                if similar:
                    # 合并
                    merged = self.memory_engine.merge_similar_memories(similar, candidate)
                    self.memory_repo.update(merged)
                else:
                    # 创建新记忆
                    self.memory_repo.create(candidate)
                    new_memories.append(candidate)

        # 构建响应
        turn_id = signal.turn_id

        debug_info = None
        if debug:
            debug_info = {
                "signal": signal.model_dump(),
                "events": [e.model_dump() for e in events],
                "behavior_policy": policy.model_dump(),
                "selected_memories": [m.model_dump() for m in relevant_memories],
                "trait_delta": trait_delta.model_dump(),
                "relationship_delta": relationship_delta.model_dump(),
                "updated_traits": new_traits.model_dump(),
                "updated_relationship": new_relationship.model_dump(),
                "new_memories": [m.model_dump() for m in new_memories],
                "drift_summary": drift_summary,
                "contagion_effect": contagion_effect,
                "persistent_narrative": persistent_narrative,
                "user_style": user_style,
            }

        return TurnResponse(
            response_text=response_text,
            agent_id=request.agent_id,
            turn_id=turn_id,
            debug=debug_info,
        )

    def reset_agent(self, agent_id: str) -> Optional[AgentProfile]:
        """重置 Agent"""

        # 重置 profile
        profile = self.agent_repo.reset(agent_id)

        if profile:
            # 清除相关数据
            self.memory_repo.delete_by_agent(agent_id)
            self.event_repo.delete_by_agent(agent_id)
            self.signal_repo.delete_by_agent(agent_id)

            # 重置功能增强模块
            self.drift_detector = DriftDetector()
            self.emotional_contagion = EmotionalContagion(contagion_strength=0.4)
            self.memory_enhancer = MemoryEnhancer()
            self.style_analyzer = StyleAnalyzer()

        return profile
