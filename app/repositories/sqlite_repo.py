"""SQLite repositories with the same interface as the in-memory stores."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Dict, List, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from .db_models import Base, AgentModel, EventModel, MemoryModel, SignalModel
from ..types.enums import EventType, FocusMode, MemoryType, Mood, RelationshipStage
from ..types.schemas import (
    AgentMeta,
    AgentProfile,
    CurrentState,
    EventItem,
    InteractionSignal,
    MemoryItem,
    PersonaCard,
    PreferenceProfile,
    RelationshipSnapshot,
    TraitSnapshot,
)
from ..time_utils import utc_now, utc_now_naive


_ENGINE_CACHE: Dict[str, object] = {}
_SESSION_CACHE: Dict[str, sessionmaker] = {}
_INITIALIZED_DATABASES: set[str] = set()


def _normalize_db_path(db_path: str) -> str:
    return ":memory:" if db_path == ":memory:" else str(Path(db_path).resolve())


def _ensure_database(db_path: str) -> sessionmaker:
    normalized = _normalize_db_path(db_path)

    if normalized not in _ENGINE_CACHE:
        if normalized != ":memory:":
            Path(normalized).parent.mkdir(parents=True, exist_ok=True)

        engine = create_engine(
            "sqlite:///:memory:" if normalized == ":memory:" else f"sqlite:///{normalized}",
            connect_args={"check_same_thread": False},
        )
        _ENGINE_CACHE[normalized] = engine
        _SESSION_CACHE[normalized] = sessionmaker(bind=engine)

    if normalized not in _INITIALIZED_DATABASES:
        Base.metadata.create_all(_ENGINE_CACHE[normalized])
        _ensure_agent_schema(_ENGINE_CACHE[normalized])
        _INITIALIZED_DATABASES.add(normalized)

    return _SESSION_CACHE[normalized]


def _json_dumps(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def _safe_json_loads(raw_value: str | None) -> dict:
    if not raw_value:
        return {}

    try:
        data = json.loads(raw_value)
    except json.JSONDecodeError:
        return {}

    return data if isinstance(data, dict) else {}


def _ensure_agent_schema(engine) -> None:
    with engine.begin() as connection:
        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(agents)")).fetchall()
        }

        if "display_name" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN display_name TEXT DEFAULT '小一'"))

        if "persona_card_json" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN persona_card_json TEXT DEFAULT '{}'"))

        if "preference_profile_json" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN preference_profile_json TEXT DEFAULT '{}'"))

        if "warm_residue" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN warm_residue INTEGER DEFAULT 20"))

        if "guarded_residue" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN guarded_residue INTEGER DEFAULT 10"))

        if "initiative_charge" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN initiative_charge INTEGER DEFAULT 22"))

        if "unresolved_pull" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN unresolved_pull INTEGER DEFAULT 18"))

        if "lingering_anchor" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN lingering_anchor TEXT DEFAULT ''"))


class _SQLiteRepositoryBase:
    def __init__(self, db_path: str = "data/persona.db"):
        self.db_path = _normalize_db_path(db_path)
        self.Session = _ensure_database(self.db_path)

    def _get_session(self) -> Session:
        return self.Session()


class SQLiteAgentRepository(_SQLiteRepositoryBase):
    """SQLite-backed Agent repository."""

    def create(self, agent_id: str, user_id: str, seed_archetype: str = "co_evolving_mirror") -> AgentProfile:
        existing = self.get(agent_id)
        if existing:
            return existing

        profile = AgentProfile(
            agent_id=agent_id,
            user_id=user_id,
            seed_archetype=seed_archetype,
        )
        return self.update(profile)

    def get(self, agent_id: str) -> Optional[AgentProfile]:
        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            return self._to_profile(agent) if agent else None
        finally:
            session.close()

    def update(self, profile_or_agent_id, profile: Optional[AgentProfile] = None) -> AgentProfile:
        profile_obj = profile or profile_or_agent_id
        agent_id = profile_obj.agent_id if hasattr(profile_obj, "agent_id") else str(profile_or_agent_id)

        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            if not agent:
                agent = AgentModel(id=profile_obj.agent_id, user_id=profile_obj.user_id)
                session.add(agent)

            traits = profile_obj.traits
            relationship = profile_obj.relationship
            state = profile_obj.current_state

            agent.user_id = profile_obj.user_id
            agent.display_name = profile_obj.display_name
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

            agent.stage = relationship.stage.value if hasattr(relationship.stage, "value") else relationship.stage
            agent.intimacy = relationship.intimacy
            agent.safety = relationship.safety
            agent.repair_capacity = relationship.repair_capacity
            agent.mutuality = relationship.mutuality
            agent.shared_worldness = relationship.shared_worldness
            agent.ritual_density = relationship.ritual_density
            agent.volatility = relationship.volatility

            agent.mood = state.mood.value if hasattr(state.mood, "value") else state.mood
            agent.energy = state.energy
            agent.closeness = state.closeness
            agent.defensiveness = state.defensiveness
            agent.play_mode = state.play_mode
            agent.focus_mode = state.focus_mode.value if hasattr(state.focus_mode, "value") else state.focus_mode
            agent.warm_residue = state.warm_residue
            agent.guarded_residue = state.guarded_residue
            agent.initiative_charge = state.initiative_charge
            agent.unresolved_pull = state.unresolved_pull
            agent.lingering_anchor = state.lingering_anchor

            agent.total_turns = profile_obj.meta.total_turns
            agent.cognitive_profile = profile_obj.meta.cognitive_profile
            agent.created_at = profile_obj.meta.created_at
            agent.updated_at = utc_now_naive()
            agent.seed_traits_json = _json_dumps(profile_obj.traits.model_dump(mode="json"))
            agent.persona_card_json = _json_dumps(profile_obj.persona_card.model_dump(mode="json"))
            agent.preference_profile_json = _json_dumps(profile_obj.preference_profile.model_dump(mode="json"))
            agent.long_term_signals_json = "{}"
            agent.recent_trend_json = "{}"

            session.commit()
            session.refresh(agent)
            return self._to_profile(agent)
        finally:
            session.close()

    def delete(self, agent_id: str) -> bool:
        session = self._get_session()
        try:
            agent = session.query(AgentModel).filter_by(id=agent_id).first()
            if not agent:
                return False
            session.delete(agent)
            session.commit()
            return True
        finally:
            session.close()

    def reset(self, agent_id: str) -> Optional[AgentProfile]:
        existing = self.get(agent_id)
        if not existing:
            return None

        profile = AgentProfile(
            agent_id=existing.agent_id,
            user_id=existing.user_id,
            display_name=existing.display_name,
            persona_card=existing.persona_card,
        )
        profile.meta.created_at = existing.meta.created_at
        return self.update(profile)

    def list_by_user(self, user_id: str) -> List[AgentProfile]:
        session = self._get_session()
        try:
            records = session.query(AgentModel).filter_by(user_id=user_id).all()
            return [self._to_profile(record) for record in records]
        finally:
            session.close()

    def all(self) -> List[AgentProfile]:
        session = self._get_session()
        try:
            return [self._to_profile(record) for record in session.query(AgentModel).all()]
        finally:
            session.close()

    def _to_profile(self, agent: AgentModel) -> AgentProfile:
        persona_card_payload = _safe_json_loads(getattr(agent, "persona_card_json", "{}"))
        preference_payload = _safe_json_loads(getattr(agent, "preference_profile_json", "{}"))
        return AgentProfile(
            agent_id=agent.id,
            user_id=agent.user_id,
            display_name=getattr(agent, "display_name", "小一") or "小一",
            traits=TraitSnapshot(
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
            ),
            relationship=RelationshipSnapshot(
                stage=RelationshipStage(agent.stage),
                intimacy=agent.intimacy,
                safety=agent.safety,
                repair_capacity=agent.repair_capacity,
                mutuality=agent.mutuality,
                shared_worldness=agent.shared_worldness,
                ritual_density=agent.ritual_density,
                volatility=agent.volatility,
            ),
            current_state=CurrentState(
                mood=Mood(agent.mood),
                energy=agent.energy,
                closeness=agent.closeness,
                defensiveness=agent.defensiveness,
                play_mode=agent.play_mode,
                focus_mode=FocusMode(agent.focus_mode),
                warm_residue=getattr(agent, "warm_residue", 20),
                guarded_residue=getattr(agent, "guarded_residue", 10),
                initiative_charge=getattr(agent, "initiative_charge", 22),
                unresolved_pull=getattr(agent, "unresolved_pull", 18),
                lingering_anchor=getattr(agent, "lingering_anchor", "") or "",
            ),
            preference_profile=PreferenceProfile(**preference_payload),
            persona_card=PersonaCard(**persona_card_payload),
            meta=AgentMeta(
                created_at=agent.created_at,
                updated_at=agent.updated_at,
                total_turns=agent.total_turns,
                last_active_at=agent.updated_at,
                cognitive_profile=getattr(agent, "cognitive_profile", "default_companion_policy"),
            ),
        )


class SQLiteMemoryRepository(_SQLiteRepositoryBase):
    """SQLite-backed Memory repository."""

    def create(self, memory: MemoryItem) -> MemoryItem:
        session = self._get_session()
        try:
            existing = self._find_record(session, memory.memory_id)
            payload = memory.model_dump(mode="json")

            if existing:
                existing.user_id = memory.agent_id
                existing.memory_type = memory.type.value
                existing.content = memory.summary
                existing.salience = memory.salience
                existing.last_mentioned_at = memory.last_used_at or utc_now()
                existing.metadata_json = _json_dumps(payload)
            else:
                session.add(
                    MemoryModel(
                        agent_id=memory.agent_id,
                        user_id=memory.agent_id,
                        memory_type=memory.type.value,
                        content=memory.summary,
                        salience=memory.salience,
                        last_mentioned_at=memory.last_used_at or utc_now(),
                        mention_count=max(1, len(memory.source_turns)),
                        created_at=memory.created_at,
                        metadata_json=_json_dumps(payload),
                    )
                )

            session.commit()
            return memory
        finally:
            session.close()

    def get(self, memory_id: str) -> Optional[MemoryItem]:
        session = self._get_session()
        try:
            record = self._find_record(session, memory_id)
            return self._to_memory(record) if record else None
        finally:
            session.close()

    def update(self, memory: MemoryItem) -> MemoryItem:
        return self.create(memory)

    def delete(self, memory_id: str) -> bool:
        session = self._get_session()
        try:
            record = self._find_record(session, memory_id)
            if not record:
                return False
            session.delete(record)
            session.commit()
            return True
        finally:
            session.close()

    def list_by_agent(
        self,
        agent_id: str,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100,
    ) -> List[MemoryItem]:
        session = self._get_session()
        try:
            records = session.query(MemoryModel).filter_by(agent_id=agent_id).all()
            memories = [self._to_memory(record) for record in records]
            if memory_type:
                memories = [memory for memory in memories if memory.type == memory_type]
            memories.sort(key=lambda m: (m.salience * 0.6 + m.recency * 0.4), reverse=True)
            return memories[:limit]
        finally:
            session.close()

    def search_by_tags(self, agent_id: str, tags: List[str], limit: int = 10) -> List[MemoryItem]:
        matches = [memory for memory in self.list_by_agent(agent_id, limit=100) if any(tag in memory.retrieval_tags for tag in tags)]
        matches.sort(key=lambda m: (m.salience * 0.6 + m.recency * 0.4), reverse=True)
        return matches[:limit]

    def find_similar(self, agent_id: str, summary: str, threshold: float = 0.8) -> Optional[MemoryItem]:
        summary_words = set(summary.lower().split())
        for memory in self.list_by_agent(agent_id, limit=50):
            common = summary_words & set(memory.summary.lower().split())
            if len(common) >= 2:
                return memory
        return None

    def merge(self, existing: MemoryItem, new_summary: str, new_detail: str) -> MemoryItem:
        existing.summary = new_summary
        existing.detail = new_detail
        existing.confidence = min(existing.confidence + 0.1, 1.0)
        existing.last_used_at = utc_now()
        return self.update(existing)

    def update_last_used(self, memory_id: str) -> Optional[MemoryItem]:
        memory = self.get(memory_id)
        if not memory:
            return None
        memory.last_used_at = utc_now()
        return self.update(memory)

    def delete_by_agent(self, agent_id: str) -> int:
        session = self._get_session()
        try:
            deleted = session.query(MemoryModel).filter_by(agent_id=agent_id).delete()
            session.commit()
            return deleted
        finally:
            session.close()

    def _find_record(self, session: Session, memory_id: str) -> Optional[MemoryModel]:
        for record in session.query(MemoryModel).all():
            payload = self._load_metadata(record.metadata_json)
            if payload.get("memory_id") == memory_id:
                return record
        return None

    def _load_metadata(self, metadata_json: str) -> dict:
        try:
            return json.loads(metadata_json or "{}")
        except json.JSONDecodeError:
            return {}

    def _to_memory(self, record: MemoryModel) -> MemoryItem:
        payload = self._load_metadata(record.metadata_json)
        if payload:
            return MemoryItem(**payload)

        return MemoryItem(
            memory_id=f"sqlite_mem_{record.id}",
            agent_id=record.agent_id,
            type=MemoryType(record.memory_type),
            summary=record.content,
            salience=record.salience,
            created_at=record.created_at,
        )


class SQLiteEventRepository(_SQLiteRepositoryBase):
    """SQLite-backed Event repository."""

    def create(self, event: EventItem) -> EventItem:
        session = self._get_session()
        try:
            existing = self._find_record(session, event.event_id)
            payload = event.model_dump(mode="json")

            if existing:
                existing.event_type = event.event_type.value
                existing.title = event.title
                existing.description = event.summary
                existing.salience = event.salience
                existing.impact_json = _json_dumps(payload)
            else:
                session.add(
                    EventModel(
                        agent_id=event.agent_id,
                        user_id=event.agent_id,
                        event_type=event.event_type.value,
                        title=event.title,
                        description=event.summary,
                        salience=event.salience,
                        impact_json=_json_dumps(payload),
                        created_at=event.created_at,
                    )
                )

            session.commit()
            return event
        finally:
            session.close()

    def get(self, event_id: str) -> Optional[EventItem]:
        session = self._get_session()
        try:
            record = self._find_record(session, event_id)
            return self._to_event(record) if record else None
        finally:
            session.close()

    def list_by_agent(
        self,
        agent_id: str,
        event_type: Optional[EventType] = None,
        limit: int = 50,
    ) -> List[EventItem]:
        session = self._get_session()
        try:
            records = session.query(EventModel).filter_by(agent_id=agent_id).all()
            events = [self._to_event(record) for record in records]
            if event_type:
                events = [event for event in events if event.event_type == event_type]
            events.sort(key=lambda event: event.created_at, reverse=True)
            return events[:limit]
        finally:
            session.close()

    def list_by_type(self, agent_id: str, event_types: List[EventType]) -> List[EventItem]:
        events = self.list_by_agent(agent_id, limit=200)
        return [event for event in events if event.event_type in event_types]

    def get_recent(self, agent_id: str, limit: int = 10) -> List[EventItem]:
        return self.list_by_agent(agent_id, limit=limit)

    def get_by_turn(self, agent_id: str, turn_id: str) -> List[EventItem]:
        return [event for event in self.list_by_agent(agent_id, limit=200) if turn_id in event.source_turns]

    def delete_by_agent(self, agent_id: str) -> int:
        session = self._get_session()
        try:
            deleted = session.query(EventModel).filter_by(agent_id=agent_id).delete()
            session.commit()
            return deleted
        finally:
            session.close()

    def _find_record(self, session: Session, event_id: str) -> Optional[EventModel]:
        for record in session.query(EventModel).all():
            payload = self._load_payload(record.impact_json)
            if payload.get("event_id") == event_id:
                return record
        return None

    def _load_payload(self, payload_json: str) -> dict:
        try:
            return json.loads(payload_json or "{}")
        except json.JSONDecodeError:
            return {}

    def _to_event(self, record: EventModel) -> EventItem:
        payload = self._load_payload(record.impact_json)
        if payload:
            return EventItem(**payload)

        return EventItem(
            event_id=f"sqlite_evt_{record.id}",
            agent_id=record.agent_id,
            event_type=EventType(record.event_type),
            title=record.title,
            summary=record.description or "",
            salience=record.salience,
            created_at=record.created_at,
        )


class SQLiteSignalRepository(_SQLiteRepositoryBase):
    """SQLite-backed Signal repository."""

    def create(self, signal: InteractionSignal) -> InteractionSignal:
        session = self._get_session()
        try:
            existing = session.query(SignalModel).filter_by(turn_id=signal.turn_id).first()
            payload = signal.model_dump(mode="json")

            if existing:
                existing.agent_id = signal.agent_id
                existing.user_id = signal.agent_id
                existing.signal_json = _json_dumps(payload)
                existing.created_at = signal.created_at
            else:
                session.add(
                    SignalModel(
                        agent_id=signal.agent_id,
                        user_id=signal.agent_id,
                        turn_id=signal.turn_id,
                        signal_json=_json_dumps(payload),
                        created_at=signal.created_at,
                    )
                )

            session.commit()
            return signal
        finally:
            session.close()

    def get(self, turn_id: str) -> Optional[InteractionSignal]:
        session = self._get_session()
        try:
            record = session.query(SignalModel).filter_by(turn_id=turn_id).first()
            return self._to_signal(record) if record else None
        finally:
            session.close()

    def list_by_agent(self, agent_id: str, limit: int = 50) -> List[InteractionSignal]:
        session = self._get_session()
        try:
            records = (
                session.query(SignalModel)
                .filter_by(agent_id=agent_id)
                .order_by(SignalModel.created_at.desc())
                .limit(limit)
                .all()
            )
            return [self._to_signal(record) for record in records]
        finally:
            session.close()

    def get_recent(self, agent_id: str, limit: int = 20) -> List[InteractionSignal]:
        return self.list_by_agent(agent_id, limit=limit)

    def get_recent_by_hours(self, agent_id: str, hours: int = 24) -> List[InteractionSignal]:
        cutoff = utc_now() - timedelta(hours=hours)
        return [signal for signal in self.list_by_agent(agent_id, limit=200) if signal.created_at >= cutoff]

    def compute_long_term_signals(self, agent_id: str, recent_count: int = 20) -> dict:
        signals = self.get_recent(agent_id, limit=recent_count)
        if not signals:
            return {}

        total = {}
        for signal in signals:
            for key, value in signal.shaping_signals.model_dump().items():
                total[key] = total.get(key, 0) + value

        count = len(signals)
        return {key: value / count for key, value in total.items()}

    def compute_recent_trend(self, agent_id: str, recent_count: int = 5) -> dict:
        signals = self.get_recent(agent_id, limit=recent_count)
        if len(signals) < 2:
            return {}

        latest = signals[0].shaping_signals.model_dump()
        previous = signals[1].shaping_signals.model_dump()
        return {key: (latest[key] - previous.get(key, 0)) * 0.5 for key in latest}

    def delete_by_agent(self, agent_id: str) -> int:
        session = self._get_session()
        try:
            deleted = session.query(SignalModel).filter_by(agent_id=agent_id).delete()
            session.commit()
            return deleted
        finally:
            session.close()

    def _to_signal(self, record: SignalModel) -> InteractionSignal:
        return InteractionSignal(**json.loads(record.signal_json))
