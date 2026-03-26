# Persona Engine

一个面向“长期关系中的人格演化”的角色内核系统。

它不是通用聊天助手，也不是大而全的 Agent 平台。  
它的目标是让一个角色在长期互动中保持连续感、被用户慢慢塑形，并且这种变化是有边界、可解释、可追踪的。

## 项目定位

Persona Engine 关注的是下面这件事：

- 角色不是每轮都重新开始
- 用户的互动方式真的会长期影响它
- 这种影响不会因为几轮诱导就把长期人格写坏
- 关系不仅存在于文字里，也能沉淀为事件、记忆和舞台反馈

一句话概括：

这是一个“关系可塑、人格有边界、记忆可追踪、身体互动可沉淀”的陪伴体内核。

## 当前能力

项目目前已经形成一条比较完整的主链：

- 输入分析
- 事件检测
- 当前状态更新
- 混合记忆检索
- 行为策略生成
- Prompt 组装
- 回复生成
- 人格/关系演化
- 长期写入解释器与 gate

同时，桌面端已经接入了：

- Live2D 状态驱动舞台层
- 身体互动上报
- ritual 节律识别
- `ritual_evidence -> ritual_formation -> relationship_memory` 桥接链
- 关系事件/记忆时间线
- 舞台反馈分级
- 回放与录制

## 核心概念

### 1. 人格 traits

这是角色的慢变量，用来表达“它是谁”。

例如：

- `warmth`
- `trust`
- `independence`
- `boundary`
- `stability`

定义见 [app/types/schemas.py](/d:/projects/persona_engine/app/types/schemas.py)。

### 2. relationship

这是关系慢变量，用来表达“你们已经发展到什么程度”。

例如：

- `stage`
- `intimacy`
- `safety`
- `mutuality`
- `shared_worldness`
- `ritual_density`

### 3. current_state

这是当前轮的快变量，用来表达“它现在是什么状态”。

例如：

- `mood`
- `energy`
- `closeness`
- `defensiveness`
- `play_mode`

### 4. ritual

ritual 不是单次点击或单轮对话，而是重复出现、逐渐稳定的互动节律。

它的典型链路是：

`身体互动 -> ritual_evidence -> ritual_formation 事件 -> relationship_memory -> Live2D 舞台反馈`

## 项目结构

```text
persona_engine/
├─ app/
│  ├─ api.py
│  ├─ main.py
│  ├─ plugins/
│  ├─ repositories/
│  ├─ runtime/
│  ├─ services/
│  └─ types/
├─ desktop/
│  ├─ electron/
│  ├─ public/
│  └─ src/
├─ tests/
├─ README.md
└─ project_product_vision.md
```

## 关键模块

### 后端主链

- [runtime_orchestrator.py](/d:/projects/persona_engine/app/services/runtime_orchestrator.py)
  负责串联整个认知与生成流程

- [persona_update_interpreter.py](/d:/projects/persona_engine/app/services/persona_update_interpreter.py)
  负责判断长期塑形属于短期影响、关系一致塑形还是模糊/风险信号

- [persona_write_gate.py](/d:/projects/persona_engine/app/services/persona_write_gate.py)
  决定长期 traits / relationship 是否允许写入

- [memory_engine.py](/d:/projects/persona_engine/app/services/memory_engine.py)
  负责混合记忆检索与写入

- [session_host.py](/d:/projects/persona_engine/app/runtime/session_host.py)
  把 API / CLI / 桌面端入口和人格内核解耦

### 身体互动与 ritual

- [embodied_interaction_engine.py](/d:/projects/persona_engine/app/services/embodied_interaction_engine.py)
  把点击、拖拽等身体互动转成短期状态变化

- [embodied_ritual_tracker.py](/d:/projects/persona_engine/app/services/embodied_ritual_tracker.py)
  识别重复且稳定的互动节律

- [event_detector.py](/d:/projects/persona_engine/app/services/event_detector.py)
  把高强度 ritual 候选桥接成 `ritual_formation` 事件

### 桌面端与舞台层

- [App.jsx](/d:/projects/persona_engine/desktop/src/App.jsx)
  桌面端主入口，负责聊天、回放、录制与关系 cue 分发

- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)
  Live2D 舞台层，支持互动、反馈分级、冷却、合并文案、回放和录制

- [ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)
  调试面板，展示解释结果、关系事件、关系记忆与时间线

## 快速开始

### 1. 安装后端依赖

```bash
pip install -r requirements.txt
```

### 2. 启动 API

```bash
python -m app.api
```

默认监听：

- `http://localhost:8001`

### 3. 运行 CLI 交互模式

```bash
python -m app.main interactive
```

也可以运行内置场景：

```bash
python -m app.main continuity
python -m app.main shaping
python -m app.main repair
python -m app.main boundary
```

### 4. 启动桌面端

```bash
cd desktop
npm install
npm run electron:dev
```

如果只想构建前端：

```bash
npm run build
```

## 调试与验证

### 运行测试

```bash
python -m pytest -q
```

### 编译检查

```bash
python -m compileall app
```

### 桌面端构建检查

```bash
cd desktop
npm run build
```

## 产品愿景

我们想做的，不是一个只会回答问题的模型，而是一个会在长期关系中慢慢长出来的专属陪伴体。

这个愿景的核心是：

- 有连续感
- 有可塑性
- 有边界
- 有身体感
- 有研究和调试价值

更完整的说明见 [project_product_vision.md](/d:/projects/persona_engine/project_product_vision.md)。

## 当前阶段判断

项目目前已经明显超过“单点 Demo”阶段，开始形成一个较完整的角色内核系统。

它现在更像：

- 一个可持续迭代的人格与关系引擎
- 一个支持桌面舞台层的角色系统底座

而不是：

- 一个通用问答应用
- 一个以工具调用为核心的 Agent 平台

## 适合继续推进的方向

接下来最值得继续做的，不是盲目扩功能面，而是继续强化下面三条线：

- 更真实的关系沉淀
- 更自然的舞台回应
- 更可解释的长期塑形

如果只看当前项目主轴，这条方向已经比较明确：

“让用户感觉到，它不是每次都重新开始，而是在和我一起慢慢长成现在这个样子。”
