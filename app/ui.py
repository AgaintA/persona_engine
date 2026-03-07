"""Streamlit UI - 前端界面"""

import os
import streamlit as st
import requests
from typing import Optional, Dict, List

# API 配置
API_BASE = os.getenv("API_BASE", "http://localhost:8000")


def call_api(endpoint: str, method: str = "GET", data: Optional[dict] = None):
    """调用 API"""
    url = f"{API_BASE}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url)
        else:
            response = requests.post(url, json=data)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"API 错误: {e}")
        return None


def main():
    """主界面"""
    st.set_page_config(
        page_title="Persona Evolution Engine",
        page_icon="🎭",
        layout="wide"
    )

    st.title("🎭 Persona Evolution Engine")
    st.markdown("**人格演化引擎** - 与 AI 对话，让它逐渐形成独特的人格")

    # 侧边栏 - 设置
    with st.sidebar:
        st.header("设置")

        agent_id = st.text_input("Agent ID", value="agent_001")
        user_id = st.text_input("User ID", value="user_001")

        st.divider()

        if st.button("重置 Agent"):
            result = call_api("/reset", method="POST", data={"agent_id": agent_id})
            if result:
                st.success("Agent 已重置!")
                st.rerun()

        st.divider()

        # 备份功能
        st.header("备份与导出")
        if st.button("导出 Agent"):
            result = call_api(f"/backup/export/{agent_id}", method="POST")
            if result:
                st.success(f"导出成功: {result.get('filepath')}")

        backups = call_api("/backup/list")
        if backups and backups.get("backups"):
            st.write("**最近的备份:**")
            for backup in backups["backups"][:3]:
                st.caption(f"{backup['filename']}")

    # 创建标签页
    tab1, tab2, tab3 = st.tabs(["💬 对话", "📊 人格分析", "📈 趋势"])

    # 获取当前档案
    profile = call_api(f"/profile/{agent_id}")

    if not profile:
        st.error("无法获取 Agent 档案，请确保 API 服务正在运行")
        return

    # 特质标签
    trait_labels = {
        "warmth": "温暖",
        "initiative": "主动性",
        "humor": "幽默",
        "trust": "信任",
        "independence": "独立性",
        "boundary": "边界",
        "stability": "稳定性",
        "expressiveness": "表达力",
        "reflectiveness": "反思性",
        "depth_preference": "深度偏好"
    }

    # Tab 1: 对话
    with tab1:
        col1, col2 = st.columns([2, 1])

        with col1:
            # 对话历史
            if "messages" not in st.session_state:
                st.session_state.messages = []

            # 显示历史消息
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])

            # 输入框
            if prompt := st.chat_input("说点什么..."):
                # 添加用户消息
                st.session_state.messages.append({"role": "user", "content": prompt})
                with st.chat_message("user"):
                    st.write(prompt)

                # 调用 API
                with st.chat_message("assistant"):
                    with st.spinner("思考中..."):
                        result = call_api("/chat", method="POST", data={
                            "agent_id": agent_id,
                            "user_id": user_id,
                            "message": prompt,
                            "history": [],
                            "debug": False
                        })

                        if result:
                            response_text = result.get("response_text", "")
                            st.write(response_text)
                            st.session_state.messages.append({"role": "assistant", "content": response_text})

        with col2:
            st.subheader("📋 快速状态")
            traits = profile.get("traits", {})

            # 显示主要特质
            main_traits = ["warmth", "trust", "independence", "humor"]
            for trait in main_traits:
                value = traits.get(trait, 0)
                label = trait_labels.get(trait, trait)
                st.progress(value / 100, text=f"{label}: {value}")

            rel = profile.get("relationship", {})
            st.write(f"**阶段:** {rel.get('stage', 'N/A')}")
            st.write(f"**对话轮数:** {profile.get('total_turns', 0)}")

    # Tab 2: 人格分析
    with tab2:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🎯 人格特征")

            traits = profile.get("traits", {})

            # 使用 Streamlit 的 progress bar 展示
            sorted_traits = sorted(traits.items(), key=lambda x: x[1], reverse=True)
            for trait, value in sorted_traits:
                label = trait_labels.get(trait, trait)
                st.progress(value / 100, text=f"{label}: {value}")

        with col2:
            st.subheader("💞 关系状态")

            rel = profile.get("relationship", {})

            # 关系变量
            rel_vars = {
                "intimacy": "亲密",
                "safety": "安全",
                "repair_capacity": "修复能力",
                "mutuality": "双向关系",
                "shared_worldness": "共同世界",
                "ritual_density": "仪式感",
            }

            for key, label in rel_vars.items():
                value = rel.get(key, 0)
                st.progress(value / 100, text=f"{label}: {value}")

            st.write(f"**关系阶段:** {rel.get('stage', 'N/A')}")

        # 当前状态
        st.divider()
        col1, col2, col3 = st.columns(3)

        with col1:
            state = profile.get("current_state", {})
            st.write("**当前状态:**")
            st.write(f"😄 心情: {state.get('mood', 'N/A')}")
            st.write(f"⚡ 能量: {state.get('energy', 0)}")

        with col2:
            st.write("**互动状态:**")
            st.write(f"🤝 亲近度: {state.get('closeness', 0)}")
            st.write(f"🛡️ 防御性: {state.get('defensiveness', 0)}")

        with col3:
            st.write("**互动模式:**")
            st.write(f"🎯 焦点: {state.get('focus_mode', 'N/A')}")
            st.write(f"🎭 玩心: {state.get('play_mode', 0)}")

    # Tab 3: 趋势
    with tab3:
        st.subheader("📈 演化趋势")

        traits = profile.get("traits", {})
        total_turns = profile.get("total_turns", 0)

        if total_turns > 0:
            col1, col2 = st.columns(2)

            with col1:
                st.write("**人格特征变化**")

                # 显示当前值与初始值对比
                initial_traits = {
                    "warmth": 70, "initiative": 55, "humor": 35, "trust": 60,
                    "independence": 58, "boundary": 52, "stability": 68,
                    "expressiveness": 60, "reflectiveness": 58, "depth_preference": 65
                }

                changes = []
                for trait, value in traits.items():
                    initial = initial_traits.get(trait, 50)
                    change = value - initial
                    changes.append({
                        "特质": trait_labels.get(trait, trait),
                        "初始": initial,
                        "当前": value,
                        "变化": change
                    })

                # 表格展示
                for c in changes:
                    change_val = c["变化"]
                    sign = "+" if change_val > 0 else ""
                    st.write(f"**{c['特质']}**: {c['初始']} → {c['当前']} ({sign}{change_val})")

            with col2:
                st.write("**关系发展**")

                rel = profile.get("relationship", {})
                rel_vars = {
                    "intimacy": "亲密",
                    "safety": "安全",
                    "repair_capacity": "修复能力",
                    "shared_worldness": "共同世界",
                }

                for key, label in rel_vars.items():
                    value = rel.get(key, 0)
                    st.progress(value / 100, text=f"{label}: {value}")

            # 演化进度条
            st.divider()
            st.write("**整体演化进度**")

            # 计算平均变化
            total_change = sum(abs(c["变化"]) for c in changes) / len(changes)
            progress = min(total_change / 20, 1.0)  # 20% 变化算满

            st.progress(progress)
            st.caption(f"人格演化程度: {int(progress * 100)}% | 对话轮数: {total_turns}")

        else:
            st.info("开始对话后可以看到演化趋势")

            # 展示示例
            st.write("**示例 - 对话后的趋势**")
            st.write("温暖: 70 → 75 (+5)")
            st.write("信任: 60 → 68 (+8)")
            st.write("独立性: 58 → 52 (-6)")

    # 底部 - API 状态
    st.divider()
    st.caption(f"API: {API_BASE} | 健康状态: OK | 版本: 1.0.0")


if __name__ == "__main__":
    main()
