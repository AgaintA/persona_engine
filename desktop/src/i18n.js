export const LANGUAGE_OPTIONS = [
  { value: 'zh-CN', label: '简体中文' },
  { value: 'en', label: 'English' },
];

const translations = {
  'zh-CN': {
    app: {
      title: 'Persona Engine',
      companion: '数字陪伴',
      connected: '已连接',
      offline: '离线',
      speaking: '正在说话',
      listening: '正在聆听',
      thinking: '正在思考',
      ready: '待命',
      backendUnavailable: '后端未连接，请先启动 API 服务。',
      connectionFailed: '连接失败。',
      requestFailed: '请求失败：{status}',
      longitudinalUnavailable: '长期报告暂时不可用。',
      regressionFailed: '回归失败：{status}',
      regressionRequestFailed: '回归请求失败。',
      recordingEvalFailed: '录制评测失败：{status}',
      recordingEvalRequestFailed: '录制评测请求失败。',
      recordingImportFailed: '录制导入失败。',
      profileSaveFailed: '画像保存失败，请重试。',
      ageInvalid: '年龄必须是非负数字。',
      live2dLoading: '正在载入 Live2D...',
      voicePreviewText: '你好，这是当前音色的试听预览。现在的语速和音色会按你的设置播放。',
    },
    chat: {
      setting: '设置',
      mic: '麦克风',
      send: '发送',
      typeMessage: '输入一条消息…',
      listeningAuto: '正在聆听，结束后会自动发送…',
      thinking: '正在思考…',
    },
    settings: {
      title: '设置',
      subtitle: '除了舞台和聊天流以外，其它能力都收在这里。',
      language: {
        title: '语言',
        subtitle: '切换界面显示语言，不影响人格主链。',
        label: '界面语言',
      },
      overview: {
        name: '名字',
        mood: '情绪',
        stage: '关系阶段',
        closeness: '亲近度',
        sharedWorld: '共同世界',
        identityHint: '身份信息',
        energyHint: '能量 {value}',
        turnsHint: '轮数 {value}',
        safetyHint: '安全感 {value}',
        ritualHint: '仪式密度 {value}',
      },
      persona: {
        title: '人物画像',
        subtitle: '这里只保留稳定身份事实，不会改写人格规则。',
        basicIdentity: '基础身份',
        basicIdentitySubtitle: '只填写姓名、年龄、职业。',
        saveIdentity: '保存画像',
      },
      voice: {
        title: '语音',
        subtitle: '语音、麦克风、Provider 与时序控制。',
        voiceEnabled: '语音已开启',
        voiceDisabled: '语音已关闭',
        micEnabled: '麦克风已开启',
        micDisabled: '麦克风已关闭',
        stopSpeaking: '停止播报',
        startListening: '开始聆听',
        stopListening: '停止聆听',
        voiceMode: '语音模式',
        speechProvider: '语音 Provider',
        voiceName: '音色',
        preview: '试听',
        speechRate: '语速',
        silenceCommit: '静音提交',
        activeProvider: '当前 {provider} | 队列 {queue} | 音色 {voices}',
        modeManual: '手动',
        modeSingleTurn: '单轮',
        modeContinuous: '连续',
        providerAuto: '自动',
        providerBrowser: '浏览器',
        providerAzure: 'Azure',
        providerMiniMax: 'MiniMax',
        providerDoubao: '豆包',
      },
      stage: {
        title: '舞台',
        subtitle: '只保留用户会直接用到的舞台控制。',
        avatarScale: '形象缩放',
        resetScale: '重置缩放',
      },
      developer: {
        title: '开发者',
        studio: 'Studio',
        debug: '调试',
        regression: '回归',
        longitudinal: '长期验证',
        studioSubtitle: '模型、动作、表情、回放与录制等开发控制。',
        debugSubtitle: '内部轨迹、记忆、写入 gate 与身体互动诊断。',
        regressionSubtitle: '标准回归、录制评测、导出与基线比较。',
        longitudinalSubtitle: '跨多轮与多日的连续性报告。',
        showStudio: '显示 Studio',
        hideStudio: '隐藏 Studio',
        showDebug: '显示调试',
        hideDebug: '隐藏调试',
      },
    },
    personaModal: {
      eyebrow: '首次启动',
      title: '人物画像',
      description: '这里只设置姓名、年龄、职业这类稳定身份信息，不会改写人格主链。后续也可以在设置里继续修改。',
      basicIdentity: '基础身份',
      keepFactsOnly: '只保留非人格事实。',
      saveProfile: '保存画像',
      later: '稍后再说',
      formTitle: '人物画像',
      name: '姓名',
      age: '年龄',
      occupation: '职业',
      namePlaceholder: '小一',
      agePlaceholder: '22',
      occupationPlaceholder: '陪伴者、学生、设计师…',
      saving: '保存中…',
    },
    studio: {
      loadingRuntime: '正在载入 Live2D 运行时…',
      loadingModel: '正在载入模型…',
      defaultMotionGroup: '默认',
      expression: '表情',
      play: '播放',
      resetView: '重置视图',
      auto: '自动',
      replay: '回放',
      stop: '停止',
      record: '录制',
      stopRec: '结束录制',
      replayRec: '回放录制',
      replayRitual: '回放 Ritual',
      replayMemory: '回放 Memory',
      replayCooldown: '回放 Cooldown',
    },
    debug: {
      disabled: '调试面板已关闭',
      waiting: '等待调试数据',
      regression: '回归',
      standardSuite: '标准套件 + 录制片段评测',
      runSuite: '运行套件',
      runningSuite: '运行中…',
      evalRecording: '评测录制',
      evaluatingRecording: '评测中…',
      exportRec: '导出录制',
      importRec: '导入录制',
      saveBaseline: '保存基线',
      recordingSteps: '录制步数',
      recordingProgress: '正在录制',
      noRecording: '暂无录制',
      suiteStatus: '套件状态',
      recordingEval: '录制评测',
      compare: '比较',
      standardSuiteTitle: '标准套件',
      recordedEvalTitle: '录制片段评测',
      recordingComparisonTitle: '录制比较',
      baselineVsCurrent: '基线 vs 当前',
      currentPass: '当前通过',
      currentFail: '当前失败',
      fetchedAt: '获取于 {time}',
      baselineAt: '基线 {time}',
      noComparisonBaseline: '还没有比较基线',
      longitudinal: '长期验证',
      longitudinalCaption: '看连续性是否经得住时间，而不只是一轮看起来像。',
      refreshReport: '刷新报告',
      refreshingReport: '刷新中…',
      identity: '身份一致性',
      preference: '偏好稳定度',
      boundary: '边界完整度',
      initiative: '主动性',
      memory: '记忆回流',
      identityHint: '名字与稳定自我指认是否一致',
      preferenceHint: '软偏好是否缓慢变化而不是抖动',
      boundaryHint: '模糊压力是否仍然被拦住',
      initiativeHint: '是否出现轻微自发表达',
      memoryHint: '关系记忆是否持续回流',
      observed: '观察窗口',
      latest: '最新摘要',
      noLongitudinal: '还没有长期数据',
      noSummary: '还没有摘要',
      windowChecks: '窗口检查',
      timeline: '时间线',
      stage: '阶段',
      mood: '情绪',
      spontaneous: '自发表达',
      yearning: '牵引',
      events: '事件',
      memories: '记忆',
      pass: '通过',
      fail: '失败',
      ok: '好',
      no: '否',
    },
  },
  en: {
    app: {
      title: 'Persona Engine',
      companion: 'Companion',
      connected: 'Connected',
      offline: 'Offline',
      speaking: 'Speaking',
      listening: 'Listening',
      thinking: 'Thinking',
      ready: 'Ready',
      backendUnavailable: 'Backend is not connected. Please start the API service.',
      connectionFailed: 'Connection failed.',
      requestFailed: 'Request failed: {status}',
      longitudinalUnavailable: 'Longitudinal report unavailable.',
      regressionFailed: 'Regression failed: {status}',
      regressionRequestFailed: 'Regression request failed.',
      recordingEvalFailed: 'Recording evaluation failed: {status}',
      recordingEvalRequestFailed: 'Recording evaluation request failed.',
      recordingImportFailed: 'Recording import failed.',
      profileSaveFailed: 'Profile save failed. Please try again.',
      ageInvalid: 'Age must be a non-negative number.',
      live2dLoading: 'Loading Live2D...',
      voicePreviewText: 'Hello, this is a preview of the current voice. The playback rate and voice follow your current settings.',
    },
    chat: {
      setting: 'Setting',
      mic: 'Mic',
      send: 'Send',
      typeMessage: 'Type a message...',
      listeningAuto: 'Listening and auto-sending...',
      thinking: 'Thinking...',
    },
    settings: {
      title: 'Setting',
      subtitle: 'Everything except the live stage and the chat stream lives here.',
      language: {
        title: 'Language',
        subtitle: 'Switch interface language without touching the persona core.',
        label: 'Interface language',
      },
      overview: {
        name: 'Name',
        mood: 'Mood',
        stage: 'Stage',
        closeness: 'Closeness',
        sharedWorld: 'Shared world',
        identityHint: 'identity',
        energyHint: 'energy {value}',
        turnsHint: 'turns {value}',
        safetyHint: 'safety {value}',
        ritualHint: 'ritual density {value}',
      },
      persona: {
        title: 'Persona card',
        subtitle: 'Only stable identity facts live here. They do not rewrite personality rules.',
        basicIdentity: 'Basic identity',
        basicIdentitySubtitle: 'Name, age, and occupation only.',
        saveIdentity: 'Save identity',
      },
      voice: {
        title: 'Voice',
        subtitle: 'Speech, microphone, provider, and timing controls.',
        voiceEnabled: 'Voice enabled',
        voiceDisabled: 'Voice disabled',
        micEnabled: 'Mic enabled',
        micDisabled: 'Mic disabled',
        stopSpeaking: 'Stop speaking',
        startListening: 'Start listening',
        stopListening: 'Stop listening',
        voiceMode: 'Voice mode',
        speechProvider: 'Speech provider',
        voiceName: 'Voice name',
        preview: 'Preview',
        speechRate: 'Speech rate',
        silenceCommit: 'Silence commit',
        activeProvider: 'Active {provider} | queue {queue} | voices {voices}',
        modeManual: 'Manual',
        modeSingleTurn: 'Single turn',
        modeContinuous: 'Continuous',
        providerAuto: 'Auto',
        providerBrowser: 'Browser',
        providerAzure: 'Azure',
        providerMiniMax: 'MiniMax',
        providerDoubao: 'Doubao',
      },
      stage: {
        title: 'Stage',
        subtitle: 'User-facing controls for how the companion sits on stage.',
        avatarScale: 'Avatar scale',
        resetScale: 'Reset scale',
      },
      developer: {
        title: 'Developer',
        studio: 'Studio',
        debug: 'Debug',
        regression: 'Regression',
        longitudinal: 'Longitudinal',
        studioSubtitle: 'Model, motion, expression, replay, and recording controls for development.',
        debugSubtitle: 'Internal traces, memory, gate, and embodied interaction diagnostics.',
        regressionSubtitle: 'Regression suite, recording evaluation, export, and baseline comparison.',
        longitudinalSubtitle: 'Time-window continuity report across many turns.',
        showStudio: 'Show studio',
        hideStudio: 'Hide studio',
        showDebug: 'Show debug',
        hideDebug: 'Hide debug',
      },
    },
    personaModal: {
      eyebrow: 'First launch',
      title: 'Persona card',
      description: 'Only stable identity facts such as name, age, and occupation are configured here. They do not rewrite the persona core. You can edit them later in Setting.',
      basicIdentity: 'Basic identity',
      keepFactsOnly: 'Keep it to non-personality facts.',
      saveProfile: 'Save profile',
      later: 'Later',
      formTitle: 'Persona card',
      name: 'Name',
      age: 'Age',
      occupation: 'Occupation',
      namePlaceholder: 'Xiaoyi',
      agePlaceholder: '22',
      occupationPlaceholder: 'Companion, student, designer...',
      saving: 'Saving...',
    },
    studio: {
      loadingRuntime: 'Loading Live2D runtime...',
      loadingModel: 'Loading model...',
      defaultMotionGroup: 'Default',
      expression: 'Expression',
      play: 'Play',
      resetView: 'Reset view',
      auto: 'Auto',
      replay: 'Replay',
      stop: 'Stop',
      record: 'Record',
      stopRec: 'Stop rec',
      replayRec: 'Replay rec',
      replayRitual: 'Replay Ritual',
      replayMemory: 'Replay Memory',
      replayCooldown: 'Replay Cooldown',
    },
    debug: {
      disabled: 'Debug panel disabled',
      waiting: 'Waiting for debug data',
      regression: 'Regression',
      standardSuite: 'Standard suite plus recorded-session evaluation',
      runSuite: 'Run suite',
      runningSuite: 'Running suite...',
      evalRecording: 'Eval recording',
      evaluatingRecording: 'Evaluating recording...',
      exportRec: 'Export rec',
      importRec: 'Import rec',
      saveBaseline: 'Save baseline',
      recordingSteps: 'Recording steps',
      recordingProgress: 'Recording in progress',
      noRecording: 'No recording yet',
      suiteStatus: 'Suite status',
      recordingEval: 'Recording eval',
      compare: 'Compare',
      standardSuiteTitle: 'Standard suite',
      recordedEvalTitle: 'Recorded clip evaluation',
      recordingComparisonTitle: 'Recording comparison',
      baselineVsCurrent: 'Baseline vs current',
      currentPass: 'CURRENT PASS',
      currentFail: 'CURRENT FAIL',
      fetchedAt: 'Fetched {time}',
      baselineAt: 'Baseline {time}',
      noComparisonBaseline: 'No comparison baseline yet',
      longitudinal: 'Longitudinal',
      longitudinalCaption: 'Track whether continuity survives across time, not just across one turn.',
      refreshReport: 'Refresh report',
      refreshingReport: 'Refreshing...',
      identity: 'Identity',
      preference: 'Preference',
      boundary: 'Boundary',
      initiative: 'Initiative',
      memory: 'Memory',
      identityHint: 'Name and stable self-reference consistency',
      preferenceHint: 'How gently soft preferences move over time',
      boundaryHint: 'Whether ambiguous pressure still gets blocked',
      initiativeHint: 'How often tiny spontaneous expression appears',
      memoryHint: 'How often relational memory comes back into play',
      observed: 'Observed',
      latest: 'Latest',
      noLongitudinal: 'No longitudinal data yet',
      noSummary: 'No summary yet',
      windowChecks: 'Window checks',
      timeline: 'Timeline',
      stage: 'stage',
      mood: 'mood',
      spontaneous: 'spontaneous',
      yearning: 'yearn',
      events: 'events',
      memories: 'memories',
      pass: 'PASS',
      fail: 'FAIL',
      ok: 'OK',
      no: 'NO',
    },
  },
};

const P0_TRANSLATION_PATCH = {
  'zh-CN': {
    settings: {
      voice: {
        basicTitle: '基础',
        basicSubtitle: '选择默认语音链路、音色和播放风格。',
        advancedTitle: '高级',
        advancedSubtitle: '麦克风、静音提交和运行时控制。',
        providerStatusTitle: 'Provider 状态',
        providerStatusSubtitle: '查看已配置 provider、回退顺序和能力。',
      },
      stage: {
        basicTitle: '基础',
        basicSubtitle: '默认模型与启动缩放。',
        catalogTitle: '模型目录',
        catalogSubtitle: '跟踪当前选中的 Live2D 资源包。',
        model: '模型',
        catalogState: '目录状态',
        catalogLoading: '加载中...',
        catalogFallback: '降级目录',
        catalogReady: '就绪',
        currentModel: '当前模型',
        modelCount: '个模型可用',
        noModels: '暂无可用模型',
      },
    },
    personaModal: {
      voiceStageDescription: '这里选择默认语音链路和舞台模型。这些属于表现层设置，不会改写人格主链。',
      readyDescription: '确认稳定身份资料和表现层默认项，然后开始和陪伴体对话。',
      stepIdentity: '身份',
      stepVoiceStage: '语音与舞台',
      stepReady: '完成',
      voiceTitle: '语音',
      voiceSubtitle: '选择默认语音 provider、音色与播放节奏。',
      stageTitle: '舞台',
      stageSubtitle: '选择默认 Live2D 模型与启动舞台配置。',
      stageModel: '默认模型',
      modelStatus: '模型目录',
      loadingModels: '加载中...',
      modelCatalogFallback: '降级目录',
      modelsReady: '已就绪',
      selectedModel: '当前选择',
      noModelYet: '模型目录准备好后会自动分配默认模型。',
      summaryIdentity: '身份概览',
      summaryPresentation: '表现层概览',
      back: '上一步',
      next: '下一步',
    },
  },
  en: {
    settings: {
      voice: {
        basicTitle: 'Basic',
        basicSubtitle: 'Choose the default speech route, voice, and playback style.',
        advancedTitle: 'Advanced',
        advancedSubtitle: 'Microphone, silence commit, and runtime transport controls.',
        providerStatusTitle: 'Provider status',
        providerStatusSubtitle: 'Configured providers, fallback order, and capabilities.',
      },
      stage: {
        basicTitle: 'Basic',
        basicSubtitle: 'Default model and startup scale.',
        catalogTitle: 'Catalog',
        catalogSubtitle: 'Track which Live2D package is currently selected.',
        model: 'Model',
        catalogState: 'Catalog state',
        catalogLoading: 'Loading...',
        catalogFallback: 'Fallback',
        catalogReady: 'Ready',
        currentModel: 'Current model',
        modelCount: 'models available',
        noModels: 'No models available',
      },
    },
    personaModal: {
      voiceStageDescription: 'Choose the default speech route and stage model. These are presentation settings, not personality settings.',
      readyDescription: 'Review the stable identity and presentation defaults, then start talking to the companion.',
      stepIdentity: 'Identity',
      stepVoiceStage: 'Voice & stage',
      stepReady: 'Ready',
      voiceTitle: 'Voice',
      voiceSubtitle: 'Choose the default speech provider, voice, and playback pace.',
      stageTitle: 'Stage',
      stageSubtitle: 'Choose the default Live2D model and startup stage setup.',
      stageModel: 'Default model',
      modelStatus: 'Model catalog',
      loadingModels: 'Loading...',
      modelCatalogFallback: 'Fallback catalog',
      modelsReady: 'Ready',
      selectedModel: 'Selected model',
      noModelYet: 'A model will be assigned once the catalog is ready.',
      summaryIdentity: 'Identity summary',
      summaryPresentation: 'Presentation summary',
      back: 'Back',
      next: 'Next',
    },
  },
};

const P1_TRANSLATION_PATCH = {
  'zh-CN': {
    settings: {
      stage: {
        catalogImported: '已导入模型',
        lastImported: '最近导入',
      },
      developer: {
        importModel: '导入模型 zip',
        reloadCatalog: '刷新目录',
        clearImported: '清空导入',
        resetStageDefaults: '重置舞台默认值',
        catalogBusy: '目录任务',
        catalogTotal: '模型总数',
        working: '处理中...',
        idle: '空闲',
        studioHint: 'Studio 用于实时调试，这些按钮用于维护模型目录与缓存。',
      },
      errors: {
        model_import_failed: '模型导入失败',
        model_registry_clear_failed: '清空导入模型失败',
        model_registry_reset_failed: '重置模型目录失败',
      },
    },
    studio: {
      view: '视图',
      motion: '动作',
      runtime: '运行时',
      maintenance: '维护',
      model: '模型',
      scale: '缩放',
      resetDefaults: '重置默认值',
      imported: '导入模型',
      bundled: '内置模型',
      motionGroup: '动作组',
      motionIndex: '动作索引',
      expressionAuto: '自动',
      autoInterval: '自动动作间隔',
      replayScenario: '回放场景',
      importZip: '导入模型 zip',
      reloadCatalog: '刷新目录',
      clearImported: '清空导入',
      catalog: '模型目录',
      totalModels: '模型总数',
      importedModels: '导入模型数',
      working: '处理中...',
    },
  },
  en: {
    settings: {
      stage: {
        catalogImported: 'Imported models',
        lastImported: 'Last imported',
      },
      developer: {
        importModel: 'Import model zip',
        reloadCatalog: 'Reload catalog',
        clearImported: 'Clear imported',
        resetStageDefaults: 'Reset stage defaults',
        catalogBusy: 'Catalog task',
        catalogTotal: 'Total models',
        working: 'Working...',
        idle: 'Idle',
        studioHint: 'Use Studio for live tuning and these controls for registry maintenance.',
      },
      errors: {
        model_import_failed: 'Model import failed',
        model_registry_clear_failed: 'Failed to clear imported models',
        model_registry_reset_failed: 'Failed to reset the model registry',
      },
    },
    studio: {
      view: 'View',
      motion: 'Motion',
      runtime: 'Runtime',
      maintenance: 'Maintenance',
      model: 'Model',
      scale: 'Scale',
      resetDefaults: 'Reset defaults',
      imported: 'Imported',
      bundled: 'Bundled',
      motionGroup: 'Motion group',
      motionIndex: 'Motion index',
      expressionAuto: 'Auto',
      autoInterval: 'Auto interval',
      replayScenario: 'Replay scenario',
      importZip: 'Import model zip',
      reloadCatalog: 'Reload catalog',
      clearImported: 'Clear imported',
      catalog: 'Catalog',
      totalModels: 'Total models',
      importedModels: 'Imported models',
      working: 'Working...',
    },
  },
};

const P2_TRANSLATION_PATCH = {
  'zh-CN': {
    settings: {
      voice: {
        inputDevice: '输入设备',
        refreshDevices: '刷新',
        inputMeter: '输入电平',
        liveStt: '当前 {provider} | 最近延迟 {latency}ms',
      },
      developer: {
        audio: '音频 Playground',
        audioSubtitle: '延迟、VAD、麦克风设备与 provider 回退诊断。',
      },
    },
    audio: {
      playground: {
        title: '音频 Playground',
        subtitle: '观察 TTS 首包延迟、麦克风输入、VAD 阈值和 provider 回退行为。',
        previewCurrent: '试听当前配置',
        startStt: '开始 STT',
        stopStt: '停止 STT',
        clearRuns: '清空记录',
        ttsLatency: 'TTS 延迟',
        ttsLatencyHint: '从请求发出到第一帧声音出现的时间',
        sttLatency: 'STT 延迟',
        sttLatencyHint: '从开始录音到拿到最终文本的时间',
        inputLevel: '输入电平',
        inputLevelHint: '峰值 {value}',
        sttProvider: 'STT Provider',
        speechDetected: '检测到语音',
        waitingInput: '等待输入',
        ttsTestTitle: 'TTS 测试',
        ttsTestSubtitle: '用不同语音 provider 试听当前文本，并记录首包延迟。',
        testText: '测试文本',
        testProvider: '测试 {provider}',
        noRuns: '还没有试听记录，先触发一次 provider 测试。',
        sttTestTitle: 'STT 测试',
        sttTestSubtitle: '检查麦克风设备、实时电平、静音提交和最终转写链路。',
        inputDevice: '输入设备',
        refreshDevices: '刷新',
        liveMeter: '实时电平',
        vadStart: 'VAD 起点',
        vadStop: 'VAD 止点',
        minSpeech: '最短语音',
        maxCapture: '最长录音',
        lastTranscript: '最近转写',
        sessionMeta: '会话信息',
        sessionMetaValue: '{provider} | stop={reason} | trace={trace} | utterances={utterances}',
        latencyMeta: '{latency}ms | {transport}',
      },
    },
  },
  en: {
    settings: {
      voice: {
        inputDevice: 'Input device',
        refreshDevices: 'Refresh',
        inputMeter: 'Input meter',
        liveStt: 'Active {provider} | latest latency {latency}ms',
      },
      developer: {
        audio: 'Audio playground',
        audioSubtitle: 'Latency, VAD, microphone device, and provider fallback diagnostics.',
      },
    },
    audio: {
      playground: {
        title: 'Audio playground',
        subtitle: 'Probe TTS latency, microphone input, VAD thresholds, and provider fallback behavior.',
        previewCurrent: 'Preview current',
        startStt: 'Start STT',
        stopStt: 'Stop STT',
        clearRuns: 'Clear runs',
        ttsLatency: 'TTS latency',
        ttsLatencyHint: 'Time from request dispatch to first playback frame',
        sttLatency: 'STT latency',
        sttLatencyHint: 'Time from capture start to final transcript',
        inputLevel: 'Input level',
        inputLevelHint: 'Peak {value}',
        sttProvider: 'STT provider',
        speechDetected: 'Speech detected',
        waitingInput: 'Waiting for input',
        ttsTestTitle: 'TTS test',
        ttsTestSubtitle: 'Preview the current text through any configured speech provider and compare first-audio latency.',
        testText: 'Test text',
        testProvider: 'Test {provider}',
        noRuns: 'No preview runs yet. Trigger a provider test to collect latency samples.',
        sttTestTitle: 'STT test',
        sttTestSubtitle: 'Check microphone device, live input energy, silence commit, and the final transcript path.',
        inputDevice: 'Input device',
        refreshDevices: 'Refresh',
        liveMeter: 'Live meter',
        vadStart: 'VAD start',
        vadStop: 'VAD stop',
        minSpeech: 'Min speech',
        maxCapture: 'Max capture',
        lastTranscript: 'Last transcript',
        sessionMeta: 'Session meta',
        sessionMetaValue: '{provider} | stop={reason} | trace={trace} | utterances={utterances}',
        latencyMeta: '{latency}ms | {transport}',
      },
    },
  },
};

function mergeTranslationTree(target, patch) {
  Object.entries(patch || {}).forEach(([key, value]) => {
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      if (!target[key] || typeof target[key] !== 'object' || Array.isArray(target[key])) {
        target[key] = {};
      }
      mergeTranslationTree(target[key], value);
      return;
    }
    target[key] = value;
  });
}

Object.entries(P0_TRANSLATION_PATCH).forEach(([language, patch]) => {
  if (translations[language]) {
    mergeTranslationTree(translations[language], patch);
  }
});

Object.entries(P1_TRANSLATION_PATCH).forEach(([language, patch]) => {
  if (translations[language]) {
    mergeTranslationTree(translations[language], patch);
  }
});

Object.entries(P2_TRANSLATION_PATCH).forEach(([language, patch]) => {
  if (translations[language]) {
    mergeTranslationTree(translations[language], patch);
  }
});

export function getInitialLanguage() {
  if (typeof window === 'undefined') {
    return 'zh-CN';
  }

  const stored = window.localStorage.getItem('persona_engine_language');
  if (stored && translations[stored]) {
    return stored;
  }

  const browserLanguage = String(window.navigator.language || '').toLowerCase();
  if (browserLanguage.startsWith('zh')) {
    return 'zh-CN';
  }
  return 'en';
}

function lookup(path, language) {
  const segments = path.split('.');
  const candidates = [translations[language], translations.en];

  for (const root of candidates) {
    let current = root;
    let matched = true;

    for (const segment of segments) {
      if (current && typeof current === 'object' && segment in current) {
        current = current[segment];
      } else {
        matched = false;
        break;
      }
    }

    if (matched) {
      return current;
    }
  }

  return path;
}

export function createTranslator(language = 'zh-CN') {
  return (key, fallbackOrVars = {}, maybeVars = {}) => {
    const fallback = typeof fallbackOrVars === 'string' ? fallbackOrVars : undefined;
    const vars = typeof fallbackOrVars === 'string' ? maybeVars : (fallbackOrVars || {});
    const template = String(lookup(key, language));
    const source = template === key && fallback ? fallback : template;

    return String(source).replace(/\{(\w+)\}/g, (_, name) => String(vars[name] ?? ''));
  };
}
