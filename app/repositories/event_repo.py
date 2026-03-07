"""In-Memory Event Repository"""

from typing import Optional, Dict, List
from datetime import datetime

from ..types.schemas import EventItem
from ..types.enums import EventType


class InMemoryEventRepository:
    """内存型 Event 仓储"""

    def __init__(self):
        self._events: Dict[str, EventItem] = {}

    def create(self, event: EventItem) -> EventItem:
        """创建新的 Event"""
        self._events[event.event_id] = event
        return event

    def get(self, event_id: str) -> Optional[EventItem]:
        """获取 Event"""
        return self._events.get(event_id)

    def list_by_agent(
        self,
        agent_id: str,
        event_type: Optional[EventType] = None,
        limit: int = 50,
    ) -> List[EventItem]:
        """列出 Agent 的所有 Events"""
        events = [e for e in self._events.values() if e.agent_id == agent_id]

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        # 按时间倒序
        events.sort(key=lambda e: e.created_at, reverse=True)

        return events[:limit]

    def list_by_type(self, agent_id: str, event_types: List[EventType]) -> List[EventItem]:
        """列出指定类型的 Events"""
        events = [e for e in self._events.values() if e.agent_id == agent_id]
        events = [e for e in events if e.event_type in event_types]
        events.sort(key=lambda e: e.created_at, reverse=True)
        return events

    def get_recent(self, agent_id: str, limit: int = 10) -> List[EventItem]:
        """获取最近的 Events"""
        events = [e for e in self._events.values() if e.agent_id == agent_id]
        events.sort(key=lambda e: e.created_at, reverse=True)
        return events[:limit]

    def get_by_turn(self, agent_id: str, turn_id: str) -> List[EventItem]:
        """获取与特定轮次关联的 Events"""
        events = [e for e in self._events.values() if e.agent_id == agent_id]
        return [e for e in events if turn_id in e.source_turns]

    def delete_by_agent(self, agent_id: str) -> int:
        """删除 Agent 的所有 Events"""
        keys_to_delete = [k for k, v in self._events.items() if v.agent_id == agent_id]
        for key in keys_to_delete:
            del self._events[key]
        return len(keys_to_delete)
