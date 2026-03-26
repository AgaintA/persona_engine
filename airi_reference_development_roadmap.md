# Persona Engine 借鉴 AIRI 的开发路线

## 目标

这份路线不是把 Persona Engine 做成另一个 AIRI。

目标是有选择地吸收 AIRI 在以下方面的成熟经验：

- 产品化外壳
- 设置与引导流程
- Live2D 资产与舞台工程
- 音频输入输出工程化
- 角色卡与资源工作流

同时继续坚持 Persona Engine 自己的主线：

- 长期人格连续性
- 关系塑形
- 可解释的防漂移写入机制

一句话原则：

`借 AIRI 的壳和工程，不借 AIRI 的大平台化路径。`

## 不变边界

后续所有借鉴都不应该破坏这些边界：

- `traits / relationship / current_state` 三层结构保持稳定
- `persona_update_interpreter + persona_write_gate` 继续作为长期写入门
- `persona_card` 只承载身份资料，不进入核心人格注入
- Live2D、语音、设置流程都服务于人格内核，而不是反过来主导人格
- 主界面继续保持“数字人 + 聊天窗口”为核心，复杂功能收进 `Setting` 或开发者层

## 不建议借的部分

这些 AIRI 能力目前不建议直接照搬：

- 大一统多应用 monorepo
- 重平台化的 agent/service 扩张
- 过度暴露的开发者工具主界面
- 为了多能力接入而稀释人格主链

## 优先级总览

### P0 产品化外壳

先把首启流程、设置结构、provider 设置体验做成熟。

### P1 舞台工程

再把 Live2D 资产管理、反馈动作系统、模型配置工作流整理成正式舞台层。

### P2 音频工程

把语音输入输出、VAD、调试能力、provider playground 做成稳定工程。

### P3 角色资产与多角色准备

最后整理角色卡、模型包、音色卡、角色切换的工作流，为未来多角色铺路。

---

## P0：产品化外壳

### P0-1 首启引导升级

#### 目标

借鉴 AIRI 的 onboarding dialog，把当前“人物画像”升级成更清楚的首启引导，但仍然坚持只收不影响人格的身份资料。

#### 参考 AIRI

- [onboarding-dialog.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/dialogs/onboarding/onboarding-dialog.vue)
- [step-provider-selection.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/dialogs/onboarding/step-provider-selection.vue)
- [step-provider-configuration.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/dialogs/onboarding/step-provider-configuration.vue)

#### 建议改动

- 把当前单页“人物画像”改成 3 步流程：
  - `人物画像`
  - `语音与模型选择`
  - `开始使用`
- 明确区分：
  - 用户身份资料
  - 语音 provider 设置
  - 模型与舞台默认项
- 支持跳过高级配置，先快速进入产品

#### 主要模块

- [PersonaCardModal.jsx](/d:/projects/persona_engine/desktop/src/components/PersonaCardModal.jsx)
- [PersonaCardForm.jsx](/d:/projects/persona_engine/desktop/src/components/PersonaCardForm.jsx)
- [App.jsx](/d:/projects/persona_engine/desktop/src/App.jsx)

#### 验收标准

- 首次启动时不需要用户理解太多技术概念
- 不再把 provider 细节、开发参数混进画像流程
- 用户能在 1 分钟内完成初始化并开始聊天

### P0-2 Setting 信息架构重构

#### 目标

借鉴 AIRI 的 settings layout，把当前 `Setting` 从“功能堆叠”变成明确的信息架构。

#### 参考 AIRI

- [provider-settings-layout.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/provider-settings-layout.vue)
- [provider-settings-container.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/provider-settings-container.vue)

#### 建议改动

- 把 `Setting` 固定拆成：
  - `Profile`
  - `Voice`
  - `Stage`
  - `Language`
  - `Developer`
- 每一层内部统一为：
  - `Basic`
  - `Advanced`
  - `Preview / Test`
- 把不常用字段继续下沉，避免第一屏太满

#### 主要模块

- [ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)
- [index.css](/d:/projects/persona_engine/desktop/src/index.css)

#### 验收标准

- Setting 不再像开发后台
- 用户能快速找到音色、语速、语言、缩放等常用项
- 开发者项不会污染主设置体验

### P0-3 语音 provider 设置体验升级

#### 目标

参考 AIRI 的语音 provider settings，把现有 Azure / MiniMax / 豆包配置做成可测试、可切换、可回退的完整体验。

#### 参考 AIRI

- [speech-provider-settings.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/speech-provider-settings.vue)
- [transcription-provider-settings.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/transcription-provider-settings.vue)
- [speech-playground.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/speech-playground.vue)
- [transcription-playground.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/providers/transcription-playground.vue)

#### 建议改动

- 语音输出和语音输入 provider 分开配置
- 每个 provider 都有：
  - `status`
  - `basic settings`
  - `advanced settings`
  - `preview / test`
- 明确显示当前实际使用的 provider 与回退链

#### 主要模块

- [provider_registry.py](/d:/projects/persona_engine/app/runtime/provider_registry.py)
- [ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)
- [speechRuntime.js](/d:/projects/persona_engine/desktop/src/audio/speechRuntime.js)
- [transcriptionRuntime.js](/d:/projects/persona_engine/desktop/src/audio/transcriptionRuntime.js)

#### 验收标准

- 用户能看懂“当前在用哪个 provider”
- 切换 provider 时不会影响主聊天链
- 预览、试听、转写测试不需要真正发一轮对话

---

## P1：舞台工程

### P1-1 Live2D 资产管理升级

#### 目标

借鉴 AIRI 的模型加载与缓存思路，把当前 Live2D 从“本地文件夹 + 手工集成”升级成更规范的资产工作流。

#### 参考 AIRI

- [stage-ui-live2d/package.json](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui-live2d/package.json)
- [live2d-zip-loader.ts](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui-live2d/src/utils/live2d-zip-loader.ts)
- [live2d-opfs-registration.ts](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui-live2d/src/utils/live2d-opfs-registration.ts)

#### 建议改动

- 支持导入模型 zip 包
- 增加模型索引缓存与本地注册
- 给每个模型配套 metadata：
  - 支持动作组
  - 支持表情组
  - 默认缩放
  - 默认锚点
  - 推荐嘴型参数
- 支持清缓存与重新注册

#### 主要模块

- [modelLoader.js](/d:/projects/persona_engine/desktop/src/live2d/modelLoader.js)
- [sceneStore.js](/d:/projects/persona_engine/desktop/src/live2d/sceneStore.js)
- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)

#### 验收标准

- 新增模型不再需要人工改很多代码
- 模型切换和预览更稳定
- 模型参数差异不再大量散落在组件逻辑里

### P1-2 反馈动作系统

#### 目标

借鉴 AIRI 的舞台语言思路，为 Persona Engine 建立一层正式的动作反馈系统。

#### 建议改动

- 建立统一 `presentation cue` 协议：
  - `micro`
  - `affect`
  - `relationship`
- 第一批做 8 组反馈：
  - `ack`
  - `warmth`
  - `playful`
  - `guard`
  - `repair`
  - `memory`
  - `ritual`
  - `invite`
- 没有现成 motion 时，用参数脉冲替代

#### 主要模块

- [presentationDirector.js](/d:/projects/persona_engine/desktop/src/live2d/presentationDirector.js)
- [stageStateMachine.js](/d:/projects/persona_engine/desktop/src/live2d/stageStateMachine.js)
- [expressionMapper.js](/d:/projects/persona_engine/desktop/src/live2d/expressionMapper.js)
- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)

#### 验收标准

- 反馈动作开始体现关系意义，而不只是随机 motion
- 重要关系 cue 的舞台反馈明显强于普通 idle
- 嘴型、表情、反馈动作之间不打架

### P1-3 模型设置面板工程化

#### 目标

借鉴 AIRI 的 live2d settings，把当前 `Studio` 变成更清楚的模型调试层，而不是零散按钮。

#### 参考 AIRI

- [live2d.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/scenarios/settings/model-settings/live2d.vue)

#### 建议改动

- 将 `Studio` 面板拆成：
  - `View`
  - `Motion`
  - `Expression`
  - `Runtime`
  - `Maintenance`
- 增加：
  - `reset defaults`
  - `clear model cache`
  - `runtime motion picker`

#### 主要模块

- [Live2DViewer.jsx](/d:/projects/persona_engine/desktop/src/components/Live2DViewer.jsx)
- [sceneStore.js](/d:/projects/persona_engine/desktop/src/live2d/sceneStore.js)

#### 验收标准

- Studio 更像工具面板，而不是开发遗留区域
- 用户设置和开发调试彻底分层

---

## P2：音频工程

### P2-1 VAD 与录音输入稳定性

#### 目标

参考 AIRI 的音频工程，把当前可用的麦克风链路升级成稳定的语音输入系统。

#### 参考 AIRI

- [audio/package.json](/d:/projects/persona_engine/external_projects/airi/packages/audio/package.json)
- `stage-ui` 下的 `audio spectrum / level meter / transcription playground` 相关组件

#### 建议改动

- 增加更稳定的 VAD / silence commit 规则
- 麦克风录音前后提供明显状态反馈
- 音量电平、录音失败、设备错误更可见
- 分离：
  - `press to talk`
  - `single turn`
  - `continuous`

#### 主要模块

- [transcriptionRuntime.js](/d:/projects/persona_engine/desktop/src/audio/transcriptionRuntime.js)
- [azureTranscriptionProvider.js](/d:/projects/persona_engine/desktop/src/audio/providers/azureTranscriptionProvider.js)
- [App.jsx](/d:/projects/persona_engine/desktop/src/App.jsx)

#### 验收标准

- 录音开启、结束、失败的行为稳定可预期
- 用户能知道当前是否真的在听
- 长按、单击、连续模式不互相干扰

### P2-2 语音 playground

#### 目标

给 provider 增加调试和对比工具，但放在开发者层，不污染主界面。

#### 建议改动

- 在 `Setting > Developer` 下增加：
  - `TTS test`
  - `STT test`
  - `provider compare`
  - `voice latency`
- 可以单独测：
  - 一段文本的 TTS
  - 一段录音的 STT
  - 返回的 word boundary / viseme / blend frame

#### 主要模块

- [ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)
- [api.py](/d:/projects/persona_engine/app/api.py)

#### 验收标准

- 不用真实聊天也能定位 provider 问题
- lipsync 问题可以快速判定是上游还是前端

---

## P3：角色资产与多角色准备

### P3-1 角色卡与角色选择

#### 目标

借鉴 AIRI 的 `character-card / voice-card`，为未来多角色做准备。

#### 参考 AIRI

- [character-card.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/menu/character-card.vue)
- [voice-card.vue](/d:/projects/persona_engine/external_projects/airi/packages/stage-ui/src/components/menu/voice-card.vue)

#### 建议改动

- 角色卡承载：
  - 名字
  - 身份资料
  - 默认模型
  - 默认音色
  - 默认舞台风格
- 音色选择从下拉进一步升级成更明确的卡片化选择

#### 主要模块

- [PersonaCardForm.jsx](/d:/projects/persona_engine/desktop/src/components/PersonaCardForm.jsx)
- [PersonaCardModal.jsx](/d:/projects/persona_engine/desktop/src/components/PersonaCardModal.jsx)
- [ChatPanel.jsx](/d:/projects/persona_engine/desktop/src/components/ChatPanel.jsx)

#### 验收标准

- 角色资产开始成套化
- 后续扩展第二个角色时不需要重做设置结构

### P3-2 角色资源包规范

#### 目标

把模型、音色、画像、舞台参数整理成角色包，而不是散落配置。

#### 建议改动

- 设计 `character bundle` 结构：
  - `persona_card.json`
  - `model metadata`
  - `voice preset`
  - `stage preset`
- 后续可支持导入/导出

#### 验收标准

- 一套角色资源可以被复制、共享、回滚
- 角色与模型、音色、舞台不再松散耦合

---

## 推荐执行顺序

如果按“短期收益最大、又不偏离主线”的顺序推进，我建议这样排：

1. `P0-1` 首启引导升级
2. `P0-2` Setting 信息架构重构
3. `P0-3` 语音 provider 设置体验升级
4. `P1-1` Live2D 资产管理升级
5. `P1-2` 反馈动作系统
6. `P2-1` VAD 与录音输入稳定性
7. `P2-2` 语音 playground
8. `P3-1` 角色卡与角色选择
9. `P3-2` 角色资源包规范

## 最终判断

参考 AIRI，Persona Engine 现在最值得借的，不是更大的平台规模，而是更成熟的：

- 首启引导
- 设置结构
- 语音 provider 工程
- Live2D 资产工作流
- 角色资产工作流

如果沿着这份路线推进，Persona Engine 会继续保持“人格内核优先”，同时逐步长出更成熟的产品外壳和舞台工程能力。
