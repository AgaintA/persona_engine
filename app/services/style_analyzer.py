"""Style Analyzer - 对话风格分析"""

from typing import Dict, List, Optional
from collections import Counter


class StyleAnalyzer:
    """分析用户的对话风格"""

    def __init__(self):
        self.history: List[Dict] = []
        self.max_history = 20

    def add_message(self, user_input: str, signal_data: Dict):
        """记录用户消息"""
        self.history.append({
            "text": user_input,
            "signal": signal_data,
            "length": len(user_input),
            "word_count": len(user_input.split()),
        })

        if len(self.history) > self.max_history:
            self.history.pop(0)

    def analyze_style(self) -> Dict:
        """分析整体风格"""
        if not self.history:
            return self._default_style()

        # 分析各项指标
        avg_length = sum(m["length"] for m in self.history) / len(self.history)
        avg_words = sum(m["word_count"] for m in self.history) / len(self.history)

        # 情绪倾向
        emotions = [m["signal"].get("emotion", {}).get("valence", "neutral") for m in self.history]
        emotion_counter = Counter(emotions)
        dominant_emotion = emotion_counter.most_common(1)[0][0] if emotion_counter else "neutral"

        # 表达模式
        signals = [m["signal"].get("shaping_signals", {}) for m in self.history]

        disclosure_score = sum(s.get("emotional_disclosure", 0) for s in signals) / len(signals)
        question_score = sum(1 for m in self.history if "?" in m["text"]) / len(self.history)
        exclamation_score = sum(m["text"].count("!") for m in self.history) / len(self.history)

        # 风格类型判断
        style_type = self._determine_style_type(
            avg_length=avg_length,
            disclosure_score=disclosure_score,
            question_score=question_score,
            dominant_emotion=dominant_emotion,
        )

        return {
            "avg_message_length": round(avg_length, 1),
            "avg_word_count": round(avg_words, 1),
            "dominant_emotion": dominant_emotion,
            "disclosure_tendency": round(disclosure_score, 2),
            "question_frequency": round(question_score, 2),
            "exclamation_frequency": round(exclamation_score, 2),
            "style_type": style_type,
        }

    def _determine_style_type(
        self,
        avg_length: float,
        disclosure_score: float,
        question_score: float,
        dominant_emotion: str,
    ) -> str:
        """判断风格类型"""
        if disclosure_score > 0.4 and avg_length > 30:
            return "deep_sharer"  # 深度分享型
        elif question_score > 0.3:
            return "inquisitive"  # 好奇提问型
        elif avg_length < 15:
            return "concise"  # 简洁干练型
        elif dominant_emotion == "positive":
            return "optimistic"  # 乐观积极型
        elif dominant_emotion == "negative":
            return "contemplative"  # 内省思考型
        else:
            return "balanced"  # 平衡型

    def get_style_description(self) -> str:
        """获取风格描述"""
        style = self.analyze_style()

        style_labels = {
            "deep_sharer": "你倾向于分享深入的情感和想法",
            "inquisitive": "你很喜欢提问和探索",
            "concise": "你说话简洁明了",
            "optimistic": "你总是保持积极乐观",
            "contemplative": "你善于内省和思考",
            "balanced": "你的表达方式很平衡",
        }

        descriptions = [style_labels.get(style["style_type"], "")]

        if style["disclosure_tendency"] > 0.3:
            descriptions.append("愿意敞开心扉")
        if style["question_frequency"] > 0.2:
            descriptions.append("喜欢互动交流")
        if style["exclamation_frequency"] > 0.1:
            descriptions.append("表达比较激动")

        return " | ".join(descriptions) if descriptions else "逐渐了解中..."

    def _default_style(self) -> Dict:
        """默认风格"""
        return {
            "avg_message_length": 0,
            "avg_word_count": 0,
            "dominant_emotion": "neutral",
            "disclosure_tendency": 0,
            "question_frequency": 0,
            "exclamation_frequency": 0,
            "style_type": "unknown",
        }

    def adapt_response_style(self, base_response: str, style: Dict) -> str:
        """根据用户风格调整回复"""
        style_type = style.get("style_type", "balanced")

        # 根据风格添加不同的开头
        prefixes = {
            "deep_sharer": "谢谢你愿意分享这些，",
            "inquisitive": "好问题！",
            "concise": "明白了。",
            "optimistic": "很高兴看到你这么积极！",
            "contemplative": "我能感受到你在思考...",
            "balanced": "",
        }

        prefix = prefixes.get(style_type, "")

        if prefix and not base_response.startswith(prefix):
            return prefix + base_response

        return base_response
