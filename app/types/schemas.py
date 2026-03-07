"""核心数据结构定义 (Pydantic Models)"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from .enums import (
    RelationshipStage, Mood, FocusMode, PrimaryGoal, ResponseLength,
    EventType, MemoryType, EmotionalValence, AgentStatus, SeedArchetype
)


class TraitSnapshot(BaseModel):
    """人格慢变量快照"""
    warmth: int = Field(default=70, ge=0, le=100)
    initiative: int = Field(default=55, ge=0, le=100)
    humor: int = Field(default=35, ge=0, le=100)
    trust: int = Field(default=60, ge=0, le=100)
    independence: int = Field(default=58, ge=0, le=100)
    boundary: int = Field(default=52, ge=0, le=100)
    stability: int = Field(default=68, ge=0, le=100)
    expressiveness: int = Field(default=60, ge=0, le=100)
    reflectiveness: int = Field(default=58, ge=0, le=100)
    depth_preference: int = Field(default=65, ge=0, le=100)


class RelationshipSnapshot(BaseModel):
    """关系慢变量快照"""
    stage: RelationshipStage = RelationshipStage.FAMILIAR
    intimacy: int = Field(default=38, ge=0, le=100)
    safety: int = Field(default=45, ge=0, le=100)
    repair_capacity: int = Field(default=35, ge=0, le=100)
    mutuality: int = Field(default=42, ge=0, le=100)
    shared_worldness: int = Field(default=20, ge=0, le=100)
    ritual_density: int = Field(default=10, ge=0, le=100)
    volatility: int = Field(default=18, ge=0, le=100)


class CurrentState(BaseModel):
    """当前快变量"""
    mood: Mood = Mood.CALM
    energy: int = Field(default=60, ge=0, le=100)
    closeness: int = Field(default=48, ge=0, le=100)
    defensiveness: int = Field(default=18, ge=0, le=100)
    play_mode: int = Field(default=24, ge=0, le=100)
    focus_mode: FocusMode = FocusMode.ASSIST


class AgentMeta(BaseModel):
    """智能体元信息"""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    total_turns: int = 0
    last_active_at: Optional[datetime] = None


class AgentProfile(BaseModel):
    """智能体主档案"""
    agent_id: str
    user_id: str
    seed_archetype: SeedArchetype = SeedArchetype.CO_EVOLVING_MIRROR
    status: AgentStatus = AgentStatus.ACTIVE
    traits: TraitSnapshot = Field(default_factory=TraitSnapshot)
    relationship: RelationshipSnapshot = Field(default_factory=RelationshipSnapshot)
    current_state: CurrentState = Field(default_factory=CurrentState)
    meta: AgentMeta = Field(default_factory=AgentMeta)


class Emotion(BaseModel):
    """情绪信息"""
    primary: str = "neutral"
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    valence: EmotionalValence = EmotionalValence.NEUTRAL


class ShapingSignals(BaseModel):
    """塑形信号 (0-1)"""
    encouragement: float = Field(default=0.0, ge=0.0, le=1.0)
    acceptance_of_difference: float = Field(default=0.0, ge=0.0, le=1.0)
    control_pressure: float = Field(default=0.0, ge=0.0, le=1.0)
    humor_invitation: float = Field(default=0.0, ge=0.0, le=1.0)
    intimacy_invitation: float = Field(default=0.0, ge=0.0, le=1.0)
    boundary_respect: float = Field(default=0.0, ge=0.0, le=1.0)
    repair_attempt: float = Field(default=0.0, ge=0.0, le=1.0)
    co_creation_intent: float = Field(default=0.0, ge=0.0, le=1.0)
    instrumental_only: float = Field(default=0.0, ge=0.0, le=1.0)
    emotional_disclosure: float = Field(default=0.0, ge=0.0, le=1.0)


class ResponsePreferenceHint(BaseModel):
    """响应偏好提示"""
    needs_empathy_first: bool = False
    wants_explanation: bool = False
    tolerance_for_self_narrative: float = Field(default=0.5, ge=0.0, le=1.0)


class InteractionSignal(BaseModel):
    """单轮交互信号"""
    turn_id: str
    agent_id: str
    user_input: str
    semantic_topic: List[str] = Field(default_factory=list)
    emotion: Emotion = Field(default_factory=Emotion)
    shaping_signals: ShapingSignals = Field(default_factory=ShapingSignals)
    event_candidates: List[str] = Field(default_factory=list)
    response_preference_hint: ResponsePreferenceHint = Field(default_factory=ResponsePreferenceHint)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EventImpact(BaseModel):
    """事件影响"""
    intimacy: int = 0
    safety: int = 0
    repair_capacity: int = 0
    mutuality: int = 0
    shared_worldness: int = 0
    warmth: int = 0
    initiative: int = 0
    trust: int = 0
    independence: int = 0


class EventItem(BaseModel):
    """关键关系事件"""
    event_id: str
    agent_id: str
    event_type: EventType
    title: str
    summary: str
    impact: EventImpact = Field(default_factory=EventImpact)
    salience: float = Field(default=0.5, ge=0.0, le=1.0)
    emotional_valence: EmotionalValence = EmotionalValence.NEUTRAL
    source_turns: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TraitEffects(BaseModel):
    """记忆对人格维度的潜在影响"""
    warmth: int = 0
    initiative: int = 0
    humor: int = 0
    trust: int = 0
    independence: int = 0
    boundary: int = 0
    stability: int = 0
    expressiveness: int = 0
    reflectiveness: int = 0
    depth_preference: int = 0


class MemoryItem(BaseModel):
    """记忆单元"""
    memory_id: str
    agent_id: str
    type: MemoryType
    summary: str
    detail: str = ""
    trait_effects: TraitEffects = Field(default_factory=TraitEffects)
    retrieval_tags: List[str] = Field(default_factory=list)
    salience: float = Field(default=0.5, ge=0.0, le=1.0)
    recency: float = Field(default=1.0, ge=0.0, le=1.0)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    source_turns: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used_at: Optional[datetime] = None


class BehaviorPolicy(BaseModel):
    """行为策略"""
    turn_id: str
    primary_goal: PrimaryGoal = PrimaryGoal.RESPOND_HELPFULLY
    response_length: ResponseLength = ResponseLength.MEDIUM
    validation_level: int = Field(default=50, ge=0, le=100)
    advice_directness: int = Field(default=50, ge=0, le=100)
    question_depth: int = Field(default=50, ge=0, le=100)
    humor_injection: int = Field(default=20, ge=0, le=100)
    self_disclosure: int = Field(default=30, ge=0, le=100)
    boundary_expression: int = Field(default=20, ge=0, le=100)
    proactive_extension: int = Field(default=40, ge=0, le=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TraitDelta(BaseModel):
    """人格变量变化量"""
    warmth: float = 0.0
    initiative: float = 0.0
    humor: float = 0.0
    trust: float = 0.0
    independence: float = 0.0
    boundary: float = 0.0
    stability: float = 0.0
    expressiveness: float = 0.0
    reflectiveness: float = 0.0
    depth_preference: float = 0.0


class RelationshipDelta(BaseModel):
    """关系变量变化量"""
    intimacy: float = 0.0
    safety: float = 0.0
    repair_capacity: float = 0.0
    mutuality: float = 0.0
    shared_worldness: float = 0.0
    ritual_density: float = 0.0
    volatility: float = 0.0


class ConversationMessage(BaseModel):
    """对话消息"""
    role: str  # "user" or "assistant"
    content: str


class TurnRequest(BaseModel):
    """单轮对话请求"""
    agent_id: str
    user_id: str
    user_input: str
    history: List[ConversationMessage] = Field(default_factory=list)
    debug: bool = False


class TurnResponse(BaseModel):
    """单轮对话响应"""
    response_text: str
    agent_id: str
    turn_id: str
    debug: Optional[Dict[str, Any]] = None
