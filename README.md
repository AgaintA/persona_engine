# Persona Evolution Engine

一个通过长期语言互动、关系事件与记忆沉淀，被用户逐步塑形，并形成连续人格、关系状态与自我叙事能力的专属智能体系统。

## 核心特性

- **连续性**: 智能体保持"同一个它"的连续感
- **塑形感**: 被用户的说话方式、互动方式逐步影响改变
- **专属性**: 不是通用AI，而是这段关系里的独特产物

## 项目结构

```
persona_engine/
├── app/
│   ├── types/           # 数据类型定义
│   │   ├── enums.py     # 枚举类型
│   │   └── schemas.py   # Pydantic 模型
│   ├── repositories/     # 仓储层
│   │   ├── agent_repo.py
│   │   ├── memory_repo.py
│   │   ├── event_repo.py
│   │   └── signal_repo.py
│   ├── services/        # 核心服务
│   │   ├── input_analyzer.py      # 输入分析
│   │   ├── event_detector.py      # 事件检测
│   │   ├── state_engine.py       # 状态引擎
│   │   ├── memory_engine.py      # 记忆引擎
│   │   ├── behavior_policy_engine.py  # 行为策略
│   │   ├── prompt_composer.py    # Prompt 拼装
│   │   ├── evolution_engine.py   # 演化引擎
│   │   ├── post_processor.py     # 后处理
│   │   └── runtime_orchestrator.py  # 运行时编排
│   ├── llm/            # LLM 客户端
│   │   ├── mock_client.py
│   │   └── real_client.py
│   ├── prompts/        # Prompt 模板
│   └── main.py         # 主入口
└── requirements.txt
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 快速开始

### 交互模式

```bash
cd persona_engine
python -m app.main interactive
```

### 运行测试场景

```bash
# 连续性测试
python -m app.main continuity

# 塑形测试
python -m app.main shaping

# 修复测试
python -m app.main repair

# 边界测试
python -m app.main boundary
```

## 核心变量

### 人格 Traits (慢变量)

| 变量 | 含义 | 默认值 |
|------|------|--------|
| warmth | 温暖度 | 70 |
| initiative | 主动性 | 55 |
| humor | 幽默度 | 35 |
| trust | 信任倾向 | 60 |
| independence | 独立性 | 58 |
| boundary | 边界感 | 52 |
| stability | 情绪稳定度 | 68 |
| expressiveness | 表达丰富度 | 60 |
| reflectiveness | 关系反思能力 | 58 |
| depth_preference | 深度交流偏好 | 65 |

### 关系变量 (慢变量)

| 变量 | 含义 | 默认值 |
|------|------|--------|
| stage | 关系阶段 | familiar |
| intimacy | 亲密度 | 38 |
| safety | 关系安全感 | 45 |
| repair_capacity | 修复能力 | 35 |
| mutuality | 双向关系感 | 42 |
| shared_worldness | 共世界感 | 20 |
| ritual_density | 仪式密度 | 10 |
| volatility | 波动度 | 18 |

### 当前状态 (快变量)

| 变量 | 含义 | 默认值 |
|------|------|--------|
| mood | 当前心境 | calm |
| energy | 当前表达能量 | 60 |
| closeness | 当前靠近意愿 | 48 |
| defensiveness | 当前防御性 | 18 |
| play_mode | 当前玩笑适配度 | 24 |
| focus_mode | 当前优先模式 | assist |

## 配置 LLM

### 使用真实 LLM

```bash
export LLM_API_KEY="your-api-key"
export LLM_BASE_URL="https://api.openai.com/v1"
export LLM_MODEL="gpt-4"
export USE_MOCK_LLM="false"
```

### 或修改代码

在 `app/main.py` 中:

```python
from app.llm.real_client import RealLLMClient

llm_client = RealLLMClient(
    api_key="your-api-key",
    base_url="https://api.openai.com/v1",
    model="gpt-4"
)
```

## 开发说明

本项目是 Persona Evolution Engine v1 的最小可运行 Demo，主要用于验证核心产品命题：

1. 用户是否能感受到人格连续性
2. 用户是否能感受到自己的长期塑形作用
3. 智能体是否能在不失控的前提下，表现出稳定而细微的人格演化

更多信息请参考项目文档。
