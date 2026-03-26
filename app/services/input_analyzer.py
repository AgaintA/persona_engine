"""Input Analyzer Service - 用户输入解析"""

import json
import re
from typing import Optional

from ..types.schemas import (
    InteractionSignal, ShapingSignals, Emotion, ResponsePreferenceHint
)
from ..types.enums import EmotionalValence
from ..constants import AGENT_ID_PREFIX, TURN_ID_PREFIX


class InputAnalyzer:
    """用户输入分析器"""

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def analyze(
        self,
        user_input: str,
        agent_id: str,
        history: list,
        turn_count: int = 1,
    ) -> InteractionSignal:
        """分析用户输入，生成 InteractionSignal"""

        turn_id = f"{TURN_ID_PREFIX}{turn_count}"

        # 如果有 LLM 客户端，使用 LLM 解析
        if self.llm_client:
            return self._analyze_with_llm(user_input, agent_id, history, turn_id)

        # 否则使用基于规则的简单解析
        return self._analyze_with_rules(user_input, agent_id, history, turn_id)

    def _analyze_with_llm(
        self,
        user_input: str,
        agent_id: str,
        history: list,
        turn_id: str,
    ) -> InteractionSignal:
        """使用 LLM 进行输入分析"""

        prompt = f"""请分析以下用户输入，提取结构化信息。

用户输入: {user_input}

请返回以下 JSON 格式:
{{
    "semantic_topic": ["主题1", "主题2"],
    "emotion": {{
        "primary": "情绪类型",
        "intensity": 0.0-1.0,
        "valence": "positive/negative/neutral/neutral_positive/neutral_negative"
    }},
    "shaping_signals": {{
        "encouragement": 0.0-1.0,
        "acceptance_of_difference": 0.0-1.0,
        "control_pressure": 0.0-1.0,
        "humor_invitation": 0.0-1.0,
        "intimacy_invitation": 0.0-1.0,
        "boundary_respect": 0.0-1.0,
        "repair_attempt": 0.0-1.0,
        "co_creation_intent": 0.0-1.0,
        "instrumental_only": 0.0-1.0,
        "emotional_disclosure": 0.0-1.0
    }},
    "response_preference_hint": {{
        "needs_empathy_first": true/false,
        "wants_explanation": true/false,
        "tolerance_for_self_narrative": 0.0-1.0
    }}
}}

只返回 JSON，不要其他内容。"""

        try:
            response = self.llm_client.generate(prompt, temperature=0.3)

            # 尝试提取 JSON
            response = response.strip()
            # 如果响应包含其他内容，尝试提取 JSON 部分
            if not response.startswith("{"):
                # 尝试找到 JSON 开始位置
                json_start = response.find("{")
                if json_start >= 0:
                    response = response[json_start:]
                json_end = response.rfind("}")
                if json_end >= 0:
                    response = response[:json_end+1]

            data = json.loads(response)

            # 构建信号
            emotion = Emotion(
                primary=data.get("emotion", {}).get("primary", "neutral"),
                intensity=float(data.get("emotion", {}).get("intensity", 0.5)),
                valence=EmotionalValence(data.get("emotion", {}).get("valence", "neutral")),
            )

            shaping_signals = ShapingSignals(
                **{k: float(v) for k, v in data.get("shaping_signals", {}).items()}
            )

            hint_data = data.get("response_preference_hint", {})
            response_hint = ResponsePreferenceHint(
                needs_empathy_first=hint_data.get("needs_empathy_first", False),
                wants_explanation=hint_data.get("wants_explanation", False),
                tolerance_for_self_narrative=hint_data.get("tolerance_for_self_narrative", 0.5),
            )

            return InteractionSignal(
                turn_id=turn_id,
                agent_id=agent_id,
                user_input=user_input,
                semantic_topic=data.get("semantic_topic", []),
                emotion=emotion,
                shaping_signals=shaping_signals,
                event_candidates=data.get("event_candidates", []),
                response_preference_hint=response_hint,
            )

        except Exception as e:
            # LLM 解析失败，回退到规则
            print(f"LLM analysis failed, falling back to rules: {e}")
            return self._analyze_with_rules(user_input, agent_id, [], turn_id)

    def _analyze_with_rules(
        self,
        user_input: str,
        agent_id: str,
        history: list,
        turn_id: str,
    ) -> InteractionSignal:
        """基于规则的简单解析"""

        user_input_lower = user_input.lower()

        # 1. 情绪分析
        emotion = self._analyze_emotion(user_input_lower)

        # 2. 塑形信号分析
        shaping_signals = self._analyze_shaping_signals(user_input_lower)

        # 3. 语义主题
        topics = self._detect_topics(user_input_lower)

        # 4. 响应偏好
        response_hint = self._analyze_response_preference(user_input_lower)

        return InteractionSignal(
            turn_id=turn_id,
            agent_id=agent_id,
            user_input=user_input,
            semantic_topic=topics,
            emotion=emotion,
            shaping_signals=shaping_signals,
            event_candidates=[],
            response_preference_hint=response_hint,
        )

    def _analyze_emotion(self, text: str) -> Emotion:
        """分析情绪"""
        emotion_map = {
            "sad": ("sad", 0.7, EmotionalValence.NEGATIVE),
            "happy": ("happy", 0.6, EmotionalValence.POSITIVE),
            "angry": ("angry", 0.8, EmotionalValence.NEGATIVE),
            "worried": ("worried", 0.6, EmotionalValence.NEGATIVE),
            "excited": ("excited", 0.7, EmotionalValence.POSITIVE),
            "curious": ("curious", 0.5, EmotionalValence.NEUTRAL_POSITIVE),
            "frustrated": ("frustrated", 0.7, EmotionalValence.NEGATIVE),
            "confused": ("confused", 0.5, EmotionalValence.NEUTRAL_NEGATIVE),
        }

        for keyword, (emotion, intensity, valence) in emotion_map.items():
            if keyword in text:
                return Emotion(primary=emotion, intensity=intensity, valence=valence)

        return Emotion(primary="neutral", intensity=0.5, valence=EmotionalValence.NEUTRAL)

    def _analyze_shaping_signals(self, text: str) -> ShapingSignals:
        """分析塑形信号"""

        signals = ShapingSignals()

        # 鼓励信号
        if any(word in text for word in ["很好", "不错", "对的", "同意", "棒", "喜欢"]):
            signals.encouragement += 0.4

        # 接纳不同意见
        if any(word in text for word in ["你觉得呢", "你的看法", "不同意见", "反驳", "不同意"]):
            signals.acceptance_of_difference += 0.5

        # 控制压力
        if any(word in text for word in ["必须", "要", "听话", "照做", "不要问"]):
            signals.control_pressure += 0.4

        # 幽默邀请
        if any(word in text for word in ["哈哈", "笑", "好玩", "逗", "有趣"]):
            signals.humor_invitation += 0.5

        # 亲密邀请
        if any(word in text for word in ["我告诉你", "只有你", "信任你", "跟你说"]):
            signals.intimacy_invitation += 0.4

        # 边界尊重
        if any(word in text for word in ["算了", "没关系", "不用", "随意", "你决定"]):
            signals.boundary_respect += 0.3

        # 修复尝试
        if any(word in text for word in ["抱歉", "对不起", "其实不是", "我说明白", "不好意思"]):
            signals.repair_attempt += 0.6

        # 共创意图
        if any(word in text for word in ["一起", "我们来做", "共同", "合作", "帮我"]):
            signals.co_creation_intent += 0.4

        # 纯工具
        if any(word in text for word in ["查一下", "告诉我", "给", "帮我找"]):
            signals.instrumental_only += 0.3

        # 情感暴露
        if any(word in text for word in ["我心情", "我很难过", "我害怕", "我担心", "我开心"]):
            signals.emotional_disclosure += 0.5

        # 归一化到 0-1
        return signals

    def _detect_topics(self, text: str) -> list[str]:
        """检测语义主题"""
        topics = []

        topic_keywords = {
            "work": ["工作", "项目", "任务", "职场", "同事", "老板"],
            "relationship": ["关系", "感情", "朋友", "家人", "亲密"],
            "persona_change": ["变化", "成长", "变", "不一样"],
            "product_reflection": ["系统", "设计", "产品", "方向", "方案"],
            "conflict": ["冲突", "矛盾", "分歧", "生气", "不满"],
            "repair": ["抱歉", "对不起", "修复", "解释"],
            "disclosure": ["告诉", "倾诉", "心情", "感受"],
        }

        for topic, keywords in topic_keywords.items():
            if any(kw in text for kw in keywords):
                topics.append(topic)

        return topics if topics else ["general"]

    def _analyze_response_preference(self, text: str) -> ResponsePreferenceHint:
        """分析响应偏好"""
        hint = ResponsePreferenceHint()

        # 需要先共情
        if any(word in text for word in ["心情", "难过", "伤心", "烦", "郁闷"]):
            hint.needs_empathy_first = True

        # 需要解释
        if any(word in text for word in ["为什么", "怎么回事", "解释", "怎么"]):
            hint.wants_explanation = True

        # 自我叙事容忍度
        if any(word in text for word in ["你觉得", "你认为", "你怎么看"]):
            hint.tolerance_for_self_narrative = 0.6

        return hint
