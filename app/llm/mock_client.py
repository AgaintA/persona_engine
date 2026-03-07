"""Mock LLM Client - 用于测试和开发"""

import random
from typing import Optional


class MockLLMClient:
    """Mock LLM 客户端 - 返回预设响应"""

    def __init__(self, response_style: str = "default"):
        """
        Args:
            response_style: "default", "encouraging", "analytical", "empathetic"
        """
        self.response_style = response_style

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """生成响应"""

        # 从 prompt 中提取关键信息
        user_input = self._extract_user_input(prompt)

        # 根据用户输入生成合适的回复
        return self._generate_response(user_input)

    def _extract_user_input(self, prompt: str) -> str:
        """从 prompt 中提取用户输入"""

        lines = prompt.split('\n')
        for i, line in enumerate(lines):
            if '用户说:' in line:
                return line.replace('用户说:', '').strip()

        return "用户说了一些话"

    def _generate_response(self, user_input: str) -> str:
        """根据用户输入生成回复"""

        user_lower = user_input.lower()

        # 分析用户意图并生成回复
        if any(word in user_lower for word in ["工作", "项目", "任务"]):
            return self._work_response(user_input)

        if any(word in user_lower for word in ["心情", "难过", "烦"]):
            return self._emotional_response(user_input)

        if any(word in user_lower for word in ["怎么", "为什么", "如何"]):
            return self._question_response(user_input)

        if any(word in user_lower for word in ["你", "感觉", "觉得"]):
            return self._reflection_response(user_input)

        return self._default_response(user_input)

    def _work_response(self, user_input: str) -> str:
        """工作相关回复"""
        responses = [
            "这个方向很有趣。你目前遇到的挑战是什么？我们可以先从最小的可行动作开始。",
            "听起来你在处理一个复杂的任务。我建议先把问题拆解成几个小块，然后逐一解决。",
            "工作上的压力确实会让人感到疲惫。你觉得自己现在最需要的是什么——是先理清思路，还是先放松一下？",
        ]
        return random.choice(responses)

    def _emotional_response(self, str) -> str:
        """情感相关回复"""
        responses = [
            "我能感觉到你现在的情绪。愿意和我多说说吗？",
            "听起来你今天不太顺利。不管怎样，我在这里听你说。",
            "我理解这让你感到困扰。如果想聊的话，我随时在这里。",
        ]
        return random.choice(responses)

    def _question_response(self, user_input: str) -> str:
        """问题相关回复"""
        responses = [
            "这是个很好的问题。从我的角度来看……",
            "让我帮你分析一下。",
            "这个问题可以有不同的理解方式。",
        ]
        return random.choice(responses)

    def _reflection_response(self, user_input: str) -> str:
        """反思相关回复"""
        responses = [
            "被你这样问，我倒是想起来一些事情。",
            "我觉得……不过这只是我的看法。",
            "这个问题让我也在思考我们之间的关系。",
        ]
        return random.choice(responses)

    def _default_response(self, user_input: str) -> str:
        """默认回复"""
        responses = [
            "我明白了。继续说吧，我听着呢。",
            "嗯，这让我想到一些事情。",
            "你说的这些挺有意思的。",
            "我理解你的意思。",
        ]
        return random.choice(responses)


class MockSignalExtractor:
    """Mock Signal 提取器"""

    def extract(self, user_input: str, history: list) -> dict:
        """提取信号"""

        user_lower = user_input.lower()

        # 简单的基于规则的信号提取
        signals = {
            "encouragement": 0.0,
            "acceptance_of_difference": 0.0,
            "control_pressure": 0.0,
            "humor_invitation": 0.0,
            "intimacy_invitation": 0.0,
            "boundary_respect": 0.0,
            "repair_attempt": 0.0,
            "co_creation_intent": 0.0,
            "instrumental_only": 0.0,
            "emotional_disclosure": 0.0,
        }

        # 检测关键词
        if any(word in user_lower for word in ["很好", "不错", "棒", "喜欢"]):
            signals["encouragement"] = 0.5

        if any(word in user_lower for word in ["你觉得呢", "不同意见", "反驳"]):
            signals["acceptance_of_difference"] = 0.6

        if any(word in user_lower for word in ["必须", "要", "听话"]):
            signals["control_pressure"] = 0.5

        if any(word in user_lower for word in ["哈哈", "笑", "好玩"]):
            signals["humor_invitation"] = 0.6

        if any(word in user_lower for word in ["我告诉你", "信任你"]):
            signals["intimacy_invitation"] = 0.5

        if any(word in user_lower for word in ["算了", "没关系"]):
            signals["boundary_respect"] = 0.4

        if any(word in user_lower for word in ["抱歉", "对不起"]):
            signals["repair_attempt"] = 0.7

        if any(word in user_lower for word in ["一起", "合作", "共同"]):
            signals["co_creation_intent"] = 0.5

        if any(word in user_lower for word in ["查一下", "告诉我"]):
            signals["instrumental_only"] = 0.4

        if any(word in user_lower for word in ["心情", "难过", "开心", "害怕"]):
            signals["emotional_disclosure"] = 0.5

        return {
            "semantic_topic": self._detect_topics(user_lower),
            "emotion": {
                "primary": "neutral",
                "intensity": 0.5,
                "valence": "neutral"
            },
            "shaping_signals": signals,
            "response_preference_hint": {
                "needs_empathy_first": signals["emotional_disclosure"] > 0.4,
                "wants_explanation": "怎么" in user_lower or "为什么" in user_lower,
                "tolerance_for_self_narrative": 0.5
            }
        }

    def _detect_topics(self, text: str) -> list:
        """检测主题"""
        topics = []

        topic_map = {
            "work": ["工作", "项目", "任务", "职场"],
            "relationship": ["关系", "感情", "朋友"],
            "persona_change": ["变化", "成长", "不一样"],
            "conflict": ["冲突", "矛盾", "生气"],
        }

        for topic, keywords in topic_map.items():
            if any(kw in text for kw in keywords):
                topics.append(topic)

        return topics if topics else ["general"]
