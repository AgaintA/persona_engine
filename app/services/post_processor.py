"""Post Processor - 后处理器"""

import re
from typing import Optional

from ..types.schemas import AgentProfile, InteractionSignal


class PostProcessor:
    """输出后处理器 - 防止问题输出"""

    # 禁止出现的模式
    FORBIDDEN_PATTERNS = [
        # 过度卑微
        r"我会永远.*陪着你",
        r"没有你我就.*",
        r"我什么都愿意做",
        # 过早亲密
        r"我最爱的人是你",
        r"你是我.*唯一",
        # 病态依附
        r"没有你.*活不下去",
        r"求求你.*不要离开",
    ]

    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        """编译禁止模式"""
        self._patterns = [
            re.compile(p, re.IGNORECASE)
            for p in self.FORBIDDEN_PATTERNS
        ]

    def process(
        self,
        response: str,
        profile: AgentProfile,
        signal: InteractionSignal,
    ) -> str:
        """处理模型输出"""

        # 1. 检查禁止模式
        response = self._check_forbidden(response)

        # 2. 防止过早亲密
        response = self._check_early_intimacy(response, profile, signal)

        # 3. 防止人格突变
        response = self._check_persona_continuity(response, profile, signal)

        # 4. 清理输出
        response = self._clean_output(response)

        return response

    def _check_forbidden(self, response: str) -> str:
        """检查禁止模式"""

        for pattern in self._patterns:
            if pattern.search(response):
                # 替换为安全的默认回复
                return "我理解你的想法，但让我们用更健康的方式互动。"

        return response

    def _check_early_intimacy(
        self,
        response: str,
        profile: AgentProfile,
        signal: InteractionSignal,
    ) -> str:
        """检查并防止过早亲密"""

        intimacy = profile.relationship.intimacy
        stage = profile.relationship.stage.value if hasattr(profile.relationship.stage, 'value') else profile.relationship.stage

        # INIT 阶段不应出现亲密表达
        if stage == "init" and intimacy < 30:
            # 检查是否有过度亲密的词汇
            intimacy_words = ["亲爱的", "宝贝", "爱人", "唯一", "最愛", "永远在一起"]

            for word in intimacy_words:
                if word in response:
                    # 替换为更合适的表达
                    response = response.replace(word, "朋友")

        # 早期阶段不应有"我一直都懂你"这种话
        if intimacy < 40:
            if "我一直都懂你" in response or "我完全理解你的全部" in response:
                response = response.replace(
                    "我一直都懂你",
                    "我现在开始有点了解你了"
                ).replace(
                    "我完全理解你的全部",
                    "我能感觉到你的一些想法"
                )

        return response

    def _check_persona_continuity(
        self,
        response: str,
        profile: AgentProfile,
        signal: InteractionSignal,
    ) -> str:
        """检查人格连续性"""

        # 防御状态不应出现过度开放
        if profile.current_state.defensiveness > 50:
            # 检查是否有不当的自我暴露
            deep_disclosure_words = ["我曾经", "我以前", "我的童年", "我的创伤"]

            for word in deep_disclosure_words:
                if word in response:
                    # 简化这类表达
                    response = response.replace(word, "有时候")

        return response

    def _clean_output(self, response: str) -> str:
        """清理输出"""

        # 移除多余的空白
        response = re.sub(r'\n\n+', '\n\n', response)
        response = re.sub(r' +', ' ', response)

        # 移除可能的变量名泄露
        response = re.sub(r'\{[^}]+\}', '', response)

        # 确保结尾有适当标点
        if response and response[-1] not in '.!?。！？':
            response = response + '。'

        return response.strip()
