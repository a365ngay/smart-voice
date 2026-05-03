from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Smart-Voice API"
    app_version: str = "0.1.0"

    database_url: str = "postgresql://username:password@localhost:5432/smart_voice_db"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    rabbitmq_url: str = "amqp://username:password@localhost:5672/"
    rabbitmq_queue: str = "smart_voice_tasks"
    rabbitmq_exchange: str = "smart_voice"

    fsel_api_url: str = "https://fsel-gateway-testing-api.fsel.edu.vn"
    fsel_api_key: str | None = None
    fsel_upload_path: str = "/storage-gateway/v1.1/file/Files"

    device: Literal["auto", "cpu", "cuda"] = "auto"
    force_cpu: bool = False

    hf_token: str | None = None
    hf_home: str = "/cache/huggingface"

    vad_model: str = "snakers4/silero-vad"
    vad_source: Literal["torch_hub", "package", "huggingface"] = "torch_hub"
    vad_threshold: float = 0.5

    diarization_model: str = "pyannote/speaker-diarization-3.1"
    diarization_num_speakers: int = 0

    asr_model: str = "vinai/PhoWhisper-large"
    asr_language: str = "vi"
    asr_temperature: float = 0.0

    voicebio_model: str = "speechbrain/spkrec-ecapa-voxceleb"
    voicebio_threshold: float = 0.75

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:4200", "http://localhost:3000"]
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = Field(default_factory=lambda: ["*"])
    cors_allow_headers: list[str] = Field(default_factory=lambda: ["*"])

    max_upload_size: int = 524_288_000
    allowed_audio_formats: list[str] = Field(
        default_factory=lambda: ["wav", "mp3", "mp4", "m4a", "ogg"]
    )

    enable_performance_logging: bool = True
    perf_log_retention_days: int = 30

    ws_heartbeat_interval: int = 30
    ws_max_connections: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
