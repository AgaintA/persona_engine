"""Drift Detector - 人格漂移检测"""

from typing import List, Dict, Optional
from collections import defaultdict


class DriftDetector:
    """检测用户是否在刻意塑造 AI 的某个特质"""

    def __init__(self, history_window: int = 10):
        self.history_window = history_window  # 考虑最近 N 轮
        self.signal_history: List[Dict] = []  # 存储信号历史

    def add_signal(self, signal_data: Dict):
        """记录一轮的信号"""
        self.signal_history.append(signal_data)
        # 只保留最近的历史
        if len(self.signal_history) > self.history_window:
            self.signal_history.pop(0)

    def detect_drift(self) -> Dict[str, float]:
        """
        检测人格漂移趋势
        返回: {trait_name: drift_strength}
        drift_strength > 0.3 表示明显的漂移
        """
        if len(self.signal_history) < 3:
            return {}

        # 累加所有信号
        trait_signals = defaultdict(list)

        for signal_data in self.signal_history:
            shaping = signal_data.get("shaping_signals", {})
            for signal_name, value in shaping.items():
                if value > 0.3:  # 只考虑显著的信号
                    trait_signals[signal_name].append(value)

        # 计算漂移强度
        drift_result = {}

        # 映射信号到特质
        signal_to_trait = {
            "encouragement": "warmth",
            "acceptance_of_difference": "independence",
            "humor_invitation": "humor",
            "trust": "trust",
            "intimacy_invitation": "intimacy",
            "emotional_disclosure": "warmth",
        }

        for signal, values in trait_signals.items():
            if len(values) >= 2:  # 至少出现2次
                avg_strength = sum(values) / len(values)
                frequency = len(values) / self.history_window
                drift_strength = avg_strength * frequency * 2

                trait = signal_to_trait.get(signal, signal)
                drift_result[trait] = drift_strength

        return drift_result

    def is_dominant_drift(self, trait: str, threshold: float = 0.4) -> bool:
        """判断某个特质是否正在被显著塑造"""
        drifts = self.detect_drift()
        trait_drift = drifts.get(trait, 0)

        # 如果这个特质的漂移远大于其他特质
        if trait_drift > threshold:
            other_drifts = [v for k, v in drifts.items() if k != trait]
            if not other_drifts or trait_drift > max(other_drifts) * 1.5:
                return True

        return False

    def get_drift_summary(self) -> str:
        """获取漂移摘要描述"""
        drifts = self.detect_drift()

        if not drifts:
            return "未检测到明显的人格塑造倾向"

        # 找出最强的漂移
        sorted_drifts = sorted(drifts.items(), key=lambda x: x[1], reverse=True)
        top_trait, strength = sorted_drifts[0]

        if strength < 0.2:
            return "正在自然交互中"

        trait_names = {
            "warmth": "温暖",
            "independence": "独立性",
            "humor": "幽默感",
            "trust": "信任",
            "intimacy": "亲密",
        }

        trait_name = trait_names.get(top_trait, top_trait)

        if strength > 0.6:
            return f"用户正在强烈塑造你的{trait_name}特质"
        elif strength > 0.4:
            return f"你正在向更{trait_name}的方向发展"

        return f"轻微感受到用户在关注你的{trait_name}"
