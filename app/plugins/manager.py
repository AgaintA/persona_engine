"""Plugin manager for running lightweight runtime hooks."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

from ..types.schemas import PersonaWriteDecision, RelationshipDelta, TraitDelta, TurnRequest
from .base import PersonaPlugin
from .hooks import (
    AfterResponseHookResult,
    BeforeInputAnalyzeHookResult,
    BeforePersistPersonaHookResult,
    BeforePromptComposeHookResult,
)


class PluginManager:
    """Run plugin hooks and collect debug traces."""

    def __init__(self, plugins: Iterable[PersonaPlugin] | None = None):
        self.plugins = list(plugins or [])

    def register(self, plugin: PersonaPlugin) -> None:
        self.plugins.append(plugin)

    def run_before_input_analyze(self, request: TurnRequest, profile=None) -> Tuple[TurnRequest, List[Dict[str, Any]]]:
        traces: List[Dict[str, Any]] = []
        updated_request = request

        for plugin in self.plugins:
            result = plugin.before_input_analyze(request=updated_request, profile=profile)
            result = result or BeforeInputAnalyzeHookResult()

            updates = {}
            if result.user_input is not None:
                updates["user_input"] = result.user_input
            if result.history is not None:
                updates["history"] = result.history
            if result.metadata_updates:
                merged_metadata = dict(updated_request.metadata)
                merged_metadata.update(result.metadata_updates)
                updates["metadata"] = merged_metadata
            if updates:
                updated_request = updated_request.model_copy(update=updates)

            traces.append(
                {
                    "plugin": plugin.name,
                    "hook": "before_input_analyze",
                    "applied_updates": sorted(updates.keys()),
                    "debug": result.debug,
                }
            )

        return updated_request, traces

    def run_before_prompt_compose(self, **kwargs) -> Tuple[List[str], List[Dict[str, Any]]]:
        traces: List[Dict[str, Any]] = []
        prompt_sections: List[str] = []

        for plugin in self.plugins:
            result = plugin.before_prompt_compose(**kwargs)
            result = result or BeforePromptComposeHookResult()
            prompt_sections.extend(result.prompt_sections)
            traces.append(
                {
                    "plugin": plugin.name,
                    "hook": "before_prompt_compose",
                    "section_count": len(result.prompt_sections),
                    "debug": result.debug,
                }
            )

        return prompt_sections, traces

    def run_after_response(self, response_text: str, **kwargs) -> Tuple[str, List[Dict[str, Any]]]:
        traces: List[Dict[str, Any]] = []
        updated_response = response_text

        for plugin in self.plugins:
            result = plugin.after_response(response_text=updated_response, **kwargs)
            result = result or AfterResponseHookResult()

            if result.response_text is not None:
                updated_response = result.response_text
            else:
                updated_response = f"{result.prefix}{updated_response}{result.suffix}"

            traces.append(
                {
                    "plugin": plugin.name,
                    "hook": "after_response",
                    "changed": result.response_text is not None or bool(result.prefix or result.suffix),
                    "debug": result.debug,
                }
            )

        return updated_response, traces

    def run_before_persist_persona(
        self,
        decision: PersonaWriteDecision,
        trait_delta: TraitDelta,
        relationship_delta: RelationshipDelta,
        **kwargs,
    ) -> Tuple[PersonaWriteDecision, List[Dict[str, Any]]]:
        traces: List[Dict[str, Any]] = []
        updated_decision = decision.model_copy(deep=True)
        changed = False

        for plugin in self.plugins:
            result = plugin.before_persist_persona(
                decision=updated_decision,
                trait_delta=trait_delta,
                relationship_delta=relationship_delta,
                **kwargs,
            )
            result = result or BeforePersistPersonaHookResult()

            if result.block_trait_update and updated_decision.allow_trait_update:
                updated_decision.allow_trait_update = False
                updated_decision.blocked_traits = self._non_zero_keys(trait_delta.model_dump())
                changed = True

            if result.block_relationship_update and updated_decision.allow_relationship_update:
                updated_decision.allow_relationship_update = False
                updated_decision.blocked_relationship_fields = self._non_zero_keys(relationship_delta.model_dump())
                changed = True

            if result.audit_notes:
                note_text = "; ".join(result.audit_notes)
                updated_decision.rationale = (
                    f"{updated_decision.rationale} | plugin:{plugin.name} {note_text}"
                    if updated_decision.rationale
                    else f"plugin:{plugin.name} {note_text}"
                )

            traces.append(
                {
                    "plugin": plugin.name,
                    "hook": "before_persist_persona",
                    "blocked_trait_update": result.block_trait_update,
                    "blocked_relationship_update": result.block_relationship_update,
                    "audit_notes": result.audit_notes,
                    "debug": result.debug,
                }
            )

        return updated_decision, traces

    def _non_zero_keys(self, values: Dict[str, Any]) -> List[str]:
        return [key for key, value in values.items() if isinstance(value, (int, float)) and abs(value) > 0]
