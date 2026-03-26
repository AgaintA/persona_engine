"""Application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

APP_DIR = PROJECT_ROOT / "app"

PROMPTS_DIR = APP_DIR / "prompts"
SYSTEM_CORE_PATH = PROMPTS_DIR / "system_core.txt"
SAFETY_RULES_PATH = PROMPTS_DIR / "safety_rules.txt"
OUTPUT_CONTRACT_PATH = PROMPTS_DIR / "output_contract.txt"

FIXTURES_DIR = APP_DIR / "fixtures"
DEFAULT_PROFILE_PATH = FIXTURES_DIR / "default_agent_profile.json"


def _env_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default).lower()).lower() == "true"


def _env_bool_or_default(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.lower() == "true"


@dataclass(frozen=True)
class LLMSettings:
    api_key: str
    base_url: str
    model: str
    use_mock: bool


@dataclass(frozen=True)
class StorageSettings:
    use_sqlite: bool
    sqlite_db_path: str
    longitudinal_log_dir: str


@dataclass(frozen=True)
class AzureSpeechSettings:
    key: str
    region: str
    voice_name: str
    audio_format: str


@dataclass(frozen=True)
class MiniMaxSpeechSettings:
    api_key: str
    base_url: str
    model: str
    voice_id: str
    audio_format: str
    subtitle_enable: bool


@dataclass(frozen=True)
class DoubaoSpeechSettings:
    app_id: str
    api_key: str
    token: str
    base_url: str
    cluster: str
    voice_id: str
    audio_format: str
    uid: str
    stream_enable: bool
    resource_id: str
    stream_model: str
    enable_subtitle: bool


@dataclass(frozen=True)
class DoubaoTranscriptionSettings:
    app_id: str
    token: str
    base_url: str
    resource_id: str
    model_name: str
    uid: str


@dataclass(frozen=True)
class RuntimeSettings:
    llm: LLMSettings
    storage: StorageSettings
    azure_speech: AzureSpeechSettings
    minimax_speech: MiniMaxSpeechSettings
    doubao_speech: DoubaoSpeechSettings
    doubao_transcription: DoubaoTranscriptionSettings
    debug_mode: bool


def build_runtime_settings() -> RuntimeSettings:
    llm_api_key = os.getenv("LLM_API_KEY", "")
    llm_base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_model = os.getenv("LLM_MODEL", "MiniMax-M2.5-highspeed")
    use_mock_llm = _env_bool_or_default("USE_MOCK_LLM", not bool(llm_api_key))

    doubao_speech_app_id = os.getenv("DOUBAO_SPEECH_APP_ID", "")
    doubao_speech_token = os.getenv("DOUBAO_SPEECH_TOKEN", "")
    doubao_speech_uid = os.getenv("DOUBAO_SPEECH_UID", "persona_engine")

    return RuntimeSettings(
        llm=LLMSettings(
            api_key=llm_api_key,
            base_url=llm_base_url,
            model=llm_model,
            use_mock=use_mock_llm,
        ),
        storage=StorageSettings(
            use_sqlite=_env_bool("USE_SQLITE", False),
            sqlite_db_path=os.getenv("SQLITE_DB_PATH", "data/persona.db"),
            longitudinal_log_dir=os.getenv("LONGITUDINAL_LOG_DIR", "data/longitudinal"),
        ),
        azure_speech=AzureSpeechSettings(
            key=os.getenv("AZURE_SPEECH_KEY", ""),
            region=os.getenv("AZURE_SPEECH_REGION", ""),
            voice_name=os.getenv("AZURE_SPEECH_VOICE_NAME", "zh-CN-XiaoxiaoMultilingualNeural"),
            audio_format=os.getenv("AZURE_SPEECH_FORMAT", "mp3"),
        ),
        minimax_speech=MiniMaxSpeechSettings(
            api_key=os.getenv(
                "MINIMAX_SPEECH_API_KEY",
                llm_api_key if "minimax" in llm_base_url.lower() else "",
            ),
            base_url=os.getenv("MINIMAX_SPEECH_BASE_URL", "https://api.minimaxi.com/v1"),
            model=os.getenv("MINIMAX_SPEECH_MODEL", "speech-2.8-hd"),
            voice_id=os.getenv("MINIMAX_SPEECH_VOICE_ID", "male-qn-qingse"),
            audio_format=os.getenv("MINIMAX_SPEECH_FORMAT", "mp3"),
            subtitle_enable=_env_bool("MINIMAX_SPEECH_SUBTITLE_ENABLE", True),
        ),
        doubao_speech=DoubaoSpeechSettings(
            app_id=doubao_speech_app_id,
            api_key=os.getenv("DOUBAO_SPEECH_API_KEY", ""),
            token=doubao_speech_token,
            base_url=os.getenv("DOUBAO_SPEECH_BASE_URL", "https://openspeech.bytedance.com"),
            cluster=os.getenv("DOUBAO_SPEECH_CLUSTER", "volcano_tts"),
            voice_id=os.getenv("DOUBAO_SPEECH_VOICE_ID", "BV001_streaming"),
            audio_format=os.getenv("DOUBAO_SPEECH_FORMAT", "mp3"),
            uid=doubao_speech_uid,
            stream_enable=_env_bool("DOUBAO_SPEECH_STREAM_ENABLE", True),
            resource_id=os.getenv("DOUBAO_SPEECH_RESOURCE_ID", "volc.service_type.10029"),
            stream_model=os.getenv("DOUBAO_SPEECH_STREAM_MODEL", "seed-tts-1.1"),
            enable_subtitle=_env_bool("DOUBAO_SPEECH_ENABLE_SUBTITLE", True),
        ),
        doubao_transcription=DoubaoTranscriptionSettings(
            app_id=os.getenv("DOUBAO_TRANSCRIPTION_APP_ID", doubao_speech_app_id),
            token=os.getenv("DOUBAO_TRANSCRIPTION_TOKEN", doubao_speech_token),
            base_url=os.getenv("DOUBAO_TRANSCRIPTION_BASE_URL", "https://openspeech.bytedance.com"),
            resource_id=os.getenv("DOUBAO_TRANSCRIPTION_RESOURCE_ID", "volc.bigasr.auc_turbo"),
            model_name=os.getenv("DOUBAO_TRANSCRIPTION_MODEL_NAME", "bigmodel"),
            uid=os.getenv("DOUBAO_TRANSCRIPTION_UID", doubao_speech_uid),
        ),
        debug_mode=_env_bool("DEBUG_MODE", True),
    )


RUNTIME_SETTINGS = build_runtime_settings()

LLM_API_KEY = RUNTIME_SETTINGS.llm.api_key
LLM_BASE_URL = RUNTIME_SETTINGS.llm.base_url
LLM_MODEL = RUNTIME_SETTINGS.llm.model
USE_MOCK_LLM = RUNTIME_SETTINGS.llm.use_mock

AZURE_SPEECH_KEY = RUNTIME_SETTINGS.azure_speech.key
AZURE_SPEECH_REGION = RUNTIME_SETTINGS.azure_speech.region
AZURE_SPEECH_VOICE_NAME = RUNTIME_SETTINGS.azure_speech.voice_name
AZURE_SPEECH_FORMAT = RUNTIME_SETTINGS.azure_speech.audio_format

MINIMAX_SPEECH_API_KEY = RUNTIME_SETTINGS.minimax_speech.api_key
MINIMAX_SPEECH_BASE_URL = RUNTIME_SETTINGS.minimax_speech.base_url
MINIMAX_SPEECH_MODEL = RUNTIME_SETTINGS.minimax_speech.model
MINIMAX_SPEECH_VOICE_ID = RUNTIME_SETTINGS.minimax_speech.voice_id
MINIMAX_SPEECH_FORMAT = RUNTIME_SETTINGS.minimax_speech.audio_format
MINIMAX_SPEECH_SUBTITLE_ENABLE = RUNTIME_SETTINGS.minimax_speech.subtitle_enable

DOUBAO_SPEECH_APP_ID = RUNTIME_SETTINGS.doubao_speech.app_id
DOUBAO_SPEECH_API_KEY = RUNTIME_SETTINGS.doubao_speech.api_key
DOUBAO_SPEECH_TOKEN = RUNTIME_SETTINGS.doubao_speech.token
DOUBAO_SPEECH_BASE_URL = RUNTIME_SETTINGS.doubao_speech.base_url
DOUBAO_SPEECH_CLUSTER = RUNTIME_SETTINGS.doubao_speech.cluster
DOUBAO_SPEECH_VOICE_ID = RUNTIME_SETTINGS.doubao_speech.voice_id
DOUBAO_SPEECH_FORMAT = RUNTIME_SETTINGS.doubao_speech.audio_format
DOUBAO_SPEECH_UID = RUNTIME_SETTINGS.doubao_speech.uid
DOUBAO_SPEECH_STREAM_ENABLE = RUNTIME_SETTINGS.doubao_speech.stream_enable
DOUBAO_SPEECH_RESOURCE_ID = RUNTIME_SETTINGS.doubao_speech.resource_id
DOUBAO_SPEECH_STREAM_MODEL = RUNTIME_SETTINGS.doubao_speech.stream_model
DOUBAO_SPEECH_ENABLE_SUBTITLE = RUNTIME_SETTINGS.doubao_speech.enable_subtitle

DOUBAO_TRANSCRIPTION_APP_ID = RUNTIME_SETTINGS.doubao_transcription.app_id
DOUBAO_TRANSCRIPTION_TOKEN = RUNTIME_SETTINGS.doubao_transcription.token
DOUBAO_TRANSCRIPTION_BASE_URL = RUNTIME_SETTINGS.doubao_transcription.base_url
DOUBAO_TRANSCRIPTION_RESOURCE_ID = RUNTIME_SETTINGS.doubao_transcription.resource_id
DOUBAO_TRANSCRIPTION_MODEL_NAME = RUNTIME_SETTINGS.doubao_transcription.model_name
DOUBAO_TRANSCRIPTION_UID = RUNTIME_SETTINGS.doubao_transcription.uid

DEBUG_MODE = RUNTIME_SETTINGS.debug_mode
USE_SQLITE = RUNTIME_SETTINGS.storage.use_sqlite
SQLITE_DB_PATH = RUNTIME_SETTINGS.storage.sqlite_db_path
LONGITUDINAL_LOG_DIR = RUNTIME_SETTINGS.storage.longitudinal_log_dir

EVOLUTION_ALPHA = 0.05
EVOLUTION_BETA = 0.12
EVOLUTION_GAMMA = 0.02
EVOLUTION_DELTA = 0.03

MEMORY_SALIENCE_THRESHOLD = 0.72
MEMORY_REPEATED_PATTERN_COUNT = 3
MEMORY_MAX_INJECTION = 6
