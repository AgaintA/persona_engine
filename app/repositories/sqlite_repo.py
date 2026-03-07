"""SQLite Repository - 持久化仓储"""

import json
from datetime import datetime
from typing import Optional, List
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from .db_models import Base, AgentModel, MemoryModel, EventModel, SignalModel
from ..types.schemas import (
    TraitSnapshot, RelationshipSnapshot, CurrentState, AgentProfile,
    MemoryItem, EventItem, InteractionSignal
)
from ..types.enums import RelationshipStage, Mood, FocusMode


class SQLiteAgentRepository:
    """Agent SQLite 仓储"""

    def __init__(self, db_path: str = "data/persona.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _get_session(self) -> Session:
        return self.Session()

    def create(self, agent_id: str, user_id: str) -> AgentProfile:
        """创建新 Agent"""
        session = self._get_session()
        try:
            existing = session.query(AgentModel).filter_by(id=agent_id).first()
            if existing:
                return self.get(agent_id)

            agent = AgentModel(
                id=agent_id,
                user_id=user_id,
                warmth=70,
                initiative=55,
                humor=35,
                trust=60,
                independence=58,
                boundary=52,
                stability=68,
                expressiveness=60,
                reflectiveness=58,
                depth_preference=65,
                stage="init",
                intimacy=30,
                safety=40,
                repair_capacity=30,
                mutuality=35,
                shared_worldness=15,
                ritual_density=5,
                volatility=20,
                mood="calm",
                energy=60,
                closeness=40,
                defensiveness=20,
                play_mode=20,
                focus_mode="assist",
                total_turns=0,
            )
            session.add(agent)
            session.commit()
            return self._to_profile(agent)
        finally:
            session.close()

    def get(self, agent_id: str) -> AgentProfile:
        """获取 Agent"""
        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            if not agent:
                raise ValueError(f"Agent {agent_id} not found")
            return self._to_profile(agent)
        finally:
            session.close()

    def update(self, agent_id: str, profile: AgentProfile) -> AgentProfile:
        """更新 Agent"""
        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            if not agent:
                raise ValueError(f"Agent {agent_id} not found")

            # Update traits
            traits = profile.traits
            agent.warmth = traits.warmth
            agent.initiative = traits.initiative
            agent.humor = traits.humor
            agent.trust = traits.trust
            agent.independence = traits.independence
            agent.boundary = traits.boundary
            agent.stability = traits.stability
            agent.expressiveness = traits.expressiveness
            agent.reflectiveness = traits.reflectiveness
            agent.depth_preference = traits.depth_preference

            # Update relationship
            rel = profile.relationship
            agent.stage = rel.stage.value
            agent.intimacy = rel.intimacy
            agent.safety = rel.safety
            agent.repair_capacity = rel.repair_capacity
            agent.mutuality = rel.mutuality
            agent.shared_worldness = rel.shared_worldness
            agent.ritual_density = rel.ritual_density
            agent.volatility = rel.volatility

            # Update state
            state = profile.current_state
            agent.mood = state.mood.value
            agent.energy = state.energy
            agent.closeness = state.closeness
            agent.defensiveness = state.defensiveness
            agent.play_mode = state.play_mode
            agent.focus_mode = state.focus_mode.value

            # Update meta
            agent.total_turns = profile.meta.total_turns

            # Save seed traits if available
            if hasattr(profile.meta, 'seed_traits') and profile.meta.seed_traits:
                agent.seed_traits_json = json.dumps(profile.meta.seed_traits.model_dump(), ensure_ascii=False)

            # Save long-term signals
            if hasattr(profile.meta, 'long_term_signals') and profile.meta.long_term_signals:
                agent.long_term_signals_json = json.dumps(profile.meta.long_term_signals, ensure_ascii=False)

            # Save recent trend
            if hasattr(profile.meta, 'recent_trend') and profile.meta.recent_trend:
                agent.recent_trend_json = json.dumps(profile.meta.recent_trend, ensure_ascii=False)

            agent.updated_at = datetime.utcnow()
            session.commit()
            return self._to_profile(agent)
        finally:
            session.close()

    def delete(self, agent_id: str):
        """删除 Agent"""
        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            if agent:
                session.delete(agent)
                session.commit()
        finally:
            session.close()

    def _to_profile(self, agent: AgentModel) -> AgentProfile:
        """转换为 AgentProfile"""
        # Parse seed traits
        seed_traits = {}
        if agent.seed_traits_json:
            try:
                seed_traits = json.loads(agent.seed_traits_json)
            except:
                pass

        # Parse long-term signals
        long_term_signals = {}
        if agent.long_term_signals_json:
            try:
                long_term_signals = json.loads(agent.long_term_signals_json)
            except:
                pass

        # Parse recent trend
        recent_trend = {}
        if agent.recent_trend_json:
            try:
                recent_trend = json.loads(agent.recent_trend_json)
            except:
                pass

        traits = TraitSnapshot(
            warmth=agent.warmth,
            initiative=agent.initiative,
            humor=agent.humor,
            trust=agent.trust,
            independence=agent.independence,
            boundary=agent.boundary,
            stability=agent.stability,
            expressiveness=agent.expressiveness,
            reflectiveness=agent.reflectiveness,
            depth_preference=agent.depth_preference,
        )

        relationship = RelationshipSnapshot(
            stage=RelationshipStage(agent.stage),
            intimacy=agent.intimacy,
            safety=agent.safety,
            repair_capacity=agent.repair_capacity,
            mutuality=agent.mutuality,
            shared_worldness=agent.shared_worldness,
            ritual_density=agent.ritual_density,
            volatility=agent.volatility,
        )

        current_state = CurrentState(
            mood=Mood(agent.mood),
            energy=agent.energy,
            closeness=agent.closeness,
            defensiveness=agent.defensiveness,
            play_mode=agent.play_mode,
            focus_mode=FocusMode(agent.focus_mode),
        )

        from ..types.schemas import AgentMeta
        meta = AgentMeta(
            total_turns=agent.total_turns,
            created_at=agent.created_at,
            updated_at=agent.updated_at,
            seed_traits=TraitSnapshot(**seed_traits) if seed_traits else None,
            long_term_signals=long_term_signals,
            recent_trend=recent_trend,
        )

        return AgentProfile(
            agent_id=agent.id,
            user_id=agent.user_id,
            traits=traits,
            relationship=relationship,
            current_state=current_state,
            meta=meta,
        )


class SQLiteMemoryRepository:
    """Memory SQLite 仓储"""

    def __init__(self, db_path: str = "data/persona.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _get_session(self):
        return self.Session()

    def add(self, agent_id: str, user_id: str, memory: MemoryItem):
        """添加记忆"""
        session = self._get_session()
        try:
            record = MemoryModel(
                agent_id=agent_id,
                user_id=user_id,
                memory_type=memory.memory_type.value,
                content=memory.content,
                salience=memory.salience,
                metadata_json=json.dumps(memory.metadata, ensure_ascii=False),
            )
            session.add(record)
            session.commit()
        finally:
            session.close()

    def get_by_type(self, agent_id: str, memory_type: str) -> List[MemoryItem]:
        """按类型获取记忆"""
        session = self._get_session()
        try:
            records = session.query(MemoryModel).filter_by(
                agent_id=agent_id,
                memory_type=memory_type
            ).all()

            return [
                MemoryItem(
                    memory_type=record.memory_type,
                    content=record.content,
                    salience=record.salience,
                    metadata=json.loads(record.metadata_json or "{}"),
                )
                for record in records
            ]
        finally:
            session.close()

    def get_all(self, agent_id: str) -> List[MemoryItem]:
        """获取所有记忆"""
        session = self._get_session()
        try:
            records = session.query(MemoryModel).filter_by(agent_id=agent_id).all()
            return [
                MemoryItem(
                    memory_type=record.memory_type,
                    content=record.content,
                    salience=record.salience,
                    metadata=json.loads(record.metadata_json or "{}"),
                )
                for record in records
            ]
        finally:
            session.close()


class SQLiteEventRepository:
    """Event SQLite 仓储"""

    def __init__(self, db_path: str = "data/persona.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _get_session(self):
        return self.Session()

    def add(self, agent_id: str, user_id: str, event: EventItem):
        """添加事件"""
        session = self._get_session()
        try:
            record = EventModel(
                agent_id=agent_id,
                user_id=user_id,
                event_type=event.event_type.value,
                title=event.title,
                description=event.description,
                salience=event.salience,
                impact_json=json.dumps(event.impact.model_dump(), ensure_ascii=False),
            )
            session.add(record)
            session.commit()
        finally:
            session.close()

    def get_recent(self, agent_id: str, limit: int = 10) -> List[EventItem]:
        """获取最近事件"""
        session = self._get_session()
        try:
            records = session.query(EventModel).filter_by(
                agent_id=agent_id
            ).order_by(EventModel.created_at.desc()).limit(limit).all()

            return [
                EventItem(
                    event_type=record.event_type,
                    title=record.title,
                    description=record.description,
                    salience=record.salience,
                    impact=json.loads(record.impact_json or "{}"),
                )
                for record in records
            ]
        finally:
            session.close()


class SQLiteSignalRepository:
    """Signal SQLite 仓储"""

    def __init__(self, db_path: str = "data/persona.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _get_session(self):
        return self.Session()

    def add(self, agent_id: str, user_id: str, turn_id: str, signal: InteractionSignal):
        """添加信号"""
        session = self._get_session()
        try:
            record = SignalModel(
                agent_id=agent_id,
                user_id=user_id,
                turn_id=turn_id,
                signal_json=json.dumps(signal.model_dump(), ensure_ascii=False),
            )
            session.add(record)
            session.commit()
        finally:
            session.close()

    def get_recent(self, agent_id: str, limit: int = 20) -> List[InteractionSignal]:
        """获取最近信号"""
        session = self._get_session()
        try:
            records = session.query(SignalModel).filter_by(
                agent_id=agent_id
            ).order_by(SignalModel.created_at.desc()).limit(limit).all()

            # This would need proper deserialization - simplified for now
            return []
        finally:
            session.close()
