# Persona Engine 开发路线图

## 目标

这份路线图不是把 Persona Engine 做成另一个 AIRI。

它的目标是：

- 借鉴 AIRI 在平台层、表现层、语音层的成熟经验
- 继续保持 Persona Engine 以“人格连续性、关系塑形、防漂移”为核心
- 把后续开发拆成可执行的 `P0 / P1 / P2` 三个阶段

一句话原则：

`优先增强关系沉淀和可解释性，其次增强陪伴体验，最后再扩展平台能力。`

## 不变的产品边界

后续所有迭代都应继续保护下面这些边界：

- `traits / relationship / current_state` 的三层状态结构不动摇
- `persona_update_interpreter + persona_write_gate` 继续作为长期写入门
- 短期状态和舞台表现可以快速受影响，长期人格与关系必须慢速、可解释
- 平台层服务人格内核，而不是让人格内核退化成平台里的一个模块

不建议近期主动追的方向：

- 游戏 agent 化
- 大一统多应用 monorepo
- 先做大量渠道和工具接入
- 为了多模态而削弱人格主链

## 优先级总览

### P0

先补“关系是否真的在沉淀”以及“我们是否能证明它变好了”。

### P1

在 P0 稳住之后，补“更强的陪伴体感”，重点是语音和更成熟的舞台状态机。

### P2

最后再补“多入口、资产化、发布工程”，让系统从研究型原型走向可用产品。

---

## P0：关系沉淀与评测闭环

### P0-1 关系记忆治理

#### 目标

让 `relationship_memory` 从“能写入”升级成“会积累、会合并、会再激活、不会越写越脏”。

#### 为什么是最高优先级

这是 Persona Engine 和普通聊天产品最大的差异点。

如果长期关系沉淀不够厚，后面的语音、舞台、渠道再强，也只是更漂亮的外壳。

#### 重点工作

- 为 `relationship_memory` 建立合并与去重规则
- 区分“瞬时互动痕迹”和“值得沉淀的关系事实”
- 增加记忆再激活机制
- 增加记忆显著性与衰减逻辑
- 为 `shared_worldness` 设计更明确的结构化字段

#### 主要改动模块

- [memory_engine.py](/d:/projects/persona_engine/app/services/memory_engine.py)
- [runtime_orchestrator.py](/d:/projects/persona_engine/app/services/runtime_orchestrator.py)
- [schemas.py](/d:/projects/persona_engine/app/types/schemas.py)
- [sqlite_repo.py](/d:/projects/persona_engine/app/repositories/sqlite_repo.py)

#### 交付物

- `relationship_memory` 生命周期规则
- 记忆合并策略
- 记忆显著性评分
- 新的 debug 字段：为什么这条记忆被合并、保留、再激活

#### 验收标准

- 多轮互动后不会产生大量语义重复的关系记忆
- 同类 ritual 和关系事件会沉淀成更稳定的记忆簇
- 检索结果更偏“关系主线”而不是噪声碎片

### P0-2 ritual 类型扩展

#### 目标

把 ritual 从“重复动作识别”升级成“关系节律识别”。

#### 重点工作

- 区分 `touch ritual`、`dialogue ritual`、`timing ritual`、`repair ritual`
- 支持“动作 + 文本”的混合 ritual
- 支持“固定时间 / 固定开场 / 固定收尾”这类节律模式
- 把 ritual 类型写进事件和记忆，而不是只留一个泛化标签

#### 主要改动模块

- [embodied_ritual_tracker.py](/d:/projects/persona_engine/app/services/embodied_ritual_tracker.py)
- [event_detector.py](/d:/projects/persona_engine/app/services/event_detector.py)
- [session_host.py](/d:/projects/persona_engine/app/runtime/session_host.py)

#### 验收标准

- 系统能区分“用户只是频繁点击”和“关系里形成了稳定仪式”
- 不同 ritual 类型会导向不同的关系事件和记忆

### P0-3 评测与回归闭环

#### 目标

让“人格连续性、边界感、关系推进、防漂移”变成可回归测试的能力，而不是主观感觉。

#### 重点工作

- 建立标准场景集：
  - 连续感
  - 塑形感
  - 边界感
  - 抗诱导
  - ritual 形成
  - 关系修复
- 建立 replay-based regression
- 输出更稳定的 decision trace
- 让桌面端 debug 支持前后轮对比

#### 主要改动模块

- [tests](/d:/projects/persona_engine/tests)
- [persona_update_interpreter.py](/d:/projects/persona_engine/app/services/persona_update_interpreter.py)
- [persona_write_gate.py](/d:/projects/persona_engine/app/services/persona_write_gate.py)
- [desktop/src/components/ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)

#### 交付物

- 回归场景目录
- 统一评测脚本
- 更可读的 debug trace

#### 验收标准

- 关键场景能稳定复现
- 改规则后能快速知道是“关系更真实了”还是“边界被打穿了”

### P0 结束判断

P0 完成后，系统应该达到这种状态：

- 关系记忆明显更稳
- ritual 不再只是单点特征，而是关系节律结构
- 我们能用测试和 replay 判断改动是否真的提升了产品主轴

---

## P1：陪伴体验增强

### P1-1 语音链路

#### 目标

补上陪伴产品最直接的“活着感”来源，但不污染人格主链。

#### 开发顺序

1. 先做 TTS 输出
2. 再做 STT 输入
3. 再做 mood 驱动的语音风格

#### 原则

- 语音是表现层与输入层能力，不直接改长期人格
- 文本主链仍然是第一公民
- 语音链可开关、可替换、可失败降级

#### 主要改动模块

- `app/runtime/` 下新增 audio host
- `desktop/` 增加音频播放与录音采集
- 未来可单独新增 `app/services/audio_*`

#### 验收标准

- 能稳定播报回复
- STT 不会破坏现有聊天链
- `current_state.mood` 能影响语气，而不是强行写入人格

### P1-2 Live2D 舞台状态机

#### 目标

把当前偏规则映射的舞台层升级成更完整的状态机。

#### 重点工作

- 定义 `idle / attentive / playful / guarded / ritual_ack / memory_ack` 等舞台状态
- 将动作、表情、反馈 cue、冷却、合并统一进一个状态机
- 明确“短期舞台状态”和“长期关系状态”的映射边界
- 为多模型资源建立更统一的动作配置结构

#### 主要改动模块

- [expressionMapper.js](/d:/projects/persona_engine/desktop/src/live2d/expressionMapper.js)
- [modelLoader.js](/d:/projects/persona_engine/desktop/src/live2d/modelLoader.js)
- [sceneStore.js](/d:/projects/persona_engine/desktop/src/live2d/sceneStore.js)
- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)

#### 验收标准

- 舞台反馈更连贯，不像一堆离散规则拼起来的
- 不同关系阶段和 ritual 强度带来的表演差异更明显

### P1-3 录制/回放升级为评测工具

#### 目标

把当前“前端可录制回放”升级成真正的产品调优工具。

#### 重点工作

- 导出/导入回放 JSON
- 回放结果比对
- 用录制数据驱动 cue、ritual、记忆命中调优

#### 主要改动模块

- [App.jsx](/d:/projects/persona_engine/desktop/src/App.jsx)
- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)

#### 验收标准

- 一段典型互动可长期保存并重复回放
- 能用同一段数据比较两版规则差异

### P1 结束判断

P1 完成后，系统应该达到这种状态：

- 陪伴感显著增强
- 语音与舞台开始形成统一体感
- 前端回放从演示工具升级为调优工具

---

## P2：平台化与产品化收尾

### P2-1 多入口与渠道适配

#### 目标

让同一 persona 能更自然地服务桌面端、Web 和未来的聊天渠道。

#### 重点工作

- 完善 channel adapter
- 增加多入口 session 策略
- 区分各入口可用动作、节奏和上下文长度

#### 主要改动模块

- [session_host.py](/d:/projects/persona_engine/app/runtime/session_host.py)
- [request_mapper.py](/d:/projects/persona_engine/app/runtime/request_mapper.py)
- [channel_adapter.py](/d:/projects/persona_engine/app/runtime/channel_adapter.py)

#### 验收标准

- 新接一个入口不需要改人格主链
- 同一角色在不同入口仍保持连续感

### P2-2 插件能力升级

#### 目标

让插件从“有钩子”升级成“有能力边界、能被复用”。

#### 重点工作

- 官方插件示例
- 能力声明与权限约束
- 插件失败隔离
- 世界状态、日历、外部记忆等插件模板

#### 主要改动模块

- [app/plugins](/d:/projects/persona_engine/app/plugins)

#### 验收标准

- 新能力不必改主编排器
- 插件不能绕过长期写入 gate

### P2-3 角色资产与作者工作流

#### 目标

让 Persona Engine 不只适合“工程迭代”，也适合“角色制作”。

#### 重点工作

- 角色 preset 管理
- persona seed 编辑流程
- Live2D 模型包规范
- ritual / relationship 配置模板

#### 验收标准

- 新角色创建不再依赖手改多处代码
- 角色配置和模型资源能成套管理

### P2-4 发布工程

#### 目标

从“内部能跑”走向“别人能装、能用、能更新”。

#### 重点工作

- 安装包和升级路径
- 崩溃日志与诊断包
- 首启引导
- 备份导出/导入体验优化
- 文档站与版本说明

#### 验收标准

- 非开发者也能顺利启动桌面端
- 遇到问题能导出足够的诊断信息

### P2 结束判断

P2 完成后，系统应该达到这种状态：

- 后端内核稳定
- 前端体验完整
- 平台扩展边界清楚
- 开始具备真正对外试用的条件

---

## 推荐执行顺序

如果只看未来三个迭代，我建议按下面顺序推进：

1. `P0-1` 关系记忆治理
2. `P0-2` ritual 类型扩展
3. `P0-3` 评测与回归闭环

这三步做完，再进入：

4. `P1-1` 语音链路
5. `P1-2` Live2D 舞台状态机
6. `P1-3` 录制/回放升级

最后再做：

7. `P2-1` 多入口
8. `P2-2` 插件能力升级
9. `P2-3` 角色资产工作流
10. `P2-4` 发布工程

## 最终判断

参考 AIRI，我们接下来最该学的不是“做更大”，而是“把外壳和基础设施补得更成熟”。

但 Persona Engine 仍然要坚持自己的核心方向：

- 关系沉淀优先于平台膨胀
- 可解释的塑形优先于无边界的迎合
- 陪伴体验增强要服务人格连续性，而不是替代它

如果沿着这份路线走，Persona Engine 会逐步从“有特色的角色原型”变成“有明确技术护城河的陪伴体内核”。
