"""Unified runtime container for orchestrator, session host, and providers."""

from __future__ import annotations

from typing import Optional

from app.config import RuntimeSettings, RUNTIME_SETTINGS
from app.evaluation.longitudinal import LongitudinalReportBuilder, LongitudinalTracker
from app.llm.mock_client import MockLLMClient
from app.llm.real_client import RealLLMClient
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
    SQLiteAgentRepository,
    SQLiteEventRepository,
    SQLiteMemoryRepository,
    SQLiteSignalRepository,
)
from app.services.runtime_orchestrator import RuntimeOrchestrator

from .audio_host import AudioHost
from .azure_speech_service import AzureSpeechService
from .azure_transcription_service import AzureTranscriptionService
from .doubao_speech_service import DoubaoSpeechService
from .doubao_transcription_service import DoubaoTranscriptionService
from .minimax_speech_service import MiniMaxSpeechService
from .provider_registry import ProviderRegistry
from .session_host import SessionHost


class RuntimeContainer:
    """Own runtime wiring so API/CLI don't manage scattered singletons."""

    def __init__(
        self,
        settings: RuntimeSettings | None = None,
        *,
        use_sqlite: Optional[bool] = None,
        use_mock_llm: Optional[bool] = None,
        provider_registry: ProviderRegistry | None = None,
        session_host: SessionHost | None = None,
    ) -> None:
        self.settings = settings or RUNTIME_SETTINGS
        self.use_sqlite = self.settings.storage.use_sqlite if use_sqlite is None else use_sqlite
        self.use_mock_llm = self.settings.llm.use_mock if use_mock_llm is None else use_mock_llm

        self.provider_registry = provider_registry or ProviderRegistry(
            azure_speech=AzureSpeechService(),
            azure_transcription=AzureTranscriptionService(),
            minimax_speech=MiniMaxSpeechService(),
            doubao_speech=DoubaoSpeechService(),
            doubao_transcription=DoubaoTranscriptionService(),
        )
        self.audio_host: AudioHost = self.provider_registry.create_audio_host()
        self.longitudinal_tracker = LongitudinalTracker(self.settings.storage.longitudinal_log_dir)
        self.longitudinal_report_builder = LongitudinalReportBuilder(self.longitudinal_tracker)

        self._orchestrator: RuntimeOrchestrator | None = None
        self._session_host: SessionHost | None = session_host

    @property
    def orchestrator(self) -> RuntimeOrchestrator:
        if self._orchestrator is None:
            agent_repo, memory_repo, event_repo, signal_repo = self._create_repositories()
            self._orchestrator = RuntimeOrchestrator(
                agent_repo=agent_repo,
                memory_repo=memory_repo,
                event_repo=event_repo,
                signal_repo=signal_repo,
                llm_client=self._create_llm_client(),
            )
        return self._orchestrator

    def get_session_host(self) -> SessionHost:
        if self._session_host is None:
            self._session_host = SessionHost(
                self.orchestrator,
                longitudinal_tracker=self.longitudinal_tracker,
            )
            try:
                self._session_host.ensure_agent("agent_001", "user_001")
            except Exception:
                pass
        return self._session_host

    def get_orchestrator(self) -> RuntimeOrchestrator:
        return self.get_session_host().orchestrator

    def build_audio_intent(self, profile, response_text: str) -> dict:
        self.audio_host.set_default_provider(self.provider_registry.resolve_default_speech_provider())
        return self.audio_host.build_speech_intent(profile, response_text)

    def provider_statuses(self) -> dict:
        return self.provider_registry.get_audio_provider_statuses()

    def build_longitudinal_report(
        self,
        agent_id: str,
        *,
        limit: int = 120,
        target_window_days: int = 7,
    ) -> dict:
        return self.longitudinal_report_builder.build_agent_report(
            agent_id,
            limit=limit,
            target_window_days=target_window_days,
        )

    def reset(self) -> None:
        self._orchestrator = None
        self._session_host = None
        self.audio_host = self.provider_registry.create_audio_host()

    def _create_llm_client(self):
        if self.use_mock_llm:
            return MockLLMClient()

        if self.settings.llm.api_key:
            return RealLLMClient(
                self.settings.llm.api_key,
                self.settings.llm.base_url,
                self.settings.llm.model,
            )

        print("Warning: No LLM_API_KEY found, using mock client")
        return MockLLMClient()

    def _create_repositories(self):
        if self.use_sqlite:
            db_path = self.settings.storage.sqlite_db_path
            print(f"Using SQLite database: {db_path}")
            return (
                SQLiteAgentRepository(db_path),
                SQLiteMemoryRepository(db_path),
                SQLiteEventRepository(db_path),
                SQLiteSignalRepository(db_path),
            )

        print("Using in-memory storage")
        return (
            InMemoryAgentRepository(),
            InMemoryMemoryRepository(),
            InMemoryEventRepository(),
            InMemorySignalRepository(),
        )
