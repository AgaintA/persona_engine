"""Memory Enhancer - 记忆强化机制"""

from typing import List, Dict, Optional
from datetime import datetime
from collections import defaultdict


class MemoryEnhancer:
    """记忆强化机制 - 重要事件对人格的长期影响"""

    def __init__(self):
        # 重要事件标记
        self.significant_events: List[Dict] = []
        # 事件模式追踪
        self.event_patterns: Dict[str, int] = defaultdict(int)

    def is_significant_event(
        self,
        event_type: str,
        salience: float,
        emotional_intensity: float,
    ) -> bool:
        """判断事件是否重要到需要强化记忆"""
        # 高显著度
        if salience > 0.7:
            return True

        # 强烈情绪 + 中等显著度
        if emotional_intensity > 0.6 and salience > 0.5:
            return True

        # 重复模式 (出现3次以上)
        if self.event_patterns.get(event_type, 0) >= 2 and salience > 0.4:
            return True

        return False

    def record_event(self, event_type: str, salience: float, impact: Dict):
        """记录事件用于模式检测"""
        self.event_patterns[event_type] += 1

        if self.is_significant_event(event_type, salience, impact.get("emotional_intensity", 0)):
            self.significant_events.append({
                "type": event_type,
                "salience": salience,
                "impact": impact,
                "timestamp": datetime.utcnow().isoformat(),
            })

            # 只保留最近10个重要事件
            if len(self.significant_events) > 10:
                self.significant_events.pop(0)

    def get_strongest_impact(self) -> Dict:
        """获取对人格影响最大的事件"""
        if not self.significant_events:
            return {}

        # 找出 salience 最高的事件
        strongest = max(self.significant_events, key=lambda x: x["salience"])
        return strongest

    def calculate_memory_boost(self, trait_name: str) -> float:
        """
        计算某个特质的记忆强化值
        基于相关重要事件的影响
        """
        if not self.significant_events:
            return 0.0

        total_boost = 0.0

        for event in self.significant_events:
            impact = event.get("impact", {})
            trait_impact = impact.get(trait_name, 0)

            if trait_impact != 0:
                # 近期事件影响更大
                total_boost += trait_impact * event["salience"] * 0.1

        return min(0.3, total_boost)  # 最多加成30%

    def get_persistent_narrative(self) -> str:
        """生成持久叙事 - 基于重要事件的人格故事"""
        if not self.significant_events:
            return ""

        # 按类型统计
        type_counts = defaultdict(int)
        for event in self.significant_events:
            type_counts[event["type"]] += 1

        # 生成叙事
        narratives = []

        if type_counts.get("deep_disclosure", 0) >= 2:
            narratives.append("你们有过深入的情感交流")

        if type_counts.get("co_creation_milestone", 0) >= 1:
            narratives.append("你们一起完成过一些特别的事情")

        if type_counts.get("conflict", 0) >= 1:
            narratives.append("你们曾经历过一些分歧")

        if type_counts.get("repair", 0) >= 2:
            narratives.append("但每次都能修复，关系更稳固了")

        if not narratives:
            return ""

        return "，".join(narratives) + "。"
