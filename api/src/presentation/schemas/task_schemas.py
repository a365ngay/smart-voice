from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.application.dto.task_dto import ExportTaskDTO, TaskDTO


class UploadedAudioReference(BaseModel):
    file_name: str = Field(min_length=1)
    content_type: str | None = None
    size_bytes: int = Field(ge=0)
    storage_url: str = Field(min_length=1)
    stored_file_name: str = Field(min_length=1)
    uploaded_at: datetime


class CreateTaskRequest(BaseModel):
    file_name: str | None = Field(default=None, min_length=1)
    mode: str = Field(min_length=1)
    phone: str | None = None
    duration: float | None = Field(default=None, ge=0)
    uploaded_audio: UploadedAudioReference | None = None

    @model_validator(mode="after")
    def validate_source(self) -> "CreateTaskRequest":
        if self.file_name is None and self.uploaded_audio is None:
            raise ValueError("file_name or uploaded_audio is required")
        return self


class TaskResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    file_name: str
    source_storage_url: str | None
    source_stored_file_name: str | None
    source_content_type: str | None
    mode: str
    phone: str | None
    status: str
    duration: float | None
    processing_time: float | None
    created_at: datetime
    updated_at: datetime | None

    @classmethod
    def from_dto(cls, dto: TaskDTO) -> "TaskResponse":
        return cls(
            task_id=dto.task_id,
            file_name=dto.file_name,
            source_storage_url=dto.source_storage_url,
            source_stored_file_name=dto.source_stored_file_name,
            source_content_type=dto.source_content_type,
            mode=dto.mode,
            phone=dto.phone,
            status=dto.status,
            duration=dto.duration,
            processing_time=dto.processing_time,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    limit: int | None
    offset: int


class DeleteTaskResponse(BaseModel):
    task_id: str
    deleted: bool


class ExportTaskResponse(BaseModel):
    task: TaskResponse
    export_name: str
    exported_at: datetime
    format: str
    summary: str

    @classmethod
    def from_dto(cls, dto: ExportTaskDTO) -> "ExportTaskResponse":
        return cls(
            task=TaskResponse.from_dto(dto.task),
            export_name=dto.export_name,
            exported_at=dto.exported_at,
            format=dto.format,
            summary=dto.summary,
        )
