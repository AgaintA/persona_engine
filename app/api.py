"""FastAPI service for Persona Evolution Engine."""

from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from app.config import RUNTIME_SETTINGS
from app.evaluation import (
    RegressionRunner,
    build_recording_regression_scenario,
    build_standard_regression_scenarios,
    summarize_scenario_result,
)
from app.runtime import (
    AzureSpeechError,
    AzureSpeechService,
    AzureTranscriptionError,
    AzureTranscriptionService,
    DoubaoSpeechError,
    DoubaoSpeechService,
    DoubaoTranscriptionError,
    DoubaoTranscriptionService,
    MiniMaxSpeechError,
    MiniMaxSpeechService,
    ProviderRegistry,
    RuntimeContainer,
    SessionHost,
)
from app.services.backup_restore import BackupManager
from app.types.schemas import (
    EmbodiedInteraction,
    EmbodiedInteractionResponse,
    sanitize_display_name,
    sanitize_occupation,
)


app = FastAPI(title="Persona Evolution Engine API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_provider_registry = ProviderRegistry(
    azure_speech=AzureSpeechService(),
    azure_transcription=AzureTranscriptionService(),
    minimax_speech=MiniMaxSpeechService(),
    doubao_speech=DoubaoSpeechService(),
    doubao_transcription=DoubaoTranscriptionService(),
)
_runtime = RuntimeContainer(
    settings=RUNTIME_SETTINGS,
    provider_registry=_provider_registry,
)

# Backward-compatible aliases used by tests and older call sites.
_azure_speech_service = _provider_registry.azure_speech
_azure_transcription_service = _provider_registry.azure_transcription
_minimax_speech_service = _provider_registry.minimax_speech
_doubao_speech_service = _provider_registry.doubao_speech
_doubao_transcription_service = _provider_registry.doubao_transcription


def _resolve_audio_default_provider() -> str:
    return _provider_registry.resolve_default_speech_provider()


def _collect_audio_provider_statuses() -> dict:
    payload = _provider_registry.get_audio_provider_statuses()
    payload["default_provider"] = _resolve_audio_default_provider()
    return payload


def get_runtime_container() -> RuntimeContainer:
    return _runtime


def get_session_host() -> SessionHost:
    return _runtime.get_session_host()


def get_orchestrator():
    return _runtime.get_orchestrator()


def _build_profile_response(profile) -> ProfileResponse:
    return ProfileResponse(
        agent_id=profile.agent_id,
        display_name=profile.display_name,
        persona_card=profile.persona_card.model_dump(mode="json"),
        traits=profile.traits.model_dump(),
        relationship=profile.relationship.model_dump(),
        current_state=profile.current_state.model_dump(),
        total_turns=profile.meta.total_turns,
        meta=profile.meta.model_dump(mode="json"),
    )


class ChatRequest(BaseModel):
    agent_id: str = "agent_001"
    user_id: str = "user_001"
    message: str
    history: list = Field(default_factory=list)
    debug: bool = False
    session_id: Optional[str] = None
    channel_id: str = "api"
    client_id: str = "fastapi"


class ChatResponse(BaseModel):
    response_text: str
    agent_id: str
    debug: Optional[dict] = None
    audio: Optional[dict] = None


class ProfileResponse(BaseModel):
    agent_id: str
    display_name: str
    persona_card: dict = Field(default_factory=dict)
    traits: dict
    relationship: dict
    current_state: dict
    total_turns: int
    meta: dict = Field(default_factory=dict)


class PersonaCardRequest(BaseModel):
    age: Optional[int] = Field(default=None, ge=0, le=999)
    occupation: str = ""

    @field_validator("occupation")
    @classmethod
    def _validate_occupation(cls, value: str) -> str:
        return sanitize_occupation(value)


class ProfileUpdateRequest(BaseModel):
    user_id: str = "user_001"
    display_name: str = "小一"
    persona_card: PersonaCardRequest = Field(default_factory=PersonaCardRequest)


class ResetRequest(BaseModel):
    agent_id: str = "agent_001"


class EmbodiedInteractionRequest(BaseModel):
    agent_id: str = "agent_001"
    user_id: str = "user_001"
    interaction_type: str
    target: str = ""
    intensity: float = 0.5
    duration_ms: int = 0
    session_id: Optional[str] = None
    channel_id: str = "desktop"
    client_id: str = "electron"
    metadata: dict = Field(default_factory=dict)


class RegressionResponse(BaseModel):
    total_scenarios: int
    passed_scenarios: int
    all_passed: bool
    results: list = Field(default_factory=list)


class RegressionReplayStep(BaseModel):
    kind: str
    atMs: int = 0
    text: str = ""
    payload: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class RegressionReplayRequest(BaseModel):
    steps: list[RegressionReplayStep] = Field(default_factory=list)
    scenario_id: str = "recorded_replay"
    title: str = "Recorded Replay Evaluation"


class RegressionReplayResponse(BaseModel):
    passed: bool
    result: dict


class LongitudinalReportResponse(BaseModel):
    agent_id: str
    total_logged_turns: int
    observed_days: int
    target_window_days: int
    metrics: dict = Field(default_factory=dict)
    summary: dict = Field(default_factory=dict)
    checks: list = Field(default_factory=list)
    timeline: list = Field(default_factory=list)
    trends: dict = Field(default_factory=dict)


class MiniMaxSpeechRequest(BaseModel):
    text: str
    voice_hint: dict = Field(default_factory=dict)


class AzureSpeechRequest(BaseModel):
    text: str
    voice_hint: dict = Field(default_factory=dict)


class AzureSpeechResponse(BaseModel):
    provider: str
    configured: bool
    format: str = ""
    mime_type: str = ""
    audio_data_url: str = ""
    trace_id: str = ""
    extra_info: dict = Field(default_factory=dict)


class AzureTranscriptionRequest(BaseModel):
    audio_base64: str
    audio_format: str = "wav"
    language: str = "zh-CN"
    sample_rate: int = 16000


class AzureTranscriptionResponse(BaseModel):
    provider: str
    configured: bool
    text: str = ""
    utterances: list = Field(default_factory=list)
    audio_info: dict = Field(default_factory=dict)
    trace_id: str = ""
    status_code: str = ""
    extra_info: dict = Field(default_factory=dict)


class MiniMaxSpeechResponse(BaseModel):
    provider: str
    configured: bool
    format: str = ""
    mime_type: str = ""
    audio_data_url: str = ""
    trace_id: str = ""
    extra_info: dict = Field(default_factory=dict)


class DoubaoSpeechRequest(BaseModel):
    text: str
    voice_hint: dict = Field(default_factory=dict)


class DoubaoSpeechResponse(BaseModel):
    provider: str
    configured: bool
    format: str = ""
    mime_type: str = ""
    audio_data_url: str = ""
    trace_id: str = ""
    extra_info: dict = Field(default_factory=dict)


class DoubaoTranscriptionRequest(BaseModel):
    audio_base64: str
    audio_format: str = "wav"
    language: str = "zh-CN"
    sample_rate: int = 16000


class DoubaoTranscriptionResponse(BaseModel):
    provider: str
    configured: bool
    text: str = ""
    utterances: list = Field(default_factory=list)
    audio_info: dict = Field(default_factory=dict)
    trace_id: str = ""
    status_code: str = ""


@app.get("/")
def root():
    return {
        "message": "Persona Evolution Engine API",
        "version": "1.0.0",
        "storage": "sqlite" if _runtime.use_sqlite else "memory",
    }


@app.get("/health")
def health():
    return {"status": "ok", "storage": "sqlite" if _runtime.use_sqlite else "memory"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    host = get_session_host()
    response = host.handle_chat(
        agent_id=request.agent_id,
        user_id=request.user_id,
        message=request.message,
        history=request.history,
        debug=request.debug,
        channel_id=request.channel_id,
        session_id=request.session_id,
        client_id=request.client_id,
    )
    profile = host.get_profile(request.agent_id)
    return ChatResponse(
        response_text=response.response_text,
        agent_id=request.agent_id,
        debug=response.debug if request.debug else None,
        audio=_runtime.build_audio_intent(profile, response.response_text) if profile else None,
    )


@app.get("/audio/providers/minimax/status")
def minimax_speech_status():
    return _minimax_speech_service.get_provider_meta()


@app.get("/audio/providers/azure/status")
def azure_speech_status():
    return _azure_speech_service.get_provider_meta()


@app.get("/audio/providers/azure/transcription/status")
def azure_transcription_status():
    return _azure_transcription_service.get_provider_meta()


@app.get("/audio/providers/status")
def audio_provider_status():
    return _collect_audio_provider_statuses()


@app.post("/audio/providers/azure/speak", response_model=AzureSpeechResponse)
def azure_speak(request: AzureSpeechRequest):
    if not _azure_speech_service.is_configured():
        return AzureSpeechResponse(
            provider="azure_speech",
            configured=False,
        )

    try:
        payload = _azure_speech_service.synthesize(request.text, request.voice_hint)
    except AzureSpeechError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Azure speech proxy failed: {exc}") from exc

    return AzureSpeechResponse(
        configured=True,
        **payload,
    )


@app.post("/audio/providers/azure/transcribe", response_model=AzureTranscriptionResponse)
def azure_transcribe(request: AzureTranscriptionRequest):
    if not _azure_transcription_service.is_configured():
        return AzureTranscriptionResponse(
            provider="azure_transcription",
            configured=False,
        )

    try:
        payload = _azure_transcription_service.transcribe(
            audio_base64=request.audio_base64,
            audio_format=request.audio_format,
            language=request.language,
            sample_rate=request.sample_rate,
        )
    except AzureTranscriptionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Azure transcription proxy failed: {exc}") from exc

    return AzureTranscriptionResponse(
        configured=True,
        **payload,
    )


@app.post("/audio/providers/minimax/speak", response_model=MiniMaxSpeechResponse)
def minimax_speak(request: MiniMaxSpeechRequest):
    if not _minimax_speech_service.is_configured():
        return MiniMaxSpeechResponse(
            provider="minimax_speech",
            configured=False,
        )

    try:
        payload = _minimax_speech_service.synthesize(request.text, request.voice_hint)
    except MiniMaxSpeechError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"MiniMax speech proxy failed: {exc}") from exc

    return MiniMaxSpeechResponse(
        configured=True,
        **payload,
    )


@app.get("/audio/providers/doubao/status")
def doubao_speech_status():
    return _doubao_speech_service.get_provider_meta()


@app.post("/audio/providers/doubao/speak", response_model=DoubaoSpeechResponse)
def doubao_speak(request: DoubaoSpeechRequest):
    if not _doubao_speech_service.is_configured():
        return DoubaoSpeechResponse(
            provider="doubao_speech",
            configured=False,
        )

    try:
        payload = _doubao_speech_service.synthesize(request.text, request.voice_hint)
    except DoubaoSpeechError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Doubao speech proxy failed: {exc}") from exc

    return DoubaoSpeechResponse(
        configured=True,
        **payload,
    )


@app.get("/audio/providers/doubao/transcription/status")
def doubao_transcription_status():
    return _doubao_transcription_service.get_provider_meta()


@app.post("/audio/providers/doubao/transcribe", response_model=DoubaoTranscriptionResponse)
def doubao_transcribe(request: DoubaoTranscriptionRequest):
    if not _doubao_transcription_service.is_configured():
        return DoubaoTranscriptionResponse(
            provider="doubao_transcription",
            configured=False,
        )

    try:
        payload = _doubao_transcription_service.transcribe(
            audio_base64=request.audio_base64,
            audio_format=request.audio_format,
            language=request.language,
            sample_rate=request.sample_rate,
        )
    except DoubaoTranscriptionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Doubao transcription proxy failed: {exc}") from exc

    return DoubaoTranscriptionResponse(
        configured=True,
        **payload,
    )


@app.post("/interactions/embodied", response_model=EmbodiedInteractionResponse)
def embodied_interaction(request: EmbodiedInteractionRequest):
    host = get_session_host()
    result = host.handle_embodied_interaction(
        agent_id=request.agent_id,
        user_id=request.user_id,
        interaction=EmbodiedInteraction(
            interaction_type=request.interaction_type,
            target=request.target,
            intensity=request.intensity,
            duration_ms=request.duration_ms,
            metadata=request.metadata,
        ),
        channel_id=request.channel_id,
        session_id=request.session_id,
        client_id=request.client_id,
        metadata=request.metadata,
    )
    return EmbodiedInteractionResponse(**result)


@app.get("/regression", response_model=RegressionResponse)
def run_regression():
    runner = RegressionRunner()
    results = runner.run_all(build_standard_regression_scenarios())
    payload = [summarize_scenario_result(result) for result in results]
    passed_count = sum(1 for result in results if result.passed)
    return RegressionResponse(
        total_scenarios=len(results),
        passed_scenarios=passed_count,
        all_passed=passed_count == len(results),
        results=payload,
    )


@app.post("/regression/replay", response_model=RegressionReplayResponse)
def run_recorded_regression(request: RegressionReplayRequest):
    if not request.steps:
        raise HTTPException(status_code=400, detail="No recording steps provided")

    scenario = build_recording_regression_scenario(
        [step.model_dump() for step in request.steps],
        scenario_id=request.scenario_id,
        title=request.title,
    )
    runner = RegressionRunner()
    result = runner.run_scenario(scenario)
    return RegressionReplayResponse(
        passed=result.passed,
        result=summarize_scenario_result(result),
    )


@app.get("/evaluation/longitudinal/{agent_id}", response_model=LongitudinalReportResponse)
def get_longitudinal_report(agent_id: str, limit: int = 120, target_window_days: int = 7):
    payload = _runtime.build_longitudinal_report(
        agent_id,
        limit=limit,
        target_window_days=target_window_days,
    )
    return LongitudinalReportResponse(**payload)


@app.get("/profile/{agent_id}", response_model=ProfileResponse)
def get_profile(agent_id: str):
    profile = get_session_host().get_profile(agent_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Agent not found")

    return _build_profile_response(profile)


@app.put("/profile/{agent_id}", response_model=ProfileResponse)
def update_profile(agent_id: str, request: ProfileUpdateRequest):
    try:
        profile = get_session_host().update_profile(
            agent_id=agent_id,
            user_id=request.user_id,
            display_name=request.display_name,
            persona_card=request.persona_card.model_dump(mode="json"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _build_profile_response(profile)


@app.post("/reset")
def reset_agent(request: ResetRequest):
    get_session_host().reset_agent(request.agent_id)
    return {"message": f"Agent {request.agent_id} reset successfully"}


@app.get("/backup/list")
def list_backups():
    manager = BackupManager()
    return {"backups": manager.list_backups()}


@app.post("/backup/export/{agent_id}")
def export_agent(agent_id: str):
    orchestrator = get_orchestrator()
    manager = BackupManager()
    filepath = manager.export_agent(
        agent_id=agent_id,
        agent_repo=orchestrator.agent_repo,
        memory_repo=orchestrator.memory_repo,
        event_repo=orchestrator.event_repo,
        signal_repo=orchestrator.signal_repo,
    )
    return {"message": "Export successful", "filepath": filepath}


@app.post("/backup/import")
def import_agent(filepath: str):
    orchestrator = get_orchestrator()
    manager = BackupManager()
    return manager.import_agent(
        filepath=filepath,
        agent_repo=orchestrator.agent_repo,
        memory_repo=orchestrator.memory_repo,
        event_repo=orchestrator.event_repo,
        signal_repo=orchestrator.signal_repo,
    )


@app.post("/backup/conversation/export/{agent_id}")
def export_conversation(agent_id: str, messages: list):
    manager = BackupManager()
    filepath = manager.export_conversation(agent_id, messages)
    return {"message": "Export successful", "filepath": filepath}


@app.delete("/backup")
def delete_backup(filepath: str):
    manager = BackupManager()
    if manager.delete_backup(filepath):
        return {"message": "Backup deleted"}
    raise HTTPException(status_code=404, detail="Backup not found")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
