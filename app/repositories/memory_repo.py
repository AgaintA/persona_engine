"""In-Memory Memory Repository"""

from typing import Optional, Dict, List
from datetime import datetime

from ..types.schemas import MemoryItem
from ..types.enums import MemoryType


class InMemoryMemoryRepository:
    """内存型 Memory 仓储"""

    def __init__(self):
        self._memories: Dict[str, MemoryItem] = {}

    def create(self, memory: MemoryItem) -> MemoryItem:
        """创建新的 Memory"""
        self._memories[memory.memory_id] = memory
        return memory

    def get(self, memory_id: str) -> Optional[MemoryItem]:
        """获取 Memory"""
        return self._memories.get(memory_id)

    def update(self, memory: MemoryItem) -> MemoryItem:
        """更新 Memory"""
        self._memories[memory.memory_id] = memory
        return memory

    def delete(self, memory_id: str) -> bool:
        """删除 Memory"""
        if memory_id in self._memories:
            del self._memories[memory_id]
            return True
        return False

    def list_by_agent(
        self,
        agent_id: str,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100,
    ) -> List[MemoryItem]:
        """列出 Agent 的所有 Memories"""
        memories = [m for m in self._memories.values() if m.agent_id == agent_id]

        if memory_type:
            memories = [m for m in memories if m.type == memory_type]

        # 按 salience 和 recency 排序
        memories.sort(key=lambda m: (m.salience * 0.6 + m.recency * 0.4), reverse=True)

        return memories[:limit]

    def search_by_tags(
        self,
        agent_id: str,
        tags: List[str],
        limit: int = 10,
    ) -> List[MemoryItem]:
        """按标签搜索 Memories"""
        memories = self.list_by_agent(agent_id, limit=100)

        results = []
        for memory in memories:
            if any(tag in memory.retrieval_tags for tag in tags):
                results.append(memory)

        results.sort(key=lambda m: (m.salience * 0.6 + m.recency * 0.4), reverse=True)
        return results[:limit]

    def find_similar(self, agent_id: str, summary: str, threshold: float = 0.8) -> Optional[MemoryItem]:
        """查找相似的 Memory (简单实现: 关键词匹配)"""
        memories = self.list_by_agent(agent_id, limit=50)

        for memory in memories:
            # 简单的相似度检查: 是否有共同关键词
            summary_words = set(summary.lower().split())
            memory_words = set(memory.summary.lower().split())
            common = summary_words & memory_words

            if len(common) >= 2:  # 有2个以上共同关键词
                return memory

        return None

    def merge(self, existing: MemoryItem, new_summary: str, new_detail: str) -> MemoryItem:
        """合并相似的 Memory"""
        existing.summary = new_summary
        existing.detail = new_detail
        existing.confidence = min(existing.confidence + 0.1, 1.0)
        existing.last_used_at = datetime.utcnow()
        return self.update(existing)

    def update_last_used(self, memory_id: str) -> Optional[MemoryItem]:
        """更新最后使用时间"""
        memory = self.get(memory_id)
        if memory:
            memory.last_used_at = datetime.utcnow()
            return self.update(memory)
        return None

    def delete_by_agent(self, agent_id: str) -> int:
        """删除 Agent 的所有 Memories"""
        keys_to_delete = [k for k, v in self._memories.items() if v.agent_id == agent_id]
        for key in keys_to_delete:
            del self._memories[key]
        return len(keys_to_delete)
