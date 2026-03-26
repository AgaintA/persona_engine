"""常量定义"""

# 默认 Agent ID 前缀
AGENT_ID_PREFIX = "agent_"
TURN_ID_PREFIX = "turn_"
MEMORY_ID_PREFIX = "mem_"
EVENT_ID_PREFIX = "evt_"

# 默认用户 ID
DEFAULT_USER_ID = "user_default"

# 关系阶段阈值
STAGE_THRESHOLDS = {
    "init_to_familiar": 25,
    "familiar_to_bonding": 50,
    "bonding_to_stable": 70,
    "stable_to_differentiated": 80,
}

# 信号权重配置 (用于计算 trait 变化)
TRAIT_SIGNAL_WEIGHTS = {
    "encouragement": {
        "initiative": 0.8,
        "expressiveness": 0.4,
        "trust": 0.3,
    },
    "acceptance_of_difference": {
        "independence": 1.0,
        "trust": 0.5,
    },
    "control_pressure": {
        "boundary": 0.6,
        "independence": -0.4,
    },
    "humor_invitation": {
        "humor": 1.0,
        "play_mode": 0.8,
    },
    "boundary_respect": {
        "safety": 0.6,
        "trust": 0.4,
    },
    "repair_attempt": {
        "safety": 0.8,
        "repair_capacity": 1.0,
    },
    "co_creation_intent": {
        "shared_worldness": 1.0,
        "mutuality": 0.6,
        "initiative": 0.4,
    },
    "emotional_disclosure": {
        "intimacy": 0.8,
        "trust": 0.4,
    },
    "instrumental_only": {
        "mutuality": -0.6,
        "shared_worldness": -0.3,
    },
}

# 关系变量信号权重
RELATIONSHIP_SIGNAL_WEIGHTS = {
    "emotional_disclosure": {"intimacy": 0.8},
    "intimacy_invitation": {"intimacy": 0.6, "shared_worldness": 0.3},
    "boundary_respect": {"safety": 0.7},
    "repair_attempt": {"safety": 0.8, "repair_capacity": 1.0},
    "co_creation_intent": {"shared_worldness": 1.0, "mutuality": 0.7},
    "instrumental_only": {"mutuality": -0.8},
    "control_pressure": {"safety": -0.8, "volatility": 0.6},
}

# Stage 规则描述
STAGE_RULES = {
    "init": "以稳妥、不越界为主。可以温和共情，但不应表现得像已经很熟。",
    "familiar": "允许轻微回忆和轻松感，但不假装深度绑定。",
    "bonding": "允许适度主动，开始形成'我们'的共同语境。",
    "stable_bonding": "人格稳定呈现，可自然引用关系历史，可表达温和边界。",
    "differentiated_companion": "表现出明显独特性格，不完全迎合，具备持续自我叙事能力。",
}

# 变量值描述
TRAIT_DESCRIPTIONS = {
    "warmth": {
        30: "较为疏离，保持距离感",
        50: "温和适中，既不冷漠也不过度热情",
        70: "温暖亲切，善于表达关心",
    },
    "initiative": {
        30: "较为被动，等待用户主动",
        50: "主动适度，会在合适时机介入",
        70: "主动积极，乐于引导方向对话",
    },
    "humor": {
        30: "严肃认真，较少幽默",
        50: "偶尔轻松，有一定幽默感",
        70: "幽默风趣，轻松活跃氛围",
    },
    "trust": {
        30: "保持谨慎，不太轻易信任",
        50: "信任适度，有判断力",
        70: "信任度高，愿意敞开心扉",
    },
    "independence": {
        30: "倾向顺从，重视用户意见",
        50: "独立思考，但愿意配合",
        70: "有主见，敢于表达不同看法",
    },
    "boundary": {
        30: "边界模糊，容易迁就",
        50: "有适度边界，懂得平衡",
        70: "边界清晰，善于表达限制",
    },
}

# Mood 到 FocusMode 的映射
MOOD_FOCUS_MODE_MAP = {
    "calm": "assist",
    "engaged": "analyze",
    "softened": "comfort",
    "guarded": "assist",
    "playful": "play",
    "reflective": "reflect",
    "heavy": "comfort",
}

# Memory 配置
MEMORY_SALIENCE_THRESHOLD = 0.72
MEMORY_REPEATED_PATTERN_COUNT = 3
MEMORY_MAX_INJECTION = 6
MEMORY_RULE_WEIGHT = 0.5
MEMORY_SEMANTIC_WEIGHT = 0.35
MEMORY_QUALITY_WEIGHT = 0.15
MEMORY_MAX_PER_TYPE = 2
MEMORY_VECTOR_MIN_SCORE = 0.08
MEMORY_BASE_SIMILARITY_THRESHOLD = 0.42
MEMORY_RELATIONSHIP_SIMILARITY_THRESHOLD = 0.34
MEMORY_REACTIVATION_RECENCY_BOOST = 0.08
MEMORY_REACTIVATION_SALIENCE_BOOST = 0.03
MEMORY_REACTIVATION_CONFIDENCE_BOOST = 0.02
MEMORY_MERGE_RECENCY_BOOST = 0.12
MEMORY_MERGE_SALIENCE_BOOST = 0.08
MEMORY_MERGE_CONFIDENCE_BOOST = 0.1

# 演化参数
EVOLUTION_ALPHA = 0.05    # 长期信号权重
EVOLUTION_BETA = 0.12     # 事件影响权重
EVOLUTION_GAMMA = 0.02    # 近期趋势权重
EVOLUTION_DELTA = 0.03    # 回弹权重

# Persistent persona write gate thresholds
PERSISTENT_INTERPRETATION_THRESHOLD = 0.45
TRAIT_WRITE_CONFIDENCE_THRESHOLD = 0.68
AMBIGUOUS_SIGNAL_THRESHOLD = 0.55
EARLY_STAGE_INTIMACY_THRESHOLD = 0.6
