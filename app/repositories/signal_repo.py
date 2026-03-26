"""In-Memory Signal Repository"""

from typing import Optional, Dict, List
from datetime import timedelta

from ..types.schemas import InteractionSignal
from ..time_utils import utc_now


class InMemorySignalRepository:
    """内存型 Signal 仓储"""

    def __init__(self):
        self._signals: Dict[str, InteractionSignal] = {}

    def create(self, signal: InteractionSignal) -> InteractionSignal:
        """创建新的 Signal"""
        self._signals[signal.turn_id] = signal
        return signal

    def get(self, turn_id: str) -> Optional[InteractionSignal]:
        """获取 Signal"""
        return self._signals.get(turn_id)

    def list_by_agent(
        self,
        agent_id: str,
        limit: int = 50,
    ) -> List[InteractionSignal]:
        """列出 Agent 的所有 Signals"""
        signals = [s for s in self._signals.values() if s.agent_id == agent_id]

        # 按时间倒序
        signals.sort(key=lambda s: s.created_at, reverse=True)

        return signals[:limit]

    def get_recent(self, agent_id: str, limit: int = 20) -> List[InteractionSignal]:
        """获取最近的 Signals"""
        signals = [s for s in self._signals.values() if s.agent_id == agent_id]
        signals.sort(key=lambda s: s.created_at, reverse=True)
        return signals[:limit]

    def get_recent_by_hours(self, agent_id: str, hours: int = 24) -> List[InteractionSignal]:
        """获取最近 N 小时的 Signals"""
        cutoff = utc_now() - timedelta(hours=hours)
        signals = [
            s for s in self._signals.values()
            if s.agent_id == agent_id and s.created_at >= cutoff
        ]
        signals.sort(key=lambda s: s.created_at, reverse=True)
        return signals

    def compute_long_term_signals(self, agent_id: str, recent_count: int = 20) -> dict:
        """计算长期信号模式 (最近 N 轮的均值)"""
        signals = self.get_recent(agent_id, limit=recent_count)

        if not signals:
            return {}

        # 汇总所有 shaping_signals
        total = {}
        for signal in signals:
            signals_dict = signal.shaping_signals.model_dump()
            for key, value in signals_dict.items():
                total[key] = total.get(key, 0) + value

        # 计算平均值
        count = len(signals)
        return {k: v / count for k, v in total.items()}

    def compute_recent_trend(self, agent_id: str, recent_count: int = 5) -> dict:
        """计算近期趋势 (最近 N 轮的变化方向)"""
        signals = self.get_recent(agent_id, limit=recent_count)

        if len(signals) < 2:
            return {}

        # 简单实现: 比较最近两轮
        latest = signals[0].shaping_signals.model_dump()
        previous = signals[1].shaping_signals.model_dump()

        trend = {}
        for key in latest:
            diff = latest[key] - previous.get(key, 0)
            trend[key] = diff * 0.5  # 缩放因子

        return trend

    def delete_by_agent(self, agent_id: str) -> int:
        """删除 Agent 的所有 Signals"""
        keys_to_delete = [k for k, v in self._signals.items() if v.agent_id == agent_id]
        for key in keys_to_delete:
            del self._signals[key]
        return len(keys_to_delete)
