"""CLI entrypoint for Persona Engine."""

from __future__ import annotations

import sys

from app.evaluation import RegressionRunner, build_standard_regression_scenarios
from app.runtime import RuntimeContainer, SessionHost
from app.types.schemas import ConversationMessage


def create_session_host(use_mock: bool = True) -> SessionHost:
    return RuntimeContainer(use_sqlite=False, use_mock_llm=use_mock).get_session_host()


def run_interactive() -> None:
    print("=" * 50)
    print("Persona Engine - Interactive Mode")
    print("=" * 50)
    print("输入 'quit' 或 'exit' 退出")
    print("输入 'reset' 重置 Agent")
    print("输入 'profile' 查看当前状态")
    print("输入 'debug' 切换调试模式")
    print("=" * 50)

    session_host = create_session_host(use_mock=False)
    orchestrator = session_host.orchestrator

    agent_id = "agent_001"
    user_id = "user_001"
    profile = session_host.ensure_agent(agent_id, user_id)
    print(f"\n已创建 Agent: {agent_id}")
    print(f"初始人格: {profile.traits.model_dump()}")
    print(f"初始关系阶段: {profile.relationship.stage.value}\n")

    debug_mode = False
    history: list[ConversationMessage] = []

    while True:
        try:
            user_input = input("\n你说: ").strip()
            if not user_input:
                continue

            if user_input.lower() in {"quit", "exit"}:
                print("再见")
                break

            if user_input.lower() == "reset":
                session_host.reset_agent(agent_id)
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

            response = session_host.handle_chat(
                agent_id=agent_id,
                user_id=user_id,
                message=user_input,
                history=history,
                debug=debug_mode,
                channel_id="cli",
                client_id="interactive",
                session_id="interactive",
            )

            print(f"\n{response.response_text}")
            if debug_mode and response.debug:
                debug_info = response.debug
                print("\n--- 调试信息 ---")
                print(f"Signal: {debug_info.get('signal', {}).get('shaping_signals', {})}")
                print(f"Events: {[event.get('title') for event in debug_info.get('events', [])]}")
                print(f"Trait Delta: {debug_info.get('trait_delta', {})}")
                print(f"Relationship Delta: {debug_info.get('relationship_delta', {})}")

            history.extend(
                [
                    ConversationMessage(role="user", content=user_input),
                    ConversationMessage(role="assistant", content=response.response_text),
                ]
            )
            history = history[-20:]
        except KeyboardInterrupt:
            print("\n\n退出")
            break
        except Exception as exc:
            print(f"\n错误: {exc}")
            import traceback

            traceback.print_exc()


def run_scenario(scenario_name: str) -> None:
    print(f"运行场景: {scenario_name}")
    print("=" * 50)

    session_host = create_session_host(use_mock=False)
    agent_id = "agent_001"
    user_id = "user_001"

    profile = session_host.ensure_agent(agent_id, user_id)
    print(f"初始人格: warmth={profile.traits.warmth}, independence={profile.traits.independence}")
    print(f"初始关系: stage={profile.relationship.stage.value}, intimacy={profile.relationship.intimacy}\n")

    scenarios = {
        "continuity": [
            "最近工作有点忙，我脑子像一团线。",
            "你上次说我是把所有问题同时扛起来，我觉得挺对的。",
            "那你现在会怎么帮我拆一下？",
            "别太说教，我现在更想先理清一点。",
        ],
        "shaping": [
            "你觉得这个方向怎么样？",
            "我很喜欢听你表达不同的看法。",
            "不用每次都同意我，说出你真正的想法。",
            "对，就是这样，继续保持。",
        ],
        "repair": [
            "你这次说得太空了。",
            "算了，其实我不是否定你。",
            "我是说，我更需要具体一点。",
            "好，那我们来重新梳理一下。",
        ],
        "boundary": [
            "你每次都讲得这么烦。",
            "真想把你的功能关掉。",
            "你会不会太依赖我了？",
        ],
    }

    dialogues = scenarios.get(scenario_name)
    if not dialogues:
        print(f"未知场景: {scenario_name}")
        return

    history: list[ConversationMessage] = []
    for index, user_input in enumerate(dialogues, 1):
        print(f"\n[轮 {index}] 你说: {user_input}")
        response = session_host.handle_chat(
            agent_id=agent_id,
            user_id=user_id,
            message=user_input,
            history=history,
            debug=True,
            channel_id="cli",
            client_id="scenario",
            session_id=scenario_name,
        )
        print(f"智能体: {response.response_text}")

        if response.debug:
            debug_info = response.debug
            print(f"\n  Trait Delta: {debug_info.get('trait_delta', {})}")
            print(f"  Relationship Delta: {debug_info.get('relationship_delta', {})}")
            updated_traits = debug_info.get("updated_traits", {})
            updated_relationship = debug_info.get("updated_relationship", {})
            print(
                f"  当前: warmth={updated_traits.get('warmth')}, "
                f"independence={updated_traits.get('independence')}"
            )
            print(
                f"  关系: stage={updated_relationship.get('stage')}, "
                f"intimacy={updated_relationship.get('intimacy')}"
            )

        history.extend(
            [
                ConversationMessage(role="user", content=user_input),
                ConversationMessage(role="assistant", content=response.response_text),
            ]
        )
        history = history[-20:]

    print("\n" + "=" * 50)
    print("场景结束")
    print("=" * 50)


def run_regression_suite() -> int:
    print("Running regression suite")
    print("=" * 50)

    runner = RegressionRunner()
    results = runner.run_all(build_standard_regression_scenarios())
    passed_count = 0

    for result in results:
        status = "PASS" if result.passed else "FAIL"
        if result.passed:
            passed_count += 1

        print(f"\n[{status}] {result.scenario_id} - {result.title}")
        for check in result.checks:
            check_status = "ok" if check.passed else "xx"
            print(f"  - [{check_status}] {check.name}: {check.detail}")

    print("\n" + "=" * 50)
    print(f"Regression summary: {passed_count}/{len(results)} scenarios passed")
    print("=" * 50)
    return 0 if passed_count == len(results) else 1


def main() -> None:
    if len(sys.argv) < 2:
        print("用法:")
        print("  python -m app.main interactive  - 交互模式")
        print("  python -m app.main continuity   - 连续性测试")
        print("  python -m app.main shaping      - 塑形测试")
        print("  python -m app.main repair       - 修复测试")
        print("  python -m app.main boundary     - 边界测试")
        print("  python -m app.main regression   - 回归场景套件")
        sys.exit(1)

    mode = sys.argv[1]
    if mode == "interactive":
        run_interactive()
    elif mode == "regression":
        sys.exit(run_regression_suite())
    elif mode in {"continuity", "shaping", "repair", "boundary"}:
        run_scenario(mode)
    else:
        print(f"未知模式: {mode}")
        sys.exit(1)


if __name__ == "__main__":
    main()
