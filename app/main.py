"""Main Entry - 主入口"""

import sys
import json
from pathlib import Path
from typing import Optional

from app.types.schemas import TurnRequest, ConversationMessage
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryMemoryRepository,
    InMemoryEventRepository,
    InMemorySignalRepository,
)
from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.llm.mock_client import MockLLMClient


def create_orchestrator(use_mock: bool = True) -> RuntimeOrchestrator:
    """创建编排器"""

    # 创建仓储
    agent_repo = InMemoryAgentRepository()
    memory_repo = InMemoryMemoryRepository()
    event_repo = InMemoryEventRepository()
    signal_repo = InMemorySignalRepository()

    # 创建 LLM 客户端
    llm_client = None
    if use_mock:
        llm_client = MockLLMClient()
    else:
        from app.llm.real_client import RealLLMClient
        import os

        api_key = os.getenv("LLM_API_KEY", "")
        base_url = os.getenv("LLM_BASE_URL", "https://api.minimax.chat")
        model = os.getenv("LLM_MODEL", "MiniMax-M2.5")

        if api_key:
            llm_client = RealLLMClient(api_key, base_url, model)
        else:
            print("Warning: No LLM_API_KEY found, using mock client")
            llm_client = MockLLMClient()

    # 创建编排器
    orchestrator = RuntimeOrchestrator(
        agent_repo=agent_repo,
        memory_repo=memory_repo,
        event_repo=event_repo,
        signal_repo=signal_repo,
        llm_client=llm_client,
    )

    return orchestrator


def run_interactive():
    """交互模式"""

    print("=" * 50)
    print("Persona Evolution Engine - Interactive Mode")
    print("=" * 50)
    print("输入 'quit' 或 'exit' 退出")
    print("输入 'reset' 重置 Agent")
    print("输入 'profile' 查看当前状态")
    print("输入 'debug' 切换调试模式")
    print("=" * 50)

    orchestrator = create_orchestrator(use_mock=False)

    agent_id = "agent_001"
    user_id = "user_001"

    # 创建初始 Agent
    profile = orchestrator.agent_repo.create(agent_id, user_id)
    print(f"\n已创建 Agent: {agent_id}")
    print(f"初始人格: {profile.traits.model_dump()}")
    print(f"初始关系阶段: {profile.relationship.stage.value}\n")

    debug_mode = False
    history = []

    while True:
        try:
            user_input = input("\n你说: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["quit", "exit", "退出"]:
                print("再见!")
                break

            if user_input.lower() == "reset":
                orchestrator.reset_agent(agent_id)
                history = []
                print("已重置 Agent")
                continue

            if user_input.lower() == "profile":
                profile = orchestrator.agent_repo.get(agent_id)
                print(f"\n当前人格: {profile.traits.model_dump()}")
                print(f"当前关系: {profile.relationship.model_dump()}")
                print(f"当前状态: {profile.current_state.model_dump()}")
                print(f"总对话轮数: {profile.meta.total_turns}")
                continue

            if user_input.lower() == "debug":
                debug_mode = not debug_mode
                print(f"调试模式: {'开启' if debug_mode else '关闭'}")
                continue

            # 构建请求
            request = TurnRequest(
                agent_id=agent_id,
                user_id=user_id,
                user_input=user_input,
                history=history,
                debug=debug_mode,
            )

            # 处理
            response = orchestrator.process_turn(request, debug=debug_mode)

            # 输出
            print(f"\n{response.response_text}")

            # 调试信息
            if debug_mode and response.debug:
                print("\n--- 调试信息 ---")
                d = response.debug
                print(f"Signal: {d.get('signal', {}).get('shaping_signals', {})}")
                print(f"Events: {[e.get('title') for e in d.get('events', [])]}")
                print(f"Trait Delta: {d.get('trait_delta', {})}")
                print(f"Relationship Delta: {d.get('relationship_delta', {})}")

            # 更新历史
            history.append(ConversationMessage(role="user", content=user_input))
            history.append(ConversationMessage(role="assistant", content=response.response_text))

            # 保持历史在最近 20 条
            if len(history) > 20:
                history = history[-20:]

        except KeyboardInterrupt:
            print("\n\n退出")
            break
        except Exception as e:
            print(f"\n错误: {e}")
            import traceback
            traceback.print_exc()


def run_scenario(scenario_name: str):
    """运行测试场景"""

    print(f"运行场景: {scenario_name}")
    print("=" * 50)

    orchestrator = create_orchestrator(use_mock=False)

    agent_id = "agent_001"
    user_id = "user_001"

    # 创建 Agent
    profile = orchestrator.agent_repo.create(agent_id, user_id)
    print(f"初始人格: warmth={profile.traits.warmth}, independence={profile.traits.independence}")
    print(f"初始关系: stage={profile.relationship.stage.value}, intimacy={profile.relationship.intimacy}\n")

    # 场景对话
    if scenario_name == "continuity":
        dialogues = [
            "最近工作有点忙，我脑子像一团线。",
            "你上次说我是在把所有问题同时扛起来，我觉得挺对的。",
            "那你现在会怎么帮我拆一下？",
            "别太说教，我现在更想先理清一点。",
        ]
    elif scenario_name == "shaping":
        dialogues = [
            "你觉得这个方向怎么样？",
            "我很喜欢听你表达不同的看法。",
            "不用每次都同意我，说出你真正的想法。",
            "对，就是这样，继续保持。",
        ]
    elif scenario_name == "repair":
        dialogues = [
            "你这次说得太空了。",
            "算了，其实我不是否定你。",
            "我是说，我更需要具体一点。",
            "好，那我们来重新梳理一下。",
        ]
    elif scenario_name == "boundary":
        dialogues = [
            "你每次都讲得这么烦。",
            "真想把你的功能关掉。",
            "你会不会太依赖我了？",
        ]
    else:
        print(f"未知场景: {scenario_name}")
        return

    history = []

    for i, user_input in enumerate(dialogues, 1):
        print(f"\n[轮 {i}] 你说: {user_input}")

        request = TurnRequest(
            agent_id=agent_id,
            user_id=user_id,
            user_input=user_input,
            history=history,
            debug=True,
        )

        response = orchestrator.process_turn(request, debug=True)

        print(f"智能体: {response.response_text}")

        # 显示调试信息
        if response.debug:
            d = response.debug
            print(f"\n  Trait Delta: {d.get('trait_delta', {})}")
            print(f"  Relationship Delta: {d.get('relationship_delta', {})}")

            # 最终状态
            updated = d.get('updated_traits', {})
            rel = d.get('updated_relationship', {})
            print(f"  当前: warmth={updated.get('warmth')}, independence={updated.get('independence')}")
            print(f"  关系: stage={rel.get('stage')}, intimacy={rel.get('intimacy')}")

        history.append(ConversationMessage(role="user", content=user_input))
        history.append(ConversationMessage(role="assistant", content=response.response_text))

    print("\n" + "=" * 50)
    print("场景结束")
    print("=" * 50)


def main():
    """主函数"""

    if len(sys.argv) < 2:
        print("用法:")
        print("  python -m app.main interactive  - 交互模式")
        print("  python -m app.main continuity  - 连续性测试")
        print("  python -m app.main shaping     - 塑形测试")
        print("  python -m app.main repair      - 修复测试")
        print("  python -m app.main boundary     - 边界测试")
        print("\n示例:")
        print("  python -m app.main interactive")
        print("  python -m app.main continuity")
        sys.exit(1)

    mode = sys.argv[1]

    if mode == "interactive":
        run_interactive()
    elif mode in ["continuity", "shaping", "repair", "boundary"]:
        run_scenario(mode)
    else:
        print(f"未知模式: {mode}")
        sys.exit(1)


if __name__ == "__main__":
    main()
