"""Lightweight plugin hook system for Persona Engine."""

from .base import PersonaPlugin
from .hooks import (
    AfterResponseHookResult,
    BeforeInputAnalyzeHookResult,
    BeforePersistPersonaHookResult,
    BeforePromptComposeHookResult,
)
from .manager import PluginManager

__all__ = [
    "AfterResponseHookResult",
    "BeforeInputAnalyzeHookResult",
    "BeforePersistPersonaHookResult",
    "BeforePromptComposeHookResult",
    "PersonaPlugin",
    "PluginManager",
]
