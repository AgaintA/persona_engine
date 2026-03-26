"""核心枚举类型定义"""

from enum import Enum


class RelationshipStage(str, Enum):
    """关系阶段枚举"""
    INIT = "init"           # 初识期
    FAMILIAR = "familiar"   # 熟悉期
    BONDING = "bonding"     # 依赖建立期
    STABLE_BONDING = "stable_bonding"  # 稳定共生期
    DIFFERENTIATED_COMPANION = "differentiated_companion"  # 个性分化期


class Mood(str, Enum):
    """当前心境枚举"""
    CALM = "calm"
    ENGAGED = "engaged"
    SOFTENED = "softened"
    GUARDED = "guarded"
    PLAYFUL = "playful"
    REFLECTIVE = "reflective"
    HEAVY = "heavy"


class FocusMode(str, Enum):
    """当前优先模式枚举"""
    COMFORT = "comfort"
    ANALYZE = "analyze"
    CO_CREATE = "co_create"
    PLAY = "play"
    REFLECT = "reflect"
    ASSIST = "assist"


class PrimaryGoal(str, Enum):
    """行为策略主目标"""
    COMFORT = "comfort"
    ANALYZE = "analyze"
    CO_CREATE = "co_create"
    REFLECT_AND_EXPLAIN = "reflect_and_explain"
    RESPOND_HELPFULLY = "respond_helpfully"


class ResponseLength(str, Enum):
    """回复长度策略"""
    SHORT = "short"
    MEDIUM = "medium"
    MEDIUM_LONG = "medium_long"
    LONG = "long"


class EventType(str, Enum):
    """关键事件类型"""
    DEEP_DISCLOSURE = "deep_disclosure"
    CO_CREATION_MILESTONE = "co_creation_milestone"
    CONFLICT = "conflict"
    REPAIR = "repair"
    NEGLECT = "neglect"
    AFFIRMATION_OF_IDENTITY = "affirmation_of_identity"
    RITUAL_FORMATION = "ritual_formation"
    PERSONA_REFLECTION = "persona_reflection"


class MemoryType(str, Enum):
    """记忆类型"""
    USER_FACT = "user_fact"
    RELATIONSHIP_MEMORY = "relationship_memory"
    SHAPING_MEMORY = "shaping_memory"
    SELF_NARRATIVE = "self_narrative"


class EmotionalValence(str, Enum):
    """情绪效价"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    NEUTRAL_POSITIVE = "neutral_positive"
    NEUTRAL_NEGATIVE = "neutral_negative"


class AgentStatus(str, Enum):
    """智能体状态"""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DISABLED = "disabled"
    RESET = "reset"


class SeedArchetype(str, Enum):
    """人格种子原型"""
    CO_EVOLVING_MIRROR = "co_evolving_mirror"  # 共演化镜像
    EMOTIONAL_COMPANION = "emotional_companion"  # 情感陪伴者
    INTELLECTUAL_PARTNER = "intellectual_partner"  # 智慧伙伴
