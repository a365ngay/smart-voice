# Smart-Voice Project Memory

Last updated: 2026-05-03

## Project Summary

Smart-Voice is an audio processing system for uploaded audio/video recordings. It will split speakers, cut valid speech segments, calculate SNR, generate transcripts, create voiceprints, and support 1:1 verification plus 1:N identification.

## Architecture Decision

Use the Clean Architecture structure from the first section of `IMPLEMENTATION_PLAN.md`:

- `api/src/domain`: framework-independent entities, value objects, repository interfaces, service interfaces.
- `api/src/application`: use cases, DTOs, application interfaces.
- `api/src/infrastructure`: database, external services, AI adapters, WebSocket adapters.
- `api/src/presentation`: FastAPI routers, schemas, dependencies, middleware.

The later `api/app/...` structure in the plan is treated as older/reference material. New work should continue with `api/src/...`.

## Completed Work

### 2026-04-30 - Phase 1.1 Python API Foundation

- Created API Clean Architecture folders under `api/src`.
- Added `api/pyproject.toml` with FastAPI, SQLAlchemy, Alembic, Pydantic Settings, and test tooling.
- Added `api/.env.example` with DB, RabbitMQ, FSEL, GPU/CPU, AI model, CORS, upload, performance, and WebSocket config.
- Added FastAPI app factory in `api/src/main.py`.
- Added API v1 router composition in `api/src/presentation/api/api.py`.
- Added health endpoint at `GET /api/v1/health`.
- Added placeholder routers for planned endpoints:
  - `POST /api/v1/audio/upload`
  - `POST /api/v1/tasks`
  - `GET /api/v1/tasks`
  - `GET /api/v1/tasks/{task_id}`
  - `DELETE /api/v1/tasks/{task_id}`
  - `GET /api/v1/tasks/{task_id}/export`
  - `POST /api/v1/voiceprints/enroll`
  - `POST /api/v1/voiceprints/verify`
  - `POST /api/v1/voiceprints/identify`
  - `GET /api/v1/voiceprints`
  - `GET /api/v1/voiceprints/{voiceprint_id}`
  - `DELETE /api/v1/voiceprints/{voiceprint_id}`
  - `GET /api/v1/performance/stats`
  - `GET /api/v1/performance/logs`
  - `GET /api/v1/performance/summary`
  - `GET /api/v1/performance/charts`
  - `WS /api/v1/ws/tasks/{task_id}`
- Added settings loader in `api/src/infrastructure/config/settings.py`.
- Added SQLAlchemy base/session factory in `api/src/infrastructure/persistence/session.py`.
- Added Alembic skeleton in `api/alembic`.
- Added GPU/CPU detector in `api/src/infrastructure/ai/device.py`.
- Added lightweight FSEL upload endpoint builder and RabbitMQ URL parser.
- Added smoke tests for health/registered routes and device selection.

### 2026-04-30 - Phase 2.1 Feature 1: Task Entity

- Added `TaskStatus` value object in `api/src/domain/value_objects/task_status.py`.
- Added `ProcessingMode` value object in `api/src/domain/value_objects/processing_mode.py`.
- Added `Task` domain entity in `api/src/domain/entities/task.py`.
- Added business methods:
  - `is_pending()`
  - `is_processing()`
  - `is_done()`
  - `is_failed()`
  - `can_start_processing()`
  - `can_export()`
  - `can_delete()`
  - `mark_processing()`
  - `mark_done_samples()`
  - `mark_done_no_samples()`
  - `mark_done_temp()`
  - `mark_failed()`
- Added validation for required `task_id`, required `file_name`, non-negative `duration`, and non-negative `processing_time`.
- Added unit tests in `api/tests/unit/domain/test_task_entity.py`.

### 2026-04-30 - Environment Connectivity Check

- Loaded `api/.env` successfully through `Settings`.
- PostgreSQL connection works with `SELECT 1`.
- RabbitMQ connection works: authenticated and opened a channel.
- HuggingFace token works: `whoami` succeeds.
- HuggingFace metadata access works for:
  - `pyannote/speaker-diarization-3.1`
  - `vinai/PhoWhisper-large`
  - `speechbrain/spkrec-ecapa-voxceleb`
- HuggingFace metadata access failed for `snakers4/silero-vad` with `RepositoryNotFoundError`.
  - This is expected because official Silero VAD is loaded through GitHub/Torch Hub or the `silero-vad` Python package, not as a HuggingFace model.
  - Torch Hub metadata check succeeds: `torch.hub.list("snakers4/silero-vad")` includes `silero_vad`.
  - Keep `VAD_MODEL=snakers4/silero-vad` and use `VAD_SOURCE=torch_hub`.
- Added missing runtime dependencies to `api/pyproject.toml`:
  - `pika>=1.3.2`
  - `huggingface-hub>=0.20.0`

### 2026-04-30 - Phase 2.1 Feature 2: User Entity

- Added `User` domain entity in `api/src/domain/entities/user.py`.
- Added `normalize_phone()` and `normalize_full_name()` domain helpers.
- Added business methods:
  - `display_name()`
  - `matches_phone()`
  - `change_phone()`
  - `update_full_name()`
  - `deactivate()`
  - `activate()`
- Added validation for required `user_id`, required/valid phone, and phone digit length.
- Added unit tests in `api/tests/unit/domain/test_user_entity.py`.

### 2026-04-30 - Phase 2.1 Feature 3: Voiceprint Entity

- Added `VoiceprintStatus` value object in `api/src/domain/value_objects/voiceprint_status.py`.
- Added `Voiceprint` domain entity in `api/src/domain/entities/voiceprint.py`.
- Added domain helpers:
  - `normalize_embedding()`
  - `normalize_segment_ids()`
  - `normalize_optional_text()`
- Added business methods:
  - `is_pending()`
  - `is_enrolled()`
  - `is_failed()`
  - `is_disabled()`
  - `has_embedding()`
  - `embedding_dimension()`
  - `can_verify()`
  - `can_identify()`
  - `model_identity()`
  - `belongs_to_user()`
  - `matches_phone()`
  - `was_created_from_segment()`
  - `mark_enrolled()`
  - `mark_failed()`
  - `disable()`
  - `reactivate()`
- Added validation for required `voiceprint_id`, required `user_id`, valid phone, finite non-empty embeddings, unique source segment IDs, enrolled status consistency, and failed status consistency.
- Added unit tests in `api/tests/unit/domain/test_voiceprint_entity.py`.

### 2026-04-30 - Phase 2.1 Feature 4: Segment Entity and AudioQuality

- Added `AudioQuality` value object in `api/src/domain/value_objects/audio_quality.py`.
- Added `Segment` domain entity in `api/src/domain/entities/segment.py`.
- Added domain constants:
  - `MIN_VALID_SNR_DB = 10.0`
  - `MIN_SAMPLE_DURATION_SECONDS = 1.5`
  - `MAX_SAMPLE_DURATION_SECONDS = 15.0`
  - `SUPPORTED_LANGUAGES = {"vi", "en"}`
- Added `AudioQuality` business methods:
  - `unknown()`
  - `has_snr()`
  - `meets_snr_threshold()`
  - `distance_from_threshold()`
- Added `Segment` business methods:
  - `snr`
  - `has_transcript()`
  - `has_audio()`
  - `has_snr()`
  - `meets_duration_requirement()`
  - `meets_quality_requirement()`
  - `is_sample_eligible()`
  - `sample_ineligibility_reasons()`
  - `mark_valid()`
  - `mark_invalid()`
  - `update_transcript()`
  - `update_audio_quality()`
- Added validation for required segment IDs/task IDs/speaker labels/audio paths, finite positive duration, supported languages, finite SNR values, and voice sampling eligibility rules.
- Added unit tests in:
  - `api/tests/unit/domain/test_audio_quality.py`
  - `api/tests/unit/domain/test_segment_entity.py`

### 2026-04-30 - Phase 2.1 Feature 5: PerformanceLog Entity

- Added `PerformanceLog` domain entity in `api/src/domain/entities/performance_log.py`.
- Added `ProcessingDevice` enum with supported values:
  - `cpu`
  - `cuda`
- Added validation helpers for required text, optional text, non-negative finite floats, percentages, and non-negative integers.
- Added performance fields based on the plan:
  - `audio_duration`
  - `upload_time`
  - `vad_time`
  - `diarization_time`
  - `snr_time`
  - `asr_time`
  - `voicebio_time`
  - `total_time`
  - `throughput`
  - `device`
  - `gpu_memory_mb`
  - `cpu_usage_percent`
  - `model_name`
- Added business methods:
  - `uses_gpu()`
  - `has_gpu_metrics()`
  - `has_cpu_metrics()`
  - `module_timings()`
  - `pipeline_timings()`
  - `module_processing_time()`
  - `measured_pipeline_time()`
  - `effective_total_time()`
  - `calculate_throughput()`
  - `effective_throughput()`
  - `is_complete()`
  - `slowest_module()`
  - `recalculate_totals()`
- Added unit tests in `api/tests/unit/domain/test_performance_log_entity.py`.

### 2026-05-01 - Phase 2.2: Repository Interfaces

- Added `TaskLogLevel` value object in `api/src/domain/value_objects/task_log_level.py`.
- Added minimal `TaskLog` domain entity in `api/src/domain/entities/task_log.py`.
- Added `TaskLog` business methods:
  - `is_error()`
  - `is_warning()`
  - `is_info()`
  - `has_progress()`
  - `progress_percent()`
- Added validation for required task log fields, log level, and progress range `0-100`.
- Added repository interfaces under `api/src/domain/repositories`:
  - `TaskRepository`
  - `UserRepository`
  - `VoiceprintRepository`
  - `SegmentRepository`
  - `PerformanceLogRepository`
  - `TaskLogRepository`
- Repository interfaces are async ABC contracts only. Implementations still belong in infrastructure.
- Added tests in:
  - `api/tests/unit/domain/test_task_log_entity.py`
  - `api/tests/unit/domain/test_repository_interfaces.py`

### 2026-05-01 - Phase 3.1 Feature 1: TaskModel

- Added SQLAlchemy `TaskModel` in `api/src/infrastructure/persistence/models/task_model.py`.
- Exported `TaskModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `task_id`
  - `file_name`
  - `mode`
  - `phone`
  - `status`
  - `duration`
  - `processing_time`
  - `created_at`
  - `updated_at`
- Stored `TaskStatus` and `ProcessingMode` as strings to keep the database model simple and avoid PostgreSQL enum coupling at this stage.
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Added `_ensure_timezone()` so DB-returned naive datetimes, especially from SQLite tests, are treated as UTC when converting to the domain entity.
- Added unit tests in `api/tests/unit/infrastructure/test_task_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.1 Feature 2: UserModel

- Added shared datetime helper `ensure_timezone()` in `api/src/infrastructure/persistence/models/datetime_utils.py`.
- Updated `TaskModel` to use the shared datetime helper.
- Added SQLAlchemy `UserModel` in `api/src/infrastructure/persistence/models/user_model.py`.
- Exported `UserModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `user_id`
  - `phone`
  - `full_name`
  - `is_active`
  - `created_at`
  - `updated_at`
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Added unit tests in `api/tests/unit/infrastructure/test_user_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.1 Feature 3: VoiceprintModel

- Added SQLAlchemy `VoiceprintModel` in `api/src/infrastructure/persistence/models/voiceprint_model.py`.
- Exported `VoiceprintModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `voiceprint_id`
  - `user_id`
  - `phone`
  - `status`
  - `embedding`
  - `model_name`
  - `model_version`
  - `source_task_id`
  - `source_segment_ids`
  - `enrolled_at`
  - `created_at`
  - `updated_at`
  - `failure_reason`
- Stored `VoiceprintStatus` as a string, and stored `embedding` plus `source_segment_ids` as JSON columns.
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Reused domain validation when restoring persisted rows, including invalid status, invalid embedding, duplicate source segment IDs, enrolled consistency, and failed consistency.
- Added unit tests in `api/tests/unit/infrastructure/test_voiceprint_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.1 Feature 4: SegmentModel

- Added SQLAlchemy `SegmentModel` in `api/src/infrastructure/persistence/models/segment_model.py`.
- Exported `SegmentModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `segment_id`
  - `task_id`
  - `speaker_label`
  - `audio_path`
  - `duration`
  - `snr`
  - `lang`
  - `transcript`
  - `is_valid`
  - `has_single_speaker`
  - `created_at`
  - `updated_at`
- Mapped domain `AudioQuality` through the `snr` float column while keeping the domain entity responsible for `AudioQuality` construction and validation.
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Reused domain validation when restoring persisted rows, including required text, finite positive duration, supported language, and finite SNR checks.
- Added unit tests in `api/tests/unit/infrastructure/test_segment_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.1 Feature 5: PerformanceLogModel

- Added SQLAlchemy `PerformanceLogModel` in `api/src/infrastructure/persistence/models/performance_log_model.py`.
- Exported `PerformanceLogModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `performance_log_id`
  - `task_id`
  - `device`
  - `created_at`
  - `audio_duration`
  - `upload_time`
  - `vad_time`
  - `diarization_time`
  - `snr_time`
  - `asr_time`
  - `voicebio_time`
  - `total_time`
  - `throughput`
  - `gpu_memory_mb`
  - `cpu_usage_percent`
  - `model_name`
- Stored `ProcessingDevice` as a string while keeping all timing and resource metrics in primitive numeric columns.
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Reused domain validation when restoring persisted rows, including required task ID, supported device, finite non-negative timing values, throughput checks, GPU memory checks, and CPU usage range checks.
- Added unit tests in `api/tests/unit/infrastructure/test_performance_log_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.1 Feature 6: TaskLogModel

- Added SQLAlchemy `TaskLogModel` in `api/src/infrastructure/persistence/models/task_log_model.py`.
- Exported `TaskLogModel` from `api/src/infrastructure/persistence/models/__init__.py`.
- Added mapped columns:
  - `task_log_id`
  - `task_id`
  - `level`
  - `module`
  - `message`
  - `progress`
  - `created_at`
- Stored `TaskLogLevel` as a string while keeping progress and timestamps in primitive columns.
- Added conversion methods:
  - `to_entity()`
  - `from_entity()`
  - `update_from_entity()`
- Reused domain validation when restoring persisted rows, including required task ID, valid log level, required module/message, and progress range/finite checks.
- Added unit tests in `api/tests/unit/infrastructure/test_task_log_model.py`, including conversion, update, domain validation reuse, metadata checks, SQLite table creation, and SQLite persistence round-trip.

### 2026-05-01 - Phase 3.2 Feature 1: SQLAlchemyTaskRepository

- Added `SQLAlchemyTaskRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_task_repository.py`.
- Exported `SQLAlchemyTaskRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `TaskRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new tasks and updates existing rows by `task_id`
  - `find_by_id()` returns a domain `Task` or `None`
  - `find_all()` supports exact-match filters for `task_id`, `file_name`, `mode`, `phone`, and `status`
  - `find_all()` supports deterministic ordering by `created_at`, plus `limit` and `offset`
  - `delete()` removes a task by `task_id` and reports whether a row was deleted
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `TaskModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_task_repository.py`, covering insert, update, lookup, filter/pagination, delete, and repository argument validation.

### 2026-05-01 - Phase 3.2 Feature 2: SQLAlchemyUserRepository

- Added `SQLAlchemyUserRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_user_repository.py`.
- Exported `SQLAlchemyUserRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `UserRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new users and updates existing rows by `user_id`
  - `find_by_id()` returns a domain `User` or `None`
  - `find_by_phone()` normalizes phone input before lookup
  - `find_all()` supports exact-match filters for `user_id`, `phone`, `full_name`, and `is_active`
  - `find_all()` supports deterministic ordering by `created_at`, plus `limit` and `offset`
  - `delete()` removes a user by `user_id` and reports whether a row was deleted
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `UserModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_user_repository.py`, covering insert, update, lookup by id/phone, filter/pagination, delete, and repository argument validation.

### 2026-05-01 - Phase 3.2 Feature 3: SQLAlchemyVoiceprintRepository

- Added `SQLAlchemyVoiceprintRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_voiceprint_repository.py`.
- Exported `SQLAlchemyVoiceprintRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `VoiceprintRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new voiceprints and updates existing rows by `voiceprint_id`
  - `find_by_id()` returns a domain `Voiceprint` or `None`
  - `find_by_user_id()` returns voiceprints ordered by `created_at`
  - `find_by_phone()` normalizes phone input before lookup and returns ordered results
  - `find_all()` supports exact-match filters for `voiceprint_id`, `user_id`, `phone`, `status`, and `source_task_id`
  - `find_all()` supports deterministic ordering by `created_at`, plus `limit` and `offset`
  - `delete()` removes a voiceprint by `voiceprint_id` and reports whether a row was deleted
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `VoiceprintModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_voiceprint_repository.py`, covering insert, update, lookup by id/user/phone, filter/pagination, delete, and repository argument validation.

### 2026-05-01 - Phase 3.2 Feature 4: SQLAlchemySegmentRepository

- Added `SQLAlchemySegmentRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_segment_repository.py`.
- Exported `SQLAlchemySegmentRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `SegmentRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new segments and updates existing rows by `segment_id`
  - `find_by_id()` returns a domain `Segment` or `None`
  - `find_by_task_id()` returns segments ordered by `created_at`
  - `find_all()` supports exact-match filters for `segment_id`, `task_id`, `speaker_label`, `lang`, `is_valid`, and `has_single_speaker`
  - `find_all()` supports deterministic ordering by `created_at`, plus `limit` and `offset`
  - `delete()` removes a segment by `segment_id` and reports whether a row was deleted
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `SegmentModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_segment_repository.py`, covering insert, update, lookup by id/task, filter/pagination, delete, and repository argument validation.

### 2026-05-01 - Phase 3.2 Feature 5: SQLAlchemyPerformanceLogRepository

- Added `SQLAlchemyPerformanceLogRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_performance_log_repository.py`.
- Exported `SQLAlchemyPerformanceLogRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `PerformanceLogRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new performance logs and updates existing rows by `performance_log_id`
  - `save()` now explicitly requires `performance_log_id` for persistence because the domain currently treats it as optional while the DB model uses it as the primary key
  - `find_by_id()` returns a domain `PerformanceLog` or `None`
  - `find_by_task_id()` returns performance logs ordered by `created_at`
  - `find_all()` supports exact-match filters for `performance_log_id`, `task_id`, `device`, and `model_name`
  - `find_all()` supports deterministic ordering by `created_at`, plus `limit` and `offset`
  - `delete()` removes a performance log by `performance_log_id` and reports whether a row was deleted
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `PerformanceLogModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_performance_log_repository.py`, covering insert, update, required id behavior, lookup by id/task, filter/pagination, delete, and repository argument validation.

### 2026-05-01 - Phase 3.2 Feature 6: SQLAlchemyTaskLogRepository

- Added `SQLAlchemyTaskLogRepository` in `api/src/infrastructure/persistence/repositories/sqlalchemy_task_log_repository.py`.
- Exported `SQLAlchemyTaskLogRepository` from `api/src/infrastructure/persistence/repositories/__init__.py`.
- Implemented async domain `TaskLogRepository` contract on top of the existing synchronous SQLAlchemy session factory.
- Added repository behaviors:
  - `save()` inserts new task logs and updates existing rows by `task_log_id`
  - `save()` explicitly requires `task_log_id` for persistence because the DB model uses it as the primary key
  - `find_by_id()` returns a domain `TaskLog` or `None`
  - `find_by_task_id()` returns task logs ordered by `created_at` and `task_log_id`
  - `find_all()` supports exact-match filters for `task_log_id`, `task_id`, `level`, `module`, and `progress`
  - `find_all()` supports deterministic ordering plus `limit` and `offset`
  - `delete()` removes a single task log by `task_log_id`
  - `delete_by_task_id()` removes all logs for a task and returns deleted row count
- Added validation for unsupported filters and negative `limit` / `offset` to prevent silent misuse.
- Reused `TaskLogModel` mapping methods instead of duplicating persistence-to-domain conversion logic.
- Added unit tests in `api/tests/unit/infrastructure/test_sqlalchemy_task_log_repository.py`, covering insert, update, required id behavior, lookup by id/task, filter/pagination, delete, bulk delete, and repository argument validation.

### 2026-05-01 - Phase 4.1 Feature 1-4: Task Use Cases + Task API Vertical Slice

- Added application DTOs in `api/src/application/dto/task_dto.py`:
  - `TaskDTO`
  - `CreateTaskCommand`
  - `ListTasksQuery`
- Added task use cases under `api/src/application/use_cases/tasks`:
  - `CreateTaskUseCase`
  - `GetTaskUseCase`
  - `ListTasksUseCase`
  - `DeleteTaskUseCase`
- `CreateTaskUseCase` now generates a task ID, creates a `Pending` task, persists it, and returns a DTO.
- `GetTaskUseCase` now returns a single task DTO or `None`.
- `ListTasksUseCase` now normalizes `mode` and `status` filters through domain value objects before calling the repository.
- `DeleteTaskUseCase` now prevents deleting tasks that are still processing and returns `False` when the task does not exist.
- Added presentation schemas in `api/src/presentation/schemas/task_schemas.py`:
  - `CreateTaskRequest`
  - `TaskResponse`
  - `TaskListResponse`
  - `DeleteTaskResponse`
- Added `get_task_repository()` dependency in `api/src/presentation/dependencies.py`.
- Replaced placeholder behavior in `api/src/presentation/api/v1/tasks_router.py` with real API endpoints:
  - `POST /api/v1/tasks`
  - `GET /api/v1/tasks`
  - `GET /api/v1/tasks/{task_id}`
  - `DELETE /api/v1/tasks/{task_id}`
- Added task use case unit tests in `api/tests/unit/application/test_task_use_cases.py`.
- Added task API integration tests in `api/tests/integration/test_tasks_api.py`.
- Updated app smoke test to use an in-memory overridden task repository because `/api/v1/tasks` is now a real DB-backed route instead of a 501 placeholder.

### 2026-05-01 - Phase 4.1 Feature 5: ExportTaskUseCase + Task Export Route

- Added `ExportTaskDTO` in `api/src/application/dto/task_dto.py`.
- Added `ExportTaskUseCase` in `api/src/application/use_cases/tasks/export_task_use_case.py`.
- `ExportTaskUseCase` now:
  - returns `None` when the task does not exist
  - rejects non-exportable task states using the domain `Task.can_export()` rule
  - returns a stable JSON export manifest contract for exportable tasks
  - derives a deterministic export filename in the form `{file_stem}-{task_id}.json`
- Added `ExportTaskResponse` in `api/src/presentation/schemas/task_schemas.py`.
- Replaced the placeholder `GET /api/v1/tasks/{task_id}/export` route with a real route in `api/src/presentation/api/v1/tasks_router.py`.
- Current export response is intentionally a manifest JSON payload, not a generated file artifact yet, because segment/transcript/export-content assembly has not been wired into the API.
- Added export-focused unit coverage in `api/tests/unit/application/test_task_use_cases.py`.
- Added export route integration coverage in `api/tests/integration/test_tasks_api.py`.

### 2026-05-01 - Phase 5.1 Feature 1: UploadAudioUseCase + FSEL Upload Route

- Added audio upload DTOs in `api/src/application/dto/audio_dto.py`:
  - `UploadAudioCommand`
  - `UploadedAudioDTO`
- Added storage port in `api/src/application/interfaces/storage_interface.py`:
  - `StorageService`
  - `UploadedFileResult`
- Added `UploadAudioUseCase` in `api/src/application/use_cases/audio/upload_audio_use_case.py`.
- `UploadAudioUseCase` now:
  - validates required file name
  - rejects empty uploads
  - validates extension against configured `allowed_audio_formats`
  - validates file size against configured `max_upload_size`
  - delegates storage persistence to the application storage port
- Added infrastructure implementation `FselStorageService` in `api/src/infrastructure/external_services/fsel_storage/fsel_storage_service.py`.
- `FselStorageService` now:
  - uses the existing FSEL endpoint builder
  - sends multipart upload requests with `httpx`
  - forwards `x-api-key` when configured
  - validates `isOK` and the returned storage URL
  - derives `stored_file_name` from the returned URL
- Added upload response schema in `api/src/presentation/schemas/audio_schemas.py`.
- Replaced the placeholder `POST /api/v1/audio/upload` route with a real route in `api/src/presentation/api/v1/audio_router.py`.
- Added dependency wiring for storage service in `api/src/presentation/dependencies.py`.
- Added `httpx` to runtime dependencies in `api/pyproject.toml` because FSEL upload is now implemented in infrastructure, not only in test tooling.
- Added upload use case unit tests in `api/tests/unit/application/test_upload_audio_use_case.py`.
- Added upload route integration tests in `api/tests/integration/test_audio_api.py`.
- Added infrastructure request-shape tests for the FSEL client in `api/tests/unit/infrastructure/test_fsel_storage_service.py` using `httpx.MockTransport`.

### 2026-05-01 - Phase 4/5 Bridge: Link Uploaded Audio Metadata Into Task Creation

- Extended `Task` domain entity in `api/src/domain/entities/task.py` with source metadata fields:
  - `source_storage_url`
  - `source_stored_file_name`
  - `source_content_type`
- Added domain normalization and consistency validation so stored-file metadata cannot exist without `source_storage_url`.
- Added `has_uploaded_source()` helper on `Task`.
- Extended `TaskModel` in `api/src/infrastructure/persistence/models/task_model.py` with matching nullable columns and mapping logic.
- Extended `TaskDTO` and `CreateTaskCommand` in `api/src/application/dto/task_dto.py` with upload-source metadata.
- Updated `CreateTaskUseCase` so created tasks can carry uploaded audio source metadata from the moment they are created.
- Extended presentation schema `CreateTaskRequest` in `api/src/presentation/schemas/task_schemas.py`:
  - `file_name` is now optional when `uploaded_audio` is provided
  - added `UploadedAudioReference` so the client can pass the upload response back into task creation
- Extended `TaskResponse` to expose stored upload-source metadata to clients.
- Updated `POST /api/v1/tasks` in `api/src/presentation/api/v1/tasks_router.py` so it can:
  - still create tasks from plain `file_name`
  - create tasks directly from `uploaded_audio`
  - choose `file_name` from uploaded metadata when the explicit top-level field is omitted
- Added focused domain, model, use case, and route coverage for the new source metadata behavior.
- Added a linked integration flow in `api/tests/integration/test_tasks_api.py`:
  - `POST /api/v1/audio/upload`
  - then `POST /api/v1/tasks` using the returned upload payload
  - verifies task persistence includes the upload source reference

### 2026-05-01 - Phase 4.3 Feature 1: GetPerformanceLogsUseCase + Performance Logs Route

- Added performance DTOs in `api/src/application/dto/performance_dto.py`:
  - `PerformanceLogDTO`
  - `GetPerformanceLogsQuery`
- Added `GetPerformanceLogsUseCase` in `api/src/application/use_cases/performance/get_performance_logs_use_case.py`.
- `GetPerformanceLogsUseCase` now:
  - supports exact-match filtering by `performance_log_id`, `task_id`, `device`, and `model_name`
  - normalizes `device` via the domain `ProcessingDevice`
  - returns `PerformanceLogDTO` values with computed `effective_total_time` and `effective_throughput`
- Added performance response schemas in `api/src/presentation/schemas/performance_schemas.py`:
  - `PerformanceLogResponse`
  - `PerformanceLogListResponse`
- Added `get_performance_log_repository()` dependency in `api/src/presentation/dependencies.py`.
- Replaced the placeholder `GET /api/v1/performance/logs` route with a real route in `api/src/presentation/api/v1/performance_router.py`.
- The route now supports filter query params plus `limit` / `offset`, and returns a stable list response contract for the web client.
- Added unit coverage for the performance logs use case in `api/tests/unit/application/test_performance_use_cases.py`.
- Added integration coverage for the performance logs route in `api/tests/integration/test_performance_api.py`.

### 2026-05-03 - Phase 4.3 Feature 2: GetPerformanceStatsUseCase + Performance Stats Route

- Added `GetPerformanceStatsQuery` and `PerformanceStatsDTO` in `api/src/application/dto/performance_dto.py`.
- Added `GetPerformanceStatsUseCase` in `api/src/application/use_cases/performance/get_performance_stats_use_case.py`.
- `GetPerformanceStatsUseCase` now:
  - supports exact-match filtering by `task_id`, `device`, and `model_name`
  - normalizes `device` through the domain `ProcessingDevice`
  - aggregates `total_logs`, `unique_tasks`, `device_counts`
  - computes average audio duration, average effective total time, average effective throughput
  - computes min/max effective total time
- Added `PerformanceStatsResponse` in `api/src/presentation/schemas/performance_stats_schemas.py`.
- Replaced the placeholder `GET /api/v1/performance/stats` route with a real route in `api/src/presentation/api/v1/performance_router.py`.
- The stats route now returns dashboard-friendly aggregate metrics instead of raw log rows.
- Added use case coverage for performance stats aggregation in `api/tests/unit/application/test_performance_use_cases.py`.
- Added route integration coverage for performance stats in `api/tests/integration/test_performance_api.py`.

### 2026-05-03 - Phase 4.3 Feature 3: GetPerformanceSummaryUseCase + Performance Summary Route

- Added `GetPerformanceSummaryQuery` and `PerformanceSummaryDTO` in `api/src/application/dto/performance_dto.py`.
- Added `GetPerformanceSummaryUseCase` in `api/src/application/use_cases/performance/get_performance_summary_use_case.py`.
- `GetPerformanceSummaryUseCase` now:
  - supports exact-match filtering by `task_id`, `device`, and `model_name`
  - normalizes `device` through the domain `ProcessingDevice`
  - aggregates `total_audio_duration` and `total_measured_pipeline_time`
  - returns per-module totals for `upload_time`, `vad_time`, `diarization_time`, `snr_time`, `asr_time`, and `voicebio_time`
  - computes per-module average times across the filtered log set
  - counts which module is the slowest most often and returns a `slowest_module_leader`
- Added `PerformanceSummaryResponse` in `api/src/presentation/schemas/performance_summary_schemas.py`.
- Replaced the placeholder `GET /api/v1/performance/summary` route with a real route in `api/src/presentation/api/v1/performance_router.py`.
- The summary route now returns dashboard-friendly module aggregates instead of a stub payload.
- Added use case coverage for performance summary aggregation in `api/tests/unit/application/test_performance_use_cases.py`.
- Added route integration coverage for performance summary in `api/tests/integration/test_performance_api.py`.

### 2026-05-03 - Phase 4.3 Feature 4: GetPerformanceChartsUseCase + Performance Charts Route

- Added `GetPerformanceChartsQuery`, `PerformanceTimelinePointDTO`, and `PerformanceChartsDTO` in `api/src/application/dto/performance_dto.py`.
- Added `GetPerformanceChartsUseCase` in `api/src/application/use_cases/performance/get_performance_charts_use_case.py`.
- `GetPerformanceChartsUseCase` now:
  - supports exact-match filtering by `task_id`, `device`, and `model_name`
  - validates chart `bucket` values and currently supports `day` and `hour`
  - groups performance logs into time buckets for dashboard timelines
  - returns per-bucket averages for audio duration, effective total time, and effective throughput
  - returns aggregate `device_counts`, `module_avg_times`, and `slowest_module_counts`
- Added `PerformanceChartsResponse` in `api/src/presentation/schemas/performance_charts_schemas.py`.
- Replaced the placeholder `GET /api/v1/performance/charts` route with a real route in `api/src/presentation/api/v1/performance_router.py`.
- The charts route now returns dashboard-ready time-series and breakdown data instead of a stub payload.
- Added use case coverage for performance chart aggregation in `api/tests/unit/application/test_performance_use_cases.py`.
- Added route integration coverage for performance charts in `api/tests/integration/test_performance_api.py`.

### 2026-05-03 - Phase 4.4 Feature 1: ListVoiceprintsUseCase + Voiceprints List Route

- Added `VoiceprintDTO` and `ListVoiceprintsQuery` in `api/src/application/dto/voiceprint_dto.py`.
- Added `ListVoiceprintsUseCase` in `api/src/application/use_cases/voiceprints/list_voiceprints_use_case.py`.
- `ListVoiceprintsUseCase` now:
  - supports exact-match filtering by `voiceprint_id`, `user_id`, `phone`, `status`, and `source_task_id`
  - normalizes `status` through the domain `VoiceprintStatus`
  - reuses repository-side phone normalization behavior
  - returns metadata-safe DTOs without exposing raw embeddings
- Added `VoiceprintResponse` and `VoiceprintListResponse` in `api/src/presentation/schemas/voiceprint_schemas.py`.
- Added `get_voiceprint_repository()` dependency in `api/src/presentation/dependencies.py`.
- Replaced the placeholder `GET /api/v1/voiceprints` route with a real route in `api/src/presentation/api/v1/voiceprints_router.py`.
- The voiceprints list route now returns web-friendly metadata including status, model identity, source task references, source segment ids, and embedding dimension.
- Added use case coverage for voiceprint list filtering and DTO shaping in `api/tests/unit/application/test_voiceprint_use_cases.py`.
- Added route integration coverage for voiceprint listing, phone filtering, pagination, and invalid status handling in `api/tests/integration/test_voiceprints_api.py`.

### 2026-05-03 - Phase 4.4 Feature 2: GetVoiceprintUseCase + Voiceprint Detail Route

- Added `GetVoiceprintUseCase` in `api/src/application/use_cases/voiceprints/get_voiceprint_use_case.py`.
- `GetVoiceprintUseCase` now:
  - reads a single voiceprint by `voiceprint_id`
  - returns `None` when the voiceprint does not exist
  - reuses `VoiceprintDTO` so detail and list share one stable response contract
- Replaced the placeholder `GET /api/v1/voiceprints/{voiceprint_id}` route with a real route in `api/src/presentation/api/v1/voiceprints_router.py`.
- The detail route now returns a metadata-safe voiceprint response and `404` when the id is missing.
- Added use case coverage for missing and found voiceprints in `api/tests/unit/application/test_voiceprint_use_cases.py`.
- Added route integration coverage for voiceprint detail success and not-found behavior in `api/tests/integration/test_voiceprints_api.py`.

## Verification

Run from `api/`:

```bash
python -m compileall src tests
python -m pytest
```

Latest result on 2026-05-03:

- `python -m compileall src tests`: passed.
- `python -m pytest`: 342 passed.
- `python -m py_compile src/domain/value_objects/voiceprint_status.py src/domain/entities/voiceprint.py tests/unit/domain/test_voiceprint_entity.py`: passed.
- `python -m py_compile src/domain/value_objects/audio_quality.py src/domain/entities/segment.py tests/unit/domain/test_audio_quality.py tests/unit/domain/test_segment_entity.py`: passed.
- `python -m py_compile src/domain/entities/performance_log.py tests/unit/domain/test_performance_log_entity.py`: passed.
- `python -m py_compile` on `task_log_level.py`, `task_log.py`, all new repository interface files, `test_task_log_entity.py`, and `test_repository_interfaces.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/task_model.py tests/unit/infrastructure/test_task_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/datetime_utils.py src/infrastructure/persistence/models/task_model.py src/infrastructure/persistence/models/user_model.py tests/unit/infrastructure/test_user_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/voiceprint_model.py tests/unit/infrastructure/test_voiceprint_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/segment_model.py tests/unit/infrastructure/test_segment_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/performance_log_model.py tests/unit/infrastructure/test_performance_log_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/models/task_log_model.py tests/unit/infrastructure/test_task_log_model.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_task_repository.py tests/unit/infrastructure/test_sqlalchemy_task_repository.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_user_repository.py tests/unit/infrastructure/test_sqlalchemy_user_repository.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_voiceprint_repository.py tests/unit/infrastructure/test_sqlalchemy_voiceprint_repository.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_segment_repository.py tests/unit/infrastructure/test_sqlalchemy_segment_repository.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_performance_log_repository.py tests/unit/infrastructure/test_sqlalchemy_performance_log_repository.py`: passed.
- `python -m py_compile src/infrastructure/persistence/repositories/sqlalchemy_task_log_repository.py tests/unit/infrastructure/test_sqlalchemy_task_log_repository.py`: passed.
- `python -m py_compile src/application/dto/task_dto.py src/application/use_cases/tasks/create_task_use_case.py src/application/use_cases/tasks/get_task_use_case.py src/application/use_cases/tasks/list_tasks_use_case.py src/application/use_cases/tasks/delete_task_use_case.py src/presentation/schemas/task_schemas.py src/presentation/dependencies.py src/presentation/api/v1/tasks_router.py tests/unit/application/test_task_use_cases.py tests/integration/test_tasks_api.py tests/unit/test_app_smoke.py`: passed.
- `python -m py_compile src/application/dto/task_dto.py src/application/use_cases/tasks/export_task_use_case.py src/presentation/schemas/task_schemas.py src/presentation/api/v1/tasks_router.py tests/unit/application/test_task_use_cases.py tests/integration/test_tasks_api.py`: passed.
- `python -m py_compile src/application/dto/audio_dto.py src/application/interfaces/storage_interface.py src/application/use_cases/audio/upload_audio_use_case.py src/infrastructure/external_services/fsel_storage/fsel_storage_service.py src/presentation/schemas/audio_schemas.py src/presentation/dependencies.py src/presentation/api/v1/audio_router.py tests/unit/application/test_upload_audio_use_case.py tests/integration/test_audio_api.py tests/unit/infrastructure/test_fsel_storage_service.py`: passed.
- `python -m py_compile src/domain/entities/task.py src/infrastructure/persistence/models/task_model.py src/application/dto/task_dto.py src/application/use_cases/tasks/create_task_use_case.py src/presentation/schemas/task_schemas.py src/presentation/api/v1/tasks_router.py tests/unit/domain/test_task_entity.py tests/unit/infrastructure/test_task_model.py tests/unit/infrastructure/test_sqlalchemy_task_repository.py tests/unit/application/test_task_use_cases.py tests/integration/test_tasks_api.py`: passed.
- `python -m py_compile src/application/dto/performance_dto.py src/application/use_cases/performance/get_performance_logs_use_case.py src/presentation/schemas/performance_schemas.py src/presentation/dependencies.py src/presentation/api/v1/performance_router.py tests/unit/application/test_performance_use_cases.py tests/integration/test_performance_api.py`: passed.
- `python -m py_compile src/application/dto/performance_dto.py src/application/use_cases/performance/get_performance_stats_use_case.py src/presentation/schemas/performance_stats_schemas.py src/presentation/api/v1/performance_router.py tests/unit/application/test_performance_use_cases.py tests/integration/test_performance_api.py`: passed.
- `python -m py_compile src/application/dto/performance_dto.py src/application/use_cases/performance/get_performance_summary_use_case.py src/presentation/schemas/performance_summary_schemas.py src/presentation/api/v1/performance_router.py tests/unit/application/test_performance_use_cases.py tests/integration/test_performance_api.py`: passed.
- `python -m py_compile src/application/dto/performance_dto.py src/application/dto/__init__.py src/application/use_cases/performance/get_performance_charts_use_case.py src/application/use_cases/performance/__init__.py src/presentation/schemas/performance_charts_schemas.py src/presentation/schemas/__init__.py src/presentation/api/v1/performance_router.py tests/unit/application/test_performance_use_cases.py tests/integration/test_performance_api.py`: passed.
- `python -m py_compile src/application/dto/voiceprint_dto.py src/application/dto/__init__.py src/application/use_cases/voiceprints/list_voiceprints_use_case.py src/application/use_cases/voiceprints/__init__.py src/presentation/schemas/voiceprint_schemas.py src/presentation/schemas/__init__.py src/presentation/dependencies.py src/presentation/api/v1/voiceprints_router.py tests/unit/application/test_voiceprint_use_cases.py tests/integration/test_voiceprints_api.py`: passed.
- `python -m py_compile src/application/use_cases/voiceprints/get_voiceprint_use_case.py src/application/use_cases/voiceprints/__init__.py src/presentation/api/v1/voiceprints_router.py tests/unit/application/test_voiceprint_use_cases.py tests/integration/test_voiceprints_api.py`: passed.
- Domain export smoke check for `PerformanceLog`, `ProcessingDevice`, `Segment`, `Task`, `TaskLog`, `User`, `Voiceprint`, `AudioQuality`, `TaskLogLevel`, `TaskStatus`, `ProcessingMode`, `VoiceprintStatus`, and all repository interfaces: passed.
- Persistence model smoke check: `PerformanceLogModel.__tablename__ == "performance_logs"`, `SegmentModel.__tablename__ == "segments"`, `TaskLogModel.__tablename__ == "task_logs"`, `TaskModel.__tablename__ == "tasks"`, `UserModel.__tablename__ == "users"`, `VoiceprintModel.__tablename__ == "voiceprints"`, and `Base.metadata.tables` includes `performance_logs`, `segments`, `task_logs`, `tasks`, `users`, and `voiceprints`.
- Repository smoke check: `SQLAlchemyPerformanceLogRepository`, `SQLAlchemySegmentRepository`, `SQLAlchemyTaskLogRepository`, `SQLAlchemyTaskRepository`, `SQLAlchemyUserRepository`, and `SQLAlchemyVoiceprintRepository` import successfully from `src.infrastructure.persistence.repositories`.
- Task slice smoke check: `CreateTaskUseCase`, `DeleteTaskUseCase`, `ExportTaskUseCase`, `GetTaskUseCase`, `ListTasksUseCase`, `CreateTaskRequest`, `DeleteTaskResponse`, `ExportTaskResponse`, `TaskListResponse`, and `TaskResponse` import successfully.
- Audio upload slice smoke check: `UploadAudioCommand`, `UploadedAudioDTO`, `StorageService`, `UploadedFileResult`, `UploadAudioUseCase`, `FselStorageService`, and `UploadAudioResponse` import successfully.
- Linked upload-task slice smoke check: `CreateTaskCommand`, `TaskDTO`, `UploadAudioCommand`, `CreateTaskRequest`, `TaskResponse`, and `UploadedAudioReference` import successfully.
- Performance logs slice smoke check: `GetPerformanceLogsQuery`, `PerformanceLogDTO`, `GetPerformanceLogsUseCase`, `PerformanceLogListResponse`, and `PerformanceLogResponse` import successfully.
- Performance stats slice smoke check: `GetPerformanceStatsQuery`, `PerformanceStatsDTO`, `GetPerformanceStatsUseCase`, and `PerformanceStatsResponse` import successfully.
- Performance summary slice smoke check: `GetPerformanceSummaryQuery`, `PerformanceSummaryDTO`, `GetPerformanceSummaryUseCase`, and `PerformanceSummaryResponse` import successfully.
- Performance charts slice smoke check: `GetPerformanceChartsQuery`, `PerformanceChartsDTO`, `PerformanceTimelinePointDTO`, `GetPerformanceChartsUseCase`, and `PerformanceChartsResponse` import successfully.
- Voiceprints list slice smoke check: `ListVoiceprintsQuery`, `VoiceprintDTO`, `ListVoiceprintsUseCase`, `VoiceprintListResponse`, and `VoiceprintResponse` import successfully.
- Voiceprints read slice smoke check: `ListVoiceprintsQuery`, `VoiceprintDTO`, `GetVoiceprintUseCase`, `ListVoiceprintsUseCase`, `VoiceprintListResponse`, and `VoiceprintResponse` import successfully.

Note: plain `pytest` was not on PATH in the current PowerShell environment, but `python -m pytest` works.

## Current Status

The project is not currently initialized as a git repository in `new_application`.

API foundation is in place and import/test-clean. Task, User, Voiceprint, Segment, AudioQuality, PerformanceLog, and TaskLog domain objects are implemented and tested. Domain repository interfaces are defined and tested. `TaskModel`, `UserModel`, `VoiceprintModel`, `SegmentModel`, `PerformanceLogModel`, and `TaskLogModel` are implemented and tested. All current SQLAlchemy repository implementations are now in place and tested: `SQLAlchemyTaskRepository`, `SQLAlchemyUserRepository`, `SQLAlchemyVoiceprintRepository`, `SQLAlchemySegmentRepository`, `SQLAlchemyPerformanceLogRepository`, and `SQLAlchemyTaskLogRepository`. The task vertical slice now has real application + API coverage for `create`, `list`, `get`, `delete`, and `export` via working `POST/GET/DELETE /api/v1/tasks` and `GET /api/v1/tasks/{task_id}/export`. Task creation is now linked to the upload flow: a task can be created directly from uploaded audio metadata and persists the storage reference. The audio upload slice is real: `POST /api/v1/audio/upload` validates uploads and sends them through the FSEL storage service. Performance now has all planned read-side API slices wired for the current scope: `GET /api/v1/performance/logs`, `GET /api/v1/performance/stats`, `GET /api/v1/performance/summary`, and `GET /api/v1/performance/charts`, all backed by application/use case/repository wiring. The basic voiceprint read-side pair is now real: `GET /api/v1/voiceprints` and `GET /api/v1/voiceprints/{voiceprint_id}` both use repository-backed queries and metadata-safe responses. The current export contract is a JSON manifest, not a final artifact bundle yet. PostgreSQL, RabbitMQ, and HuggingFace token connectivity have been verified. Voiceprint delete/enroll/verify/identify use cases, worker orchestration, and WebSocket task progress are still pending.

## Next Task

Continue with `IMPLEMENTATION_PLAN.md` next practical API slice: continue the voiceprint API group.

Recommended sequence:

1. Implement `DELETE /api/v1/voiceprints/{voiceprint_id}` next to finish the basic CRUD-shaped shell for voiceprints.
2. Reuse the existing detail/list contract and decide a conservative deletion rule from current domain behavior.
3. After delete is stable, move into enroll orchestration before touching verify/identify.
4. Keep the same loop: use case first, route wiring second, then full `python -m pytest`.
5. Update this `MEMORY.md`.

Note:

- `VoiceSampleModel` still appears in the original implementation plan, but the current `api/src/domain` layer does not yet define a `VoiceSample` entity or repository contract. Defer that model until the domain contract is added or clarified.

## Working Rules To Preserve

- Finish one feature at a time.
- Keep domain layer free from FastAPI, SQLAlchemy, Pydantic, and infrastructure imports.
- Route handlers should call use cases once application layer exists.
- Repository implementations should live in infrastructure and implement domain interfaces.
- Update `MEMORY.md` whenever a phase/feature/test result changes.
