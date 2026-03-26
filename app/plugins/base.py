"""Base plugin interface for Persona Engine hooks."""

from __future__ import annotations

from .hooks import (
    AfterResponseHookResult,
    BeforeInputAnalyzeHookResult,
    BeforePersistPersonaHookResult,
    BeforePromptComposeHookResult,
)


class PersonaPlugin:
    """Minimal hook surface for extending the runtime safely."""

    name = "base_plugin"

    def before_input_analyze(self, **kwargs) -> BeforeInputAnalyzeHookResult:
        return BeforeInputAnalyzeHookResult()

    def before_prompt_compose(self, **kwargs) -> BeforePromptComposeHookResult:
        return BeforePromptComposeHookResult()

    def after_response(self, **kwargs) -> AfterResponseHookResult:
        return AfterResponseHookResult()

    def before_persist_persona(self, **kwargs) -> BeforePersistPersonaHookResult:
        return BeforePersistPersonaHookResult()
