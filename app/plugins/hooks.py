"""Plugin hook payload/result models."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ..types.schemas import ConversationMessage


class BeforeInputAnalyzeHookResult(BaseModel):
    user_input: Optional[str] = None
    history: Optional[List[ConversationMessage]] = None
    metadata_updates: Dict[str, Any] = Field(default_factory=dict)
    debug: Dict[str, Any] = Field(default_factory=dict)


class BeforePromptComposeHookResult(BaseModel):
    prompt_sections: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)


class AfterResponseHookResult(BaseModel):
    response_text: Optional[str] = None
    prefix: str = ""
    suffix: str = ""
    debug: Dict[str, Any] = Field(default_factory=dict)


class BeforePersistPersonaHookResult(BaseModel):
    block_trait_update: bool = False
    block_relationship_update: bool = False
    audit_notes: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
