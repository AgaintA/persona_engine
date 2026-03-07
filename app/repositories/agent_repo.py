"""In-Memory Agent Repository"""

from typing import Optional, Dict
from datetime import datetime

from ..types.schemas import AgentProfile
from ..types.enums import AgentStatus


class InMemoryAgentRepository:
    """内存型 Agent 仓储"""

    def __init__(self):
        self._profiles: Dict[str, AgentProfile] = {}

    def create(self, agent_id: str, user_id: str, seed_archetype: str = "co_evolving_mirror") -> AgentProfile:
        """创建新的 Agent Profile"""
        profile = AgentProfile(
            agent_id=agent_id,
            user_id=user_id,
            seed_archetype=seed_archetype,
        )
        self._profiles[agent_id] = profile
        return profile

    def get(self, agent_id: str) -> Optional[AgentProfile]:
        """获取 Agent Profile"""
        return self._profiles.get(agent_id)

    def update(self, profile: AgentProfile) -> AgentProfile:
        """更新 Agent Profile"""
        profile.meta.updated_at = datetime.utcnow()
        self._profiles[profile.agent_id] = profile
        return profile

    def delete(self, agent_id: str) -> bool:
        """删除 Agent Profile"""
        if agent_id in self._profiles:
            del self._profiles[agent_id]
            return True
        return False

    def reset(self, agent_id: str) -> Optional[AgentProfile]:
        """重置 Agent 到初始状态"""
        profile = self.get(agent_id)
        if profile:
            # 重置 traits, relationship, current_state
            from ..types.schemas import TraitSnapshot, RelationshipSnapshot, CurrentState

            profile.traits = TraitSnapshot()
            profile.relationship = RelationshipSnapshot()
            profile.current_state = CurrentState()
            profile.status = AgentStatus.RESET

            # 重置为 ACTIVE
            profile.status = AgentStatus.ACTIVE

            return self.update(profile)
        return None

    def list_by_user(self, user_id: str) -> list[AgentProfile]:
        """列出用户的所有 Agents"""
        return [p for p in self._profiles.values() if p.user_id == user_id]

    def all(self) -> list[AgentProfile]:
        """获取所有 Agents"""
        return list(self._profiles.values())
