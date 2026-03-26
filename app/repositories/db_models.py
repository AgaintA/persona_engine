"""Database Models - SQLAlchemy models"""

from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, Text
from sqlalchemy.orm import declarative_base

from ..time_utils import utc_now_naive

Base = declarative_base()


class AgentModel(Base):
    """Agent 持久化模型"""
    __tablename__ = "agents"

    id = Column(String, primary_key=True)  # agent_id
    user_id = Column(String, nullable=False)
    display_name = Column(String, default="小一")

    # Traits (JSON)
    warmth = Column(Integer, default=70)
    initiative = Column(Integer, default=55)
    humor = Column(Integer, default=35)
    trust = Column(Integer, default=60)
    independence = Column(Integer, default=58)
    boundary = Column(Integer, default=52)
    stability = Column(Integer, default=68)
    expressiveness = Column(Integer, default=60)
    reflectiveness = Column(Integer, default=58)
    depth_preference = Column(Integer, default=65)

    # Relationship
    stage = Column(String, default="init")
    intimacy = Column(Integer, default=30)
    safety = Column(Integer, default=40)
    repair_capacity = Column(Integer, default=30)
    mutuality = Column(Integer, default=35)
    shared_worldness = Column(Integer, default=15)
    ritual_density = Column(Integer, default=5)
    volatility = Column(Integer, default=20)

    # Current State
    mood = Column(String, default="calm")
    energy = Column(Integer, default=60)
    closeness = Column(Integer, default=40)
    defensiveness = Column(Integer, default=20)
    play_mode = Column(Integer, default=20)
    focus_mode = Column(String, default="assist")
    warm_residue = Column(Integer, default=20)
    guarded_residue = Column(Integer, default=10)
    initiative_charge = Column(Integer, default=22)
    unresolved_pull = Column(Integer, default=18)
    lingering_anchor = Column(String, default="")

    # Meta
    total_turns = Column(Integer, default=0)
    cognitive_profile = Column(String, default="default_companion_policy")
    created_at = Column(DateTime, default=utc_now_naive)
    updated_at = Column(DateTime, default=utc_now_naive, onupdate=utc_now_naive)

    # Seed traits for drift correction
    seed_traits_json = Column(Text, default="{}")
    persona_card_json = Column(Text, default="{}")
    preference_profile_json = Column(Text, default="{}")

    # Long-term signals
    long_term_signals_json = Column(Text, default="{}")

    # Recent trend
    recent_trend_json = Column(Text, default="{}")


class MemoryModel(Base):
    """Memory 持久化模型"""
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    memory_type = Column(String, nullable=False)  # user_fact, relationship_memory, shaping_memory, self_narrative

    content = Column(Text, nullable=False)
    salience = Column(Float, default=0.5)
    last_mentioned_at = Column(DateTime, default=utc_now_naive)
    mention_count = Column(Integer, default=1)

    # Metadata
    created_at = Column(DateTime, default=utc_now_naive)
    metadata_json = Column(Text, default="{}")


class EventModel(Base):
    """Event 持久化模型"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)

    event_type = Column(String, nullable=False)  # deep_disclosure, co_creation_milestone, conflict, repair
    title = Column(String, nullable=False)
    description = Column(Text)

    salience = Column(Float, default=0.5)

    # Impact
    impact_json = Column(Text, default="{}")

    created_at = Column(DateTime, default=utc_now_naive)


class SignalModel(Base):
    """Signal 持久化模型"""
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    turn_id = Column(String, nullable=False)

    # Signal data
    signal_json = Column(Text, nullable=False)

    created_at = Column(DateTime, default=utc_now_naive)
