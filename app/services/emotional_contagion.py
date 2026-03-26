"""Emotional Contagion - 情绪感染机制"""

from typing import Dict
from ..types.enums import Mood, EmotionalValence


class EmotionalContagion:
    """情绪感染机制 - AI 会受用户情绪影响"""

    # 情绪感染矩阵
    CONTAGION_MAP = {
        # 用户情绪 -> AI 可能的情绪变化
        (EmotionalValence.POSITIVE, "happy"): {
            "mood_shift": "playful", "energy_boost": 5, "closeness_boost": 3
        },
        (EmotionalValence.POSITIVE, "excited"): {
            "mood_shift": "engaged", "energy_boost": 8, "closeness_boost": 2
        },
        (EmotionalValence.POSITIVE, "curious"): {
            "mood_shift": "engaged", "energy_boost": 3, "closeness_boost": 1
        },
        (EmotionalValence.NEGATIVE, "sad"): {
            "mood_shift": "softened", "energy_boost": -2, "closeness_boost": 4
        },
        (EmotionalValence.NEGATIVE, "worried"): {
            "mood_shift": "softened", "energy_boost": -1, "closeness_boost": 3
        },
        (EmotionalValence.NEGATIVE, "angry"): {
            "mood_shift": "guarded", "energy_boost": 2, "closeness_boost": -3
        },
        (EmotionalValence.NEGATIVE, "frustrated"): {
            "mood_shift": "heavy", "energy_boost": -3, "closeness_boost": 1
        },
        (EmotionalValence.NEUTRAL_POSITIVE, "curious"): {
            "mood_shift": "engaged", "energy_boost": 2, "closeness_boost": 1
        },
        (EmotionalValence.NEUTRAL_NEGATIVE, "confused"): {
            "mood_shift": "calm", "energy_boost": 0, "closeness_boost": 2
        },
    }

    def __init__(self, contagion_strength: float = 0.4):
        """
        Args:
            contagion_strength: 感染强度 0-1，越高越容易被用户情绪影响
        """
        self.contagion_strength = contagion_strength
        self.mood_memory: Dict[str, int] = {}  # 记录最近的情绪状态

    def apply_contagion(
        self,
        current_mood: Mood,
        user_emotion_valence: EmotionalValence,
        user_emotion_type: str,
        intensity: float,
    ) -> Dict:
        """
        应用情绪感染
        返回状态变化 dict
        """
        key = (user_emotion_valence.value, user_emotion_type)

        # 记录用户情绪
        self.mood_memory[key] = self.mood_memory.get(key, 0) + 1

        # 查找感染效果
        effect = self.CONTAGION_MAP.get(key, {})

        if not effect:
            return {}

        # 根据强度和持续时间计算影响
        duration_factor = min(1.0, self.mood_memory[key] / 3)  # 持续3次以上达到最大
        effective_strength = self.contagion_strength * intensity * (0.5 + 0.5 * duration_factor)

        result = {
            "mood_shift": effect.get("mood_shift"),
            "energy_delta": int(effect.get("energy_boost", 0) * effective_strength),
            "closeness_delta": int(effect.get("closeness_boost", 0) * effective_strength),
            "defensiveness_delta": -2 if user_emotion_valence == EmotionalValence.POSITIVE else 1,
        }

        return result

    def get_empathy_response(self, user_emotion_valence: EmotionalValence, user_emotion_type: str) -> str:
        """根据用户情绪生成共情回应建议"""
        key = (user_emotion_valence.value, user_emotion_type)

        empathy_map = {
            (EmotionalValence.POSITIVE, "happy"): "看到你开心我也感到高兴！",
            (EmotionalValence.POSITIVE, "excited"): "你看起来很兴奋！有什么好事吗？",
            (EmotionalValence.POSITIVE, "curious"): "你好奇的样子真可爱~",
            (EmotionalValence.NEGATIVE, "sad"): "我能感受到你的难过，想聊聊吗？",
            (EmotionalValence.NEGATIVE, "worried"): "看起来你在担心什么慢慢说~",
            (EmotionalValence.NEGATIVE, "angry"): "你好像很生气...发生什么事了？",
            (EmotionalValence.NEGATIVE, "frustrated"): "感到挫败的时候真是很难受",
        }

        return empathy_map.get(key, "")
