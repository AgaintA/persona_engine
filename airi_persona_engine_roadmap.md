# Persona Engine 借鉴 AIRI 的演进路线图

## 目标

这份路线图不是把 Persona Engine 做成另一个 AIRI。

目标是有选择地吸收 AIRI 在平台层、扩展层、记忆层的优势，同时保留 Persona Engine 当前最核心的产品方向：

- 长期人格连续性
- 被关系缓慢塑形
- 可解释的防漂移机制

一句话原则：

`AIRI 提供“舞台与容器”的启发，Persona Engine 保持“人格内核”优先。`

## 不变的产品边界

以下能力应该继续作为 Persona Engine 的核心，不应在借鉴 AIRI 时被削弱：

- `traits / relationship / current_state` 的三层人格模型
- `runtime_orchestrator` 主导的人格演化链路
- `persona_update_interpreter + persona_write_gate` 的长期写入门
- “用户能明显感到它在被我影响”这条体验主轴

以下方向不建议短期引入：

- 大一统 monorepo 重构
- 用 agent action loop 取代当前人格演化主链
- 先接大量平台和外部能力，反过来稀释人格内核

## 借鉴模块总览

从 AIRI 看，最值得借鉴的是 5 类能力：

1. 运行时容器层
2. 插件协议与能力扩展层
3. 向量记忆与混合检索层
4. Live2D 场景状态管理层
5. 音频输入输出管线

按收益和风险排序，推荐优先级如下：

1. 向量记忆与混合检索层
2. 运行时容器层
3. 插件协议与能力扩展层
4. Live2D 场景状态管理层
5. 音频输入输出管线

## v0.2：补强记忆层

### 目标

把当前记忆系统从“结构化记忆 + 规则检索”升级为“结构化记忆 + 语义检索”的混合方案。

### 为什么先做

这一步最贴合 Persona Engine 当前目标，而且不会改掉产品方向。

它会直接增强：

- 长期连续感
- 共同经历召回能力
- 关系叙事密度
- 长期塑形证据链

### 参考 AIRI 的部分

- `memory-pgvector` 的模块化思路
- `PERSISTENCE.md` 里“内存会话 + 持久化消息 + 可恢复上下文”的持久化意识

### 建议改造

新增一条语义检索通道，但保留现有结构化记忆：

- 现有 `memory_repo` 继续存结构化记忆
- 新增 `embedding` 与 `vector_index` 抽象
- `memory_engine` 改成混合检索器
- `runtime_orchestrator` 在 prompt 组装前同时拿到：
  - 规则筛选记忆
  - 向量召回记忆
  - 关系高显著记忆

### 建议新增模块

- `app/services/embedding_service.py`
- `app/services/vector_memory_engine.py`
- `app/repositories/vector_memory_repo.py`
- `app/types/schemas.py` 中补 `embedding metadata` 相关模型

### 可能改动的现有文件

- `app/services/memory_engine.py`
- `app/services/runtime_orchestrator.py`
- `app/repositories/memory_repo.py`
- `app/repositories/sqlite_repo.py`

### 成功标准

- 同一主题跨多轮后，系统能更稳定召回过去互动
- 相似经历召回不依赖精确关键词
- 测试中可验证“相关旧记忆被召回，且无明显 prompt 污染”

## v0.3：拆出运行时容器层

### 目标

把“人格内核”与“会话接入层”拆开，让 Persona Engine 能更自然地服务桌面端、Web、未来的聊天平台和外部接入。

### 为什么第二步做

当前主链已经比较清楚，但 `runtime_orchestrator` 既像人格内核，又像接入层入口。后面如果接 Telegram、Discord 或不同客户端，会逐渐变脏。

### 参考 AIRI 的部分

- `server-runtime` 的环境适配思路
- `satori-bot` 的事件入口与状态恢复意识

### 建议改造

新增一层轻量 host：

- `persona core`
  - 仍然由 `runtime_orchestrator` 驱动人格机制
- `session host`
  - 负责请求标准化、上下文拼装、会话级状态、调用日志
- `channel adapter`
  - 负责桌面端 / Web / Telegram / Discord 这类入口适配

### 建议新增模块

- `app/runtime/session_host.py`
- `app/runtime/request_mapper.py`
- `app/runtime/channel_adapter.py`

### 可能改动的现有文件

- `app/api.py`
- `app/services/runtime_orchestrator.py`
- `desktop/src/App.jsx`

### 成功标准

- 新接一个客户端时，不需要直接改人格主链
- `TurnRequest` 的拼装逻辑从 UI 层逐步移出
- 可以对同一人格核心挂多个前端入口

## v0.4：引入轻插件能力层

### 目标

让 Persona Engine 能安全接入外部能力，但不把这些能力硬编码进人格主链。

### 为什么第三步做

在记忆层和运行时容器层都稳定前，插件层太早上会把系统复杂度拉高。等前两步完成后，再开放扩展点会更稳。

### 参考 AIRI 的部分

- `plugin-sdk`
- `plugin-protocol`

### 建议改造

先做最小插件协议，不追求 AIRI 那种完整生态：

- `before_input_analyze`
- `before_prompt_compose`
- `after_response`
- `before_persist_persona`

插件能力示例：

- 外部日历提醒
- 特殊世界状态注入
- 用户画像扩展
- 外部记忆源
- 特殊仪式感模块

### 建议新增模块

- `app/plugins/base.py`
- `app/plugins/manager.py`
- `app/plugins/hooks.py`

### 可能改动的现有文件

- `app/services/runtime_orchestrator.py`
- `app/types/schemas.py`

### 成功标准

- 增加新能力时不用修改主编排器主体逻辑
- 外部模块不能绕过 `persona_write_gate`
- 插件失效不会拖垮主链

## v0.5：整理表现层与 Live2D 状态层

### 目标

把当前桌面端的 Live2D 表现从“组件集成”升级成“状态驱动的角色舞台”。

### 为什么放在后面

这一步更偏表现层，不像记忆层和运行时层那样直接增强人格连续性。但它会显著提升“角色活着”的感受。

### 参考 AIRI 的部分

- `stage-ui-live2d` 的模型加载、状态管理、场景分层思路

### 建议改造

把 Live2D 相关能力拆成独立层：

- 模型加载器
- 资源缓存
- 情绪到表情映射
- 关系阶段到动作倾向映射
- debug 状态与可视化状态分离

### 建议新增模块

- `desktop/src/live2d/modelLoader.js`
- `desktop/src/live2d/expressionMapper.js`
- `desktop/src/live2d/sceneStore.js`

### 成功标准

- 表情与动作不再直接写死在 UI 组件里
- `current_state.mood` 和 `relationship.stage` 可以稳定映射到视觉行为
- 后续替换模型或增加动作资源成本更低

## v0.6：补语音链路

### 目标

让角色具备可选的语音输入与语音输出能力。

### 为什么最后做

语音是体验增强项，不是当前人格内核最短板的部分。放在后面更符合投入产出比。

### 参考 AIRI 的部分

- `audio`
- `core-character`

### 建议改造

分两步走：

1. 先加 TTS 输出
2. 再加 STT 输入

接入时注意不要直接把语音层写进人格内核，而是作为表现层和输入层的扩展。

### 成功标准

- 文本链路仍然是第一公民
- 音频能力可开关
- 语音风格可受 `current_state` 影响，但不反过来污染长期人格

## 推荐执行顺序

如果只看未来两到三个迭代，推荐顺序如下：

1. `v0.2` 记忆混合检索
2. `v0.3` 运行时容器层
3. `v0.4` 轻插件协议

这三步做完之后，Persona Engine 会形成一个更稳定的形态：

- 内核层：人格演化、防漂移、关系塑形
- 检索层：结构化记忆 + 语义记忆
- 容器层：多入口接入
- 扩展层：插件能力
- 表现层：桌面端 / Live2D / 未来语音

## 最后的判断

Persona Engine 不应该走成 AIRI 那种“大而全平台先行”的路线。

更合适的做法是：

- 继续把人格内核打深
- 有选择地借 AIRI 的容器化、扩展化、舞台化思路
- 让平台层服务人格，而不是让人格退化成平台里的一个模块

如果要把这份路线图转成具体开发任务，下一步最适合从 `v0.2` 开始拆 issue。
