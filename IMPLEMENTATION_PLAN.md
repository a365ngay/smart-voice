# KẾ HOẠCH TRIỂN KHAI SMART-VOICE

## Tổng quan
Hệ thống xử lý file ghi âm bằng AI: tách người nói, cắt audio, sinh transcript, tạo voiceprint.

**Tech Stack:**
- API: Python + FastAPI + SQLAlchemy + PostgreSQL
- Web: Angular 17+ + Angular Material
- Queue: RabbitMQ (đã có sẵn)
- Storage: FSEL Storage Gateway API (đã có sẵn)
- AI: VAD, Diarization, ASR (PhoWhisper), VoiceBio
- Database: PostgreSQL (đã có sẵn)
- Mode: Support cả GPU và CPU (tự động detect)

**Architecture:** Clean Architecture (Đa lớp, tách biệt dependencies)
**Development Approach:** Feature-based - Làm đến đâu, test đến đó, fix hết bug mới tiếp

---

## CLEAN ARCHITECTURE PRINCIPLES

### Quy tắc chính:
1. **Dependency Rule:** Dependencies chỉ hướng vào trong (Outer → Inner)
2. **Domain Independent:** Business logic không phụ thuộc framework, database
3. **Testable:** Mỗi layer đều có thể test độc lập
4. **Swapable:** Infrastructure có thể thay thế dễ dàng

### 4 Layers của Clean Architecture:

```
┌─────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                            │
│  (Controllers, Routes, Components, DTOs Request/Response)        │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                     APPLICATION LAYER                            │
│  (Use Cases, Business Logic, Interfaces/Ports)                  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                       DOMAIN LAYER                               │
│  (Entities, Value Objects, Domain Services)                     │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   INFRASTRUCTURE LAYER                           │
│  (Database, External APIs, AI Models, Queue, Storage)           │
└─────────────────────────────────────────────────────────────────┘
```

---

## QUY TÁC PHÁT TRIỂN (QUAN TRỌNG)

### Development Workflow:
```
┌─────────────────────────────────────────────────────────────┐
│  1. Định nghĩa Use Case & Domain Model                      │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  2. Implement Domain Layer (Entities, Value Objects)        │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  3. Implement Application Layer (Use Cases)                 │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  4. Implement Infrastructure Layer (Repositories, Services) │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  5. Implement Presentation Layer (API Controllers, Web)     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  6. TEST THỰC TẾ + FIX BUGS                                 │
│     - Unit Tests                                             │
│     - Integration Tests                                      │
│     - Manual Testing                                         │
│     → Fix ALL bugs trước khi tiếp tục                        │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  7. Code Review & Refactor (nếu cần)                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
                    → Chuyển sang Feature tiếp theo
```

### Testing Rules:
| Loại test | Thời điểm | Coverage yêu cầu |
|-----------|-----------|------------------|
| **Unit Test** | Sau khi implement layer | >80% |
| **Integration Test** | Sau khi complete feature | 100% use case |
| **Manual Test** | Trước khi merge | All scenarios |
| **Bug Fix** | Khi phát hiện bug | Fix + Test + Regression |

### Definition of Done (cho mỗi feature):
- [ ] Code triển khai xong theo Clean Architecture
- [ ] Unit tests pass (>80% coverage)
- [ ] Integration tests pass
- [ ] Manual test qua các scenarios
- [ ] Không còn bugs nghiêm trọng (P0, P1)
- [ ] Code đã review (hoặc self-review)
- [ ] Documentation cập nhật

---

## PHẦN 1: KHỞI TẠO DỰ ÁN (CLEAN ARCHITECTURE)

### 1.1 Python API - Clean Architecture Structure

**File structure theo Clean Architecture:**
```
api/
├── src/
│   ├── domain/                    # DOMAIN LAYER (Core Business)
│   │   ├── entities/
│   │   │   ├── task.py           # Task entity
│   │   │   ├── user.py           # User entity
│   │   │   ├── voiceprint.py     # Voiceprint entity
│   │   │   ├── segment.py        # Segment entity
│   │   │   ├── performance_log.py
│   │   │   └── task_log.py
│   │   ├── value_objects/
│   │   │   ├── task_status.py    # TaskStatus enum
│   │   │   ├── audio_format.py   # AudioFormat VO
│   │   │   └── processing_mode.py
│   │   ├── repositories/         # Interfaces (Ports)
│   │   │   ├── task_repository.py
│   │   │   ├── user_repository.py
│   │   │   ├── voiceprint_repository.py
│   │   │   └── performance_repository.py
│   │   └── services/             # Domain Services interfaces
│   │       ├── vad_service.py
│   │       ├── diarization_service.py
│   │       ├── asr_service.py
│   │       └── voicebio_service.py
│   │
│   ├── application/              # APPLICATION LAYER (Use Cases)
│   │   ├── use_cases/
│   │   │   ├── audio/
│   │   │   │   ├── upload_audio_use_case.py
│   │   │   │   └── validate_audio_use_case.py
│   │   │   ├── tasks/
│   │   │   │   ├── create_task_use_case.py
│   │   │   │   ├── get_task_use_case.py
│   │   │   │   ├── list_tasks_use_case.py
│   │   │   │   ├── delete_task_use_case.py
│   │   │   │   └── export_task_use_case.py
│   │   │   ├── voiceprints/
│   │   │   │   ├── enroll_voiceprint_use_case.py
│   │   │   │   ├── verify_voiceprint_use_case.py
│   │   │   │   ├── identify_voiceprint_use_case.py
│   │   │   │   └── list_voiceprints_use_case.py
│   │   │   └── performance/
│   │   │       ├── get_performance_stats_use_case.py
│   │   │       └── get_performance_logs_use_case.py
│   │   ├── dto/                  # Data Transfer Objects
│   │   │   ├── task_dto.py
│   │   │   ├── user_dto.py
│   │   │   ├── voiceprint_dto.py
│   │   │   └── performance_dto.py
│   │   └── interfaces/           # Application interfaces
│   │       ├── queue_interface.py
│   │       └── websocket_interface.py
│   │
│   ├── infrastructure/           # INFRASTRUCTURE LAYER (Details)
│   │   ├── persistence/          # Database implementations
│   │   │   ├── models/           # SQLAlchemy models
│   │   │   │   ├── task_model.py
│   │   │   │   ├── user_model.py
│   │   │   │   └── ...
│   │   │   ├── repositories/     # Repository implementations
│   │   │   │   ├── sqlalchemy_task_repository.py
│   │   │   │   ├── sqlalchemy_user_repository.py
│   │   │   │   └── ...
│   │   │   └── session.py        # DB session management
│   │   ├── external_services/
│   │   │   ├── fsel_storage/     # FSEL API client
│   │   │   │   ├── fsel_client.py
│   │   │   │   └── fsel_responses.py
│   │   │   └── rabbitmq/         # RabbitMQ client
│   │   │       ├── rabbitmq_client.py
│   │   │       └── rabbitmq_config.py
│   │   ├── ai/                   # AI Model implementations
│   │   │   ├── vad/
│   │   │   │   ├── silero_vad.py
│   │   │   │   └── vad_config.py
│   │   │   ├── diarization/
│   │   │   │   ├── pyannote_diarization.py
│   │   │   │   └── diarization_config.py
│   │   │   ├── asr/
│   │   │   │   ├── phowhisper_asr.py
│   │   │   │   └── asr_config.py
│   │   │   ├── voicebio/
│   │   │   │   ├── speechbrain_voicebio.py
│   │   │   │   └── voicebio_config.py
│   │   │   └── device.py         # GPU/CPU detector
│   │   └── websocket/            # WebSocket implementation
│   │       ├── connection_manager.py
│   │       └── websocket_handler.py
│   │
│   └── presentation/             # PRESENTATION LAYER (API)
│       ├── api/
│       │   ├── v1/
│       │   │   ├── audio_router.py
│       │   │   ├── tasks_router.py
│       │   │   ├── voiceprints_router.py
│       │   │   ├── performance_router.py
│       │   │   └── websocket_router.py
│       │   └── api.py
│       ├── middleware/
│       │   ├── error_handler.py
│       │   ├── logging_middleware.py
│       │   └── auth_middleware.py
│       ├── schemas/              # Request/Response schemas
│       │   ├── task_request.py
│       │   ├── task_response.py
│       │   └── ...
│       └── dependencies.py       # FastAPI dependencies
│
├── tests/
│   ├── unit/                     # Unit tests
│   │   ├── domain/
│   │   ├── application/
│   │   └── infrastructure/
│   ├── integration/              # Integration tests
│   └── e2e/                      # End-to-end tests
├── alembic/                      # Database migrations
├── .env.example
├── pyproject.toml
└── README.md
```

**Key Principles:**
- Domain entities KHÔNG phụ thuộc SQLAlchemy, FastAPI
- Use Cases chứa business logic, gọi repositories qua interfaces
- Infrastructure implementations implement interfaces từ Domain
- API Controllers chỉ gọi Use Cases, không contain business logic

### 1.2 Angular Web - Clean Architecture Structure

**File structure theo Clean Architecture (Ngular Nx Modular):**
```
web/
├── src/
│   ├── app/
│   │   ├── core/                    # CORE LAYER (Shared, Singletons)
│   │   │   ├── guards/
│   │   │   │   └── auth.guard.ts
│   │   │   ├── interceptors/
│   │   │   │   ├── error.interceptor.ts
│   │   │   │   ├── loading.interceptor.ts
│   │   │   │   └── jwt.interceptor.ts
│   │   │   ├── models/              # Domain Models (Entities)
│   │   │   │   ├── task.model.ts
│   │   │   │   ├── user.model.ts
│   │   │   │   ├── voiceprint.model.ts
│   │   │   │   ├── performance.model.ts
│   │   │   │   └── websocket.model.ts
│   │   │   └── services/            # Global Services
│   │   │       ├── api.service.ts
│   │   │       ├── websocket.service.ts
│   │   │       └── storage.service.ts
│   │   │
│   │   ├── domain/                  # DOMAIN LAYER (Business Logic)
│   │   │   ├── entities/            # Core entities (pure TS classes)
│   │   │   │   ├── task.entity.ts
│   │   │   │   ├── user.entity.ts
│   │   │   │   ├── voiceprint.entity.ts
│   │   │   │   ├── segment.entity.ts
│   │   │   │   └── performance.entity.ts
│   │   │   ├── value-objects/       # Value Objects
│   │   │   │   ├── task-status.vo.ts
│   │   │   │   ├── audio-format.vo.ts
│   │   │   │   └── processing-mode.vo.ts
│   │   │   ├── repositories/        # Repository Interfaces (Ports)
│   │   │   │   ├── task.repository.interface.ts
│   │   │   │   ├── voiceprint.repository.interface.ts
│   │   │   │   └── performance.repository.interface.ts
│   │   │   └── use-cases/           # Use Cases (Application Logic)
│   │   │       ├── audio/
│   │   │       │   └── upload-audio.use-case.ts
│   │   │       ├── tasks/
│   │   │       │   ├── get-task.use-case.ts
│   │   │       │   ├── list-tasks.use-case.ts
│   │   │       │   └── delete-task.use-case.ts
│   │   │       ├── voiceprints/
│   │   │       │   ├── enroll-voiceprint.use-case.ts
│   │   │       │   ├── verify-voiceprint.use-case.ts
│   │   │       │   └── identify-voiceprint.use-case.ts
│   │   │       └── performance/
│   │   │           └── get-performance-stats.use-case.ts
│   │   │
│   │   ├── infrastructure/          # INFRASTRUCTURE LAYER (Details)
│   │   │   ├── repositories/        # Repository Implementations (Adapters)
│   │   │   │   ├── http/
│   │   │   │   │   ├── task.repository.impl.ts
│   │   │   │   │   ├── voiceprint.repository.impl.ts
│   │   │   │   │   └── performance.repository.impl.ts
│   │   │   │   └── websocket/
│   │   │   │       └── task-status.repository.impl.ts
│   │   │   └── services/           # External services
│   │   │       ├── http/
│   │   │       │   └── http-client.service.ts
│   │   │       └── websocket/
│   │   │           └── websocket-client.service.ts
│   │   │
│   │   ├── shared/                 # SHARED LAYER (UI Components)
│   │   │   ├── components/
│   │   │   │   ├── audio-player/
│   │   │   │   ├── progress-bar/
│   │   │   │   ├── status-badge/
│   │   │   │   ├── log-viewer/
│   │   │   │   ├── metric-card/
│   │   │   │   ├── file-upload/
│   │   │   │   └── table/
│   │   │   ├── pipes/
│   │   │   │   ├── duration.pipe.ts
│   │   │   │   ├── date.pipe.ts
│   │   │   │   └── status.pipe.ts
│   │   │   └── directives/
│   │   │       └── auto-focus.directive.ts
│   │   │
│   │   ├── features/               # PRESENTATION LAYER (Feature Modules)
│   │   │   ├── upload/             # Feature: Upload
│   │   │   │   ├── upload.module.ts
│   │   │   │   ├── pages/
│   │   │   │   │   └── upload-page.component.ts
│   │   │   │   └── components/
│   │   │   │       ├── upload-form.component.ts
│   │   │   │       └── upload-progress.component.ts
│   │   │   ├── tasks/              # Feature: Tasks
│   │   │   │   ├── tasks.module.ts
│   │   │   │   ├── pages/
│   │   │   │   │   ├── task-list-page.component.ts
│   │   │   │   │   └── task-detail-page.component.ts
│   │   │   │   └── components/
│   │   │   │       ├── task-table.component.ts
│   │   │   │       ├── task-filter.component.ts
│   │   │   │       ├── segment-list.component.ts
│   │   │   │       └── real-time-log-viewer.component.ts
│   │   │   ├── performance/        # Feature: Performance Dashboard
│   │   │   │   ├── performance.module.ts
│   │   │   │   ├── pages/
│   │   │   │   │   └── performance-dashboard-page.component.ts
│   │   │   │   └── components/
│   │   │   │       ├── stats-cards.component.ts
│   │   │   │       ├── throughput-chart.component.ts
│   │   │   │       └── performance-logs-table.component.ts
│   │   │   ├── voice-sampling/     # Feature: Voice Sampling
│   │   │   │   └── ...
│   │   │   ├── voiceprints/        # Feature: Voiceprint Management
│   │   │   │   └── ...
│   │   │   └── verify/             # Feature: Verify
│   │   │       └── ...
│   │   │
│   │   └── app-routing.module.ts
│   │
│   ├── assets/
│   ├── environments/
│   └── styles.scss
│
├── tests/
│   ├── unit/                       # Unit tests
│   │   ├── domain/
│   │   │   ├── entities/
│   │   │   └── use-cases/
│   │   └── infrastructure/
│   │       └── repositories/
│   ├── integration/                # Integration tests
│   └── e2e/                        # End-to-end tests
│
├── angular.json
├── package.json
└── proxy.conf.json
```

**Key Principles:**
- Domain Entities: Plain TypeScript classes, không phụ thuộc Angular
- Use Cases: Chứa business logic, gọi Repositories qua interfaces
- Infrastructure: Implement interfaces, handle HTTP/WebSocket calls
- Features/Components: Chỉ gọi Use Cases, không contain business logic

---

## PHẦN 2: DATABASE DESIGN (CLEAN ARCHITECTURE)

### 2.1 Domain Entities (Pure Python - No Framework Dependencies)

**Entity Examples:**
```python
# src/domain/entities/task.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Task:
    task_id: str
    file_name: str
    mode: str  # manual, api, ftp
    phone: Optional[str]
    status: TaskStatus  # Enum
    duration: Optional[float]
    processing_time: Optional[float]
    created_at: datetime
    updated_at: Optional[datetime] = None

    def is_processing(self) -> bool:
        return self.status == TaskStatus.PROCESSING

    def can_export(self) -> bool:
        return self.status in [TaskStatus.DONE_SAMPLES, TaskStatus.DONE_NO_SAMPLES]
```

### 2.2 Repository Interfaces (Domain Layer - Ports)

**Interface Examples:**
```python
# src/domain/repositories/task_repository.py
from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.entities.task import Task

class TaskRepository(ABC):
    @abstractmethod
    async def save(self, task: Task) -> Task:
        pass

    @abstractmethod
    async def find_by_id(self, task_id: str) -> Optional[Task]:
        pass

    @abstractmethod
    async def find_all(self, filters: dict) -> List[Task]:
        pass

    @abstractmethod
    async def delete(self, task_id: str) -> bool:
        pass
```

### 2.3 SQLAlchemy Models (Infrastructure Layer)

**Model Examples:**
```python
# src/infrastructure/persistence/models/task_model.py
from sqlalchemy import Column, String, Float, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from src.infrastructure.persistence.session import Base

class TaskModel(Base):
    __tablename__ = "tasks"

    task_id = Column(String, primary_key=True)
    file_name = Column(String, nullable=False)
    mode = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    status = Column(Enum(TaskStatus), nullable=False)
    duration = Column(Float, nullable=True)
    processing_time = Column(Float, nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=True)

    def to_entity(self) -> Task:
        # Convert ORM model to Domain Entity
        return Task(
            task_id=self.task_id,
            file_name=self.file_name,
            ...
        )

    @classmethod
    def from_entity(cls, task: Task) -> "TaskModel":
        # Convert Domain Entity to ORM model
        return cls(
            task_id=task.task_id,
            file_name=task.file_name,
            ...
        )
```

### 2.4 SQLAlchemy Models List
- [ ] TaskModel (tasks table)
- [ ] UserModel (users table)
- [ ] VoiceprintModel (voiceprints table)
- [ ] SegmentModel (segments table)
- [ ] VoiceSampleModel (voice_samples table)
- [ ] PerformanceLogModel (performance_logs table)
- [ ] TaskLogModel (task_logs table)

### 2.5 Alembic Migrations
- [ ] Setup alembic
- [ ] Tạo initial migration trên PostgreSQL đã có
- [ ] Tạo indexes cho các trường tìm kiếm (phone, status, created_at)

---

## PHẦN 1: KHỞI TẠO DỰ ÁN (API + WEB)

### 1.1 Khởi tạo Python API
- [ ] Tạo project structure cho FastAPI
- [ ] Cấu hình pyproject.toml / requirements.txt
- [ ] Cấu hình .env với các biến môi trường (DB, RabbitMQ, FSEL API, GPU/CPU mode)
- [ ] Cấu hình logging (có performance log)
- [ ] Cấu hình CORS
- [ ] Cấu hình database connection (PostgreSQL đã có sẵn)
- [ ] Cấu hình RabbitMQ connection (đã có sẵn)
- [ ] Cấu hình GPU/CPU auto-detection
- [ ] Tạo Performance Monitoring module

**File structure:**
```
api/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── audio.py
│   │   │   │   ├── tasks.py
│   │   │   │   ├── voiceprints.py
│   │   │   │   ├── performance.py
│   │   │   │   └── websocket.py  # Real-time updates
│   │   │   └── api.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── device.py  # GPU/CPU auto-detect
│   │   └── deps.py
│   ├── models/
│   │   ├── task.py
│   │   ├── user.py
│   │   ├── segment.py
│   │   ├── voiceprint.py
│   │   └── performance_log.py
│   ├── schemas/
│   │   ├── task.py
│   │   ├── user.py
│   │   ├── segment.py
│   │   ├── voiceprint.py
│   │   ├── performance.py
│   │   └── task_log.py  # Real-time task logs
│   ├── services/
│   │   ├── audio_service.py
│   │   ├── task_service.py
│   │   ├── queue_service.py
│   │   ├── voicebio_service.py
│   │   ├── export_service.py
│   │   ├── storage_service.py  # FSEL API
│   │   ├── performance_service.py
│   │   ├── websocket_service.py  # Real-time updates
│   │   └── task_log_service.py  # Task logging service
│   ├── workers/
│   │   ├── vad_worker.py
│   │   ├── diarization_worker.py
│   │   ├── snr_worker.py
│   │   ├── asr_worker.py
│   │   └── voicebio_worker.py
│   ├── ai/
│   │   ├── vad.py  # silero-vad wrapper
│   │   ├── diarization.py  # pyannote wrapper
│   │   ├── asr.py  # PhoWhisper wrapper
│   │   └── voicebio.py  # speechbrain wrapper
│   ├── db/
│   │   └── base.py
│   ├── utils/
│   │   ├── file_utils.py
│   │   ├── audio_utils.py
│   │   └── perf_tracker.py  # Performance tracking decorator
│   └── main.py
├── tests/
├── alembic/
├── .env.example
├── pyproject.toml
└── README.md
```

### 1.2 Khởi tạo Angular Web
- [ ] Tạo Angular project với Angular Material
- [ ] Cấu hình proxy.conf.js cho API calls
- [ ] Cấu hình environment (dev, prod)
- [ ] Setup HttpClient interceptor
- [ ] Cấu hình routing
- [ ] Tạo shared module với common components

**File structure:**
```
web/
├── src/
│   ├── app/
│   │   ├── core/
│   │   │   ├── services/
│   │   │   │   ├── api.service.ts
│   │   │   │   ├── task.service.ts
│   │   │   │   ├── voiceprint.service.ts
│   │   │   │   ├── performance.service.ts
│   │   │   │   └── websocket.service.ts
│   │   │   ├── interceptors/
│   │   │   ├── models/
│   │   │   │   ├── task.model.ts
│   │   │   │   ├── performance.model.ts
│   │   │   │   └── websocket.model.ts
│   │   │   └── guards/
│   │   ├── shared/
│   │   │   ├── components/
│   │   │   │   ├── audio-player/
│   │   │   │   ├── progress-bar/
│   │   │   │   ├── status-badge/
│   │   │   │   ├── log-viewer/         # Real-time log viewer
│   │   │   │   ├── metric-card/        # Performance metric card
│   │   │   │   ├── progress-chart/     # Progress visualization
│   │   │   │   └── file-upload/
│   │   │   ├── pipes/
│   │   │   └── directives/
│   │   ├── features/
│   │   │   ├── upload/
│   │   │   │   ├── upload.component.*
│   │   │   │   └── components/
│   │   │   ├── tasks/
│   │   │   │   ├── task-list.component.*
│   │   │   │   ├── task-detail.component.*  # With real-time logs
│   │   │   │   └── components/
│   │   │   ├── performance/
│   │   │   │   ├── performance-dashboard.component.*
│   │   │   │   └── components/
│   │   │   │       ├── stats-card/
│   │   │   │       ├── throughput-chart/
│   │   │   │       └── logs-table/
│   │   │   ├── voice-sampling/
│   │   │   │   └── components/
│   │   │   ├── voiceprints/
│   │   │   │   ├── voiceprint-list.component.*
│   │   │   │   ├── voiceprint-detail.component.*
│   │   │   │   └── components/
│   │   │   └── verify/
│   │   │       ├── verify-1to1.component.*
│   │   │       └── identify.component.*
│   │   └── app-routing.module.ts
│   ├── assets/
│   ├── environments/
│   └── styles.scss
├── angular.json
├── package.json
└── proxy.conf.json
```

---

## PHẦN 2: DATABASE DESIGN

### 2.1 Tạo SQLAlchemy Models
- [ ] Tạo base model class
- [ ] Model `Task` (task_id, file_name, mode, phone, status, duration, processing_time, created_at)
- [ ] Model `User` (user_id, phone, full_name, created_at, updated_at)
- [ ] Model `Voiceprint` (voiceprint_id, user_id, embedding_data, sample_count, created_at)
- [ ] Model `Segment` (segment_id, task_id, speaker_label, audio_path, duration, lang, transcript, snr, is_valid)
- [ ] Model `VoiceSample` (sample_id, voiceprint_id, segment_id)
- [ ] Model `PerformanceLog` (cho monitoring & scaling)
- [ ] Model `TaskLog` (cho real-time task processing logs)

**Schema task_logs:**
```sql
CREATE TABLE task_logs (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255),
    level VARCHAR(10),  -- INFO, WARNING, ERROR
    module VARCHAR(50),  -- VAD, Diarization, SNR, ASR, VoiceBio
    message TEXT,
    progress FLOAT,  -- 0-100
    created_at TIMESTAMP DEFAULT NOW()
);
```

### 2.2 Tạo Alembic Migrations
- [ ] Setup alembic
- [ ] Tạo initial migration trên PostgreSQL đã có
- [ ] Tạo indexes cho các trường tìm kiếm (phone, status, created_at)

---

## PHẦN 3: API BACKEND - PYTHON/FASTAPI

### 3.1 Audio Upload Service
**Endpoint: POST /api/v1/audio/upload**
- [ ] Validate file type (.wav, .mp3, .mp4)
- [ ] Validate file size (max 500MB)
- [ ] Upload file lên FSEL Storage Gateway API
- [ ] Parse response: lấy `result` URL từ FSEL
- [ ] Lưu file_url vào database
- [ ] Tạo file_id và trả về response

**FSEL API Integration:**
```
POST https://fsel-gateway-testing-api.fsel.edu.vn/storage-gateway/v1.1/file/Files
Query: isResize=false&isValidEmpty=false&isAddSuffix=true
Header: Content-Type: multipart/form-data
Body: file

Response:
{
  "result": "https://s3-sgn10.fptcloud.com/fsel/Files/...",
  "errorMessages": [],
  "isOK": true,
  "statusCode": 200
}
```

### 3.2 Task Service
**Endpoints:**
- [ ] POST /api/v1/tasks - Tạo task xử lý
- [ ] GET /api/v1/tasks - Lấy danh sách task với pagination, filter
- [ ] GET /api/v1/tasks/{task_id} - Lấy chi tiết task
- [ ] DELETE /api/v1/tasks/{task_id} - Xóa task

**Logic:**
- [ ] Implement pagination
- [ ] Implement filters (status, phone, mode, date range)
- [ ] Implement task status updates

### 3.3 Queue Service (RabbitMQ đã có sẵn)
- [ ] Setup RabbitMQ connection (dùng已有)
- [ ] Create task queue
- [ ] Implement enqueue task
- [ ] Implement worker consume task
- [ ] Cấu hình queue settings (exchange, routing key)

### 3.3.1 Performance Monitoring Service
- [ ] Tạo PerformanceTracker class đo thời gian xử lý
- [ ] Log metrics: processing_time, audio_duration, throughput (sec/audio_sec)
- [ ] Log hardware info: CPU/GPU mode, GPU memory usage
- [ ] Log model info: model_name, model_size
- [ ] Lưu metrics vào database (table performance_logs)
- [ ] API endpoint GET /api/v1/performance/stats - Xem thống kê
- [ ] API endpoint GET /api/v1/performance/logs - Xem logs chi tiết
- [ ] API endpoint GET /api/v1/performance/summary - Tổng hợp hiệu năng

### 3.3.2 WebSocket Service (Real-time Updates)
- [ ] Setup WebSocket connection manager
- [ ] API endpoint WS /api/v1/ws/tasks/{task_id} - Real-time task updates
- [ ] Broadcast task status changes
- [ ] Broadcast task log messages
- [ ] Broadcast progress updates
- [ ] Handle connection/disconnection

**WebSocket Message Format:**
```json
{
  "type": "task_status" | "task_log" | "task_progress" | "task_complete",
  "task_id": "20260421091747-f58914af",
  "data": {
    "status": "Processing",
    "module": "VAD",
    "message": "Đang xử lý VAD...",
    "progress": 25.5,
    "timestamp": "2026-04-21T09:17:47"
  }
}
```

**Metrics cần đo lường:**
| Metric | Mô tả | Đơn vị |
|--------|-------|--------|
| upload_time | Thời gian upload file | giây |
| vad_time | Thời gian VAD xử lý | giây |
| diarization_time | Thời gian tách speaker | giây |
| snr_time | Thời gian tính SNR | giây |
| asr_time | Thời gian transcript | giây |
| voicebio_time | Thời gian tạo voiceprint | giây |
| total_time | Tổng thời gian xử lý | giây |
| audio_duration | Thời lượng audio | giây |
| throughput | Tốc độ xử lý | audio_sec / process_sec |
| device | Thiết bị xử lý | cpu/cuda |
| gpu_memory | GPU memory dùng | MB |
| cpu_usage | CPU usage | % |

**Schema performance_logs:**
```sql
CREATE TABLE performance_logs (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255),
    audio_duration FLOAT,
    upload_time FLOAT,
    vad_time FLOAT,
    diarization_time FLOAT,
    snr_time FLOAT,
    asr_time FLOAT,
    voicebio_time FLOAT,
    total_time FLOAT,
    throughput FLOAT,
    device VARCHAR(10),  -- 'cpu' or 'cuda'
    gpu_memory INT,
    cpu_usage FLOAT,
    model_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
);
```

### 3.4 AI Workers (Priority: Độ chính xác cao, Support GPU/CPU)

**VAD Worker - silero-vad:**
- [ ] Integrate silero-vad model
- [ ] Detect voice segments
- [ ] Remove silence/noise
- [ ] Auto-detect GPU/CPU, log device used
- [ ] Track processing time

**Diarization Worker - pyannote.audio:**
- [ ] Integrate pyannote/speaker-diarization-3.1
- [ ] Setup HuggingFace token
- [ ] Separate speakers
- [ ] Label speakers (Speaker A, B, AGENT, CTM...)
- [ ] Auto-detect GPU/CPU, log device used
- [ ] Track processing time

**SNR Worker:**
- [ ] Calculate SNR score using librosa
- [ ] Validate audio quality (SNR >= 10dB)
- [ ] Track processing time

**ASR Worker - PhoWhisper (Priority: Tiếng Việt chính xác cao):**
- [ ] Integrate PhoWhisper model (large/medium)
- [ ] Generate transcript (vi/en)
- [ ] Detect language auto
- [ ] Support GPU/CPU mode
- [ ] Track processing time
- [ ] Config temperature cho độ chính xác cao

**VoiceBio Worker - speechbrain ECAPA-TDNN:**
- [ ] Integrate speechbrain/spkrec-ecapa-voxceleb
- [ ] Create voiceprint embedding
- [ ] Support GPU/CPU mode
- [ ] Track processing time

**GPU/CPU Auto-Detection Config:**
```python
# Config trong .env
DEVICE=auto  # auto, cpu, cuda
FORCE_CPU=false  # Force dùng CPU

# Auto-detect code
import torch
def get_device():
    if os.getenv("DEVICE") == "cpu":
        return "cpu"
    if os.getenv("DEVICE") == "cuda":
        return "cuda"
    # Auto detect
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"
```

### 3.5 VoiceBio Service
**Endpoints:**
- [ ] POST /api/v1/voiceprints/enroll - Đăng ký voiceprint
- [ ] POST /api/v1/voiceprints/verify - Xác thực 1:1
- [ ] POST /api/v1/voiceprints/identify - Nhận dạng 1:N
- [ ] GET /api/v1/voiceprints - Lấy danh sách voiceprints
- [ ] GET /api/v1/voiceprints/{voiceprint_id} - Chi tiết voiceprint
- [ ] DELETE /api/v1/voiceprints/{voiceprint_id} - Xóa voiceprint

**Logic:**
- [ ] Integrate voice embedding model (speechbrain-ecapa, xvectors)
- [ ] Create voiceprint from selected segments
- [ ] Calculate similarity score
- [ ] Implement matching logic

### 3.6 Export Service
**Endpoint: GET /api/v1/tasks/{task_id}/export**
- [ ] Generate metadata JSON
- [ ] Zip audio files
- [ ] Return download URL

### 3.7 Storage Service (FSEL Gateway API)
- [ ] Setup FSEL API client
- [ ] Implement upload file (POST to FSEL)
- [ ] Implement download/get file URL từ FSEL
- [ ] Implement delete file (nếu FSEL hỗ trợ)
- [ ] Handle FSEL API response & errors

**FSEL Storage Gateway:**
- Endpoint: `https://fsel-gateway-testing-api.fsel.edu.vn/storage-gateway/v1.1/file/Files`
- Upload: POST with multipart/form-data
- Download: GET /file/Files/{file_id}
- Config trong .env: `FSEL_API_URL`, `FSEL_API_KEY` (nếu cần)

**FSEL Upload Response Format:**
```json
{
  "result": "https://s3-sgn10.fptcloud.com/fsel/Files/1717334716195gfg_3553_1777538392216.avif",
  "errorMessages": [],
  "isOK": true,
  "statusCode": 200
}
```

---

## PHẦN 4: WEB FRONTEND - ANGULAR

### 4.1 Core Services
- [ ] ApiService - Base HTTP service
- [ ] TaskService - Task API calls
- [ ] VoiceprintService - Voiceprint API calls
- [ ] UploadService - File upload with progress
- [ ] PerformanceService - Performance metrics API calls
- [ ] WebSocketService - Real-time WebSocket connection
- [ ] AuthService - Authentication (nếu có)

### 4.2 Shared Components
- [ ] AudioPlayerComponent - Play audio segments
- [ ] ProgressBarComponent - Upload/processing progress
- [ ] StatusBadgeComponent - Task status badges
- [ ] TableComponent - Generic data table
- [ ] FileUploadComponent - Drag & drop file upload
- [ ] LogViewerComponent - Display real-time logs
- [ ] MetricCardComponent - Display performance metrics
- [ ] ProgressChartComponent - Visualize processing progress
- [ ] WebSocketService - WebSocket connection service

### 4.3 Upload Feature
- [ ] UploadComponent - Main upload page
- [ ] File validation
- [ ] Upload progress tracking
- [ ] Success/error notifications

### 4.4 Task List Feature
- [ ] TaskListComponent - Task history table
- [ ] Filters (status, phone, mode, date range)
- [ ] Pagination
- [ ] Actions (view, delete, export)
- [ ] Real-time status updates via WebSocket

### 4.5 Task Detail Feature (Real-time)
- [ ] TaskDetailComponent - Task detail page
- [ ] Display task info
- [ ] Display speakers list
- [ ] Display segments with transcript
- [ ] Audio player for each segment
- [ ] Segment selection checkboxes
- [ ] **Real-time log viewer** - Hiển thị logs theo thời gian thực
- [ ] **Progress bar** - Hiển thị tiến trình xử lý
- [ ] **Module status** - Hiển thị trạng thái từng module (VAD, Diarization, ...)
- [ ] WebSocket connection cho live updates

**Real-time Task Detail UI:**
```
┌─────────────────────────────────────────────────────────────┐
│  Task: 20260421091747-f58914af | Status: Processing         │
├─────────────────────────────────────────────────────────────┤
│  Progress: ████████████░░░░░░░░ 35%                         │
├─────────────────────────────────────────────────────────────┤
│  Modules:                                                    │
│  [✓] VAD          (2.3s)                                    │
│  [→] Diarization (processing...)                             │
│  [ ] SNR          (pending)                                  │
│  [ ] ASR          (pending)                                  │
│  [ ] VoiceBio     (pending)                                  │
├─────────────────────────────────────────────────────────────┤
│  Live Logs:                                                  │
│  [09:17:47] INFO    VAD      Started processing             │
│  [09:17:49] INFO    VAD      Completed, found 15 segments   │
│  [09:17:49] INFO    Diarization  Starting speaker separation│
│  [09:17:50] INFO    Diarization  Processing segment 1/15     │
│  ...                                                         │
└─────────────────────────────────────────────────────────────┘
```

### 4.6 Voice Sampling Feature
- [ ] VoiceSamplingComponent - Register voiceprint from segments
- [ ] Select segments for enrollment
- [ ] Input phone and name
- [ ] Preview selected segments
- [ ] Submit enrollment

### 4.7 Performance Dashboard Feature
- [ ] PerformanceDashboardComponent - Performance overview
- [ ] **Performance Stats Cards** - Hiển thị metrics chính
- [ ] **Throughput Chart** - Biểu đồ throughput theo thời gian
- [ ] **Processing Time Chart** - Biểu đồ thời gian xử lý
- [ ] **Device Usage** - CPU/GPU usage indicator
- [ ] **Performance Logs Table** - Bảng logs chi tiết
- [ ] Filters (date range, device, module)
- [ ] Export performance report

**Performance Dashboard UI:**
```
┌─────────────────────────────────────────────────────────────┐
│  Performance Dashboard                                       │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐           │
│  │Avg Time │ │Throughpt│ │GPU Usage│ │CPU Usage│           │
│  │  15.2s  │ │  0.85x  │ │   78%   │ │   45%   │           │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘           │
├─────────────────────────────────────────────────────────────┤
│  Processing Time by Module                                   │
│  [Bar Chart: VAD | Diarization | SNR | ASR | VoiceBio]     │
├─────────────────────────────────────────────────────────────┤
│  Performance Logs:                                           │
│  Task ID      │Module   │Time(s)│Device│Throughput│Date     │
│  ...xxx-af... │VAD      │  2.3  │ CUDA │   0.92   │...      │
│  ...xxx-bc... │ASR      │  8.5  │ CUDA │   0.78   │...      │
└─────────────────────────────────────────────────────────────┘
```

### 4.8 Voiceprint Management Feature

### 4.7 Voiceprint Management Feature
- [ ] VoiceprintListComponent - List all voiceprints
- [ ] Search by phone/name
- [ ] View voiceprint details
- [ ] Add new sample
- [ ] Delete sample
- [ ] Update user info

### 4.9 Voice Verify Feature
- [ ] Verify1to1Component - Verify 1:1
  - Upload test file
  - Select user by phone
  - Display result (score, match/not match)
- [ ] IdentifyComponent - Identify 1:N
  - Upload test file
  - Display Top-N results

---

## PHẦN 5: INTEGRATION & TESTING

### 5.1 API Testing
- [ ] Unit tests cho services
- [ ] Integration tests cho endpoints
- [ ] Test queue processing
- [ ] Test AI workers

### 5.2 Web Testing
- [ ] Unit tests cho components
- [ ] Integration tests cho services
- [ ] E2E tests cho main flows

### 5.3 End-to-End Testing
- [ ] Upload -> Process -> View Result flow
- [ ] Real-time task log updates via WebSocket
- [ ] Enroll voiceprint flow
- [ ] Verify 1:1 flow
- [ ] Identify 1:N flow
- [ ] Performance dashboard display
- [ ] Performance metrics logging

---

## THỨ TỰ THỰC HIỆN ĐỀ XUẤT (CLEAN ARCHITECTURE + TEST FIRST)

### QUY TÁC QUAN TRỌNG:
⚠️ **Làm đến đâu, TEST đến đó, FIX HẾT BUG mới tiếp tục**
⚠️ **Không implement nhiều feature cùng lúc**
⚠️ **Mỗi feature phải pass Unit + Integration + Manual test**

---

### PHASE 1: FOUNDATION - SETUP PROJECT STRUCTURE

#### 1.1 Python API Foundation (2-3 ngày)
**Mục tiêu:** Setup project structure theo Clean Architecture

**Bước 1:** Khởi tạo project
```bash
mkdir smart-voice-api
cd smart-voice-api
python -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlalchemy pydantic alembic psycopg2-binary
```

**Bước 2:** Tạo folder structure (Clean Architecture)
- [ ] Tạo `src/domain/` - entities, value_objects, repositories (interfaces)
- [ ] Tạo `src/application/` - use_cases, dto
- [ ] Tạo `src/infrastructure/` - persistence, external_services, ai, websocket
- [ ] Tạo `src/presentation/` - api, middleware, schemas, dependencies
- [ ] Tạo `tests/` - unit, integration, e2e

**Bước 3:** Config .env
- [ ] Database URL (PostgreSQL已有)
- [ ] RabbitMQ connection已有
- [ ] FSEL API URL
- [ ] GPU/CPU config

**Bước 4:** Setup Alembic
- [ ] Init alembic
- [ ] Config alembic.ini

**TEST SAU BƯỚC NÀY:**
- [ ] Chạy `python -m src.main` → Server start được
- [ ] Test connection đến PostgreSQL
- [ ] Test connection đến RabbitMQ

---

### PHASE 2: DOMAIN LAYER - CORE ENTITIES

#### 2.1 Implement Domain Entities (2-3 ngày)
**Mục tiêu:** Định nghĩa business entities, không phụ thuộc framework

**Feature 1: Task Entity**
- [ ] Tạo `TaskStatus` enum (value object)
- [ ] Tạo `Task` entity (dataclass)
- [ ] Tạo business methods: `is_processing()`, `can_export()`, etc.

**Feature 2: User Entity**
- [ ] Tạo `User` entity
- [ ] Tạo business methods

**Feature 3: Voiceprint Entity**
- [ ] Tạo `Voiceprint` entity
- [ ] Tạo business methods

**Feature 4: Segment Entity**
- [ ] Tạo `Segment` entity
- [ ] Tạo `AudioQuality` value object

**Feature 5: PerformanceLog Entity**
- [ ] Tạo `PerformanceLog` entity
- [ ] Tạo metrics calculation methods

**TEST SAU MỖI FEATURE:**
- [ ] Unit test cho mỗi entity (>80% coverage)
- [ ] Test business methods
- [ ] Test validation logic

---

#### 2.2 Define Repository Interfaces (1 ngày)
**Mục tiêu:** Định nghĩa contracts cho data access

- [ ] `TaskRepository` interface
- [ ] `UserRepository` interface
- [ ] `VoiceprintRepository` interface
- [ ] `PerformanceLogRepository` interface
- [ ] `TaskLogRepository` interface

**TEST:**
- [ ] Test interfaces compile OK
- [ ] Test type hints correct

---

### PHASE 3: INFRASTRUCTURE LAYER - DATA PERSISTENCE

#### 3.1 SQLAlchemy Models (2-3 ngày)
**Mục tiêu:** Implement database models

**Feature 1: TaskModel**
- [ ] Tạo `TaskModel` (SQLAlchemy)
- [ ] Implement `to_entity()` method
- [ ] Implement `from_entity()` method

**Feature 2:** UserModel, VoiceprintModel, SegmentModel, PerformanceLogModel, TaskLogModel

**TEST SAU MỖI FEATURE:**
- [ ] Test model tạo được
- [ ] Test convert entity ↔ model
- [ ] Test model validation

---

#### 3.2 Repository Implementations (3-4 ngày)
**Mục tiêu:** Implement repository interfaces

**Feature 1: SQLAlchemyTaskRepository**
- [ ] Implement `TaskRepository` interface
- [ ] Implement `save()`, `find_by_id()`, `find_all()`, `delete()`
- [ ] Add filters, pagination

**Feature 2:** SQLAlchemyUserRepository, SQLAlchemyVoiceprintRepository, etc.

**TEST SAU MỖI FEATURE:**
- [ ] Integration test với test database
- [ ] Test CRUD operations
- [ ] Test filters, pagination
- [ ] Test transaction rollback

---

#### 3.3 Alembic Migrations (1-2 ngày)
- [ ] Tạo initial migration
- [ ] Run migration trên PostgreSQL已有
- [ ] Test rollback migration

**TEST:**
- [ ] Migration chạy thành công
- [ ] Tables tạo đúng
- [ ] Indexes tạo đúng

---

### PHASE 4: APPLICATION LAYER - USE CASES

#### 4.1 Task Use Cases (3-4 ngày)
**Mục tiêu:** Implement business logic

**Feature 1: CreateTaskUseCase**
- [ ] Implement business logic
- [ ] Validate input
- [ ] Call repository
- [ ] Return DTO

**Feature 2: GetTaskUseCase, ListTasksUseCase, DeleteTaskUseCase, ExportTaskUseCase

**TEST SAU MỖI FEATURE:**
- [ ] Unit test với mock repository
- [ ] Test business validation
- [ ] Test error handling
- [ ] Integration test với real repository

---

#### 4.2 Voiceprint Use Cases (3-4 ngày)
**Feature 1:** EnrollVoiceprintUseCase
**Feature 2:** VerifyVoiceprintUseCase
**Feature 3:** IdentifyVoiceprintUseCase

**TEST:** Unit + Integration

---

#### 4.3 Performance Use Cases (2 ngày)
**Feature 1:** GetPerformanceStatsUseCase
**Feature 2:** GetPerformanceLogsUseCase

**TEST:** Unit + Integration

---

### PHASE 5: INFRASTRUCTURE LAYER - EXTERNAL SERVICES

#### 5.1 FSEL Storage Service (2-3 ngày)
**Feature 1:** Upload file to FSEL
- [ ] Implement FSEL client
- [ ] Implement upload logic
- [ ] Handle response parsing
- [ ] Error handling

**TEST:**
- [ ] Unit test với mocked HTTP client
- [ ] Integration test với FSEL API thật

---

#### 5.2 RabbitMQ Service (2 ngày)
**Feature 1:** Queue client
- [ ] Implement RabbitMQ client
- [ ] Implement enqueue/dequeue
- [ ] Error handling

**TEST:**
- [ ] Integration test với RabbitMQ已有

---

#### 5.3 AI Services (Theo thứ tự)

**Feature 1: VAD Service (2-3 ngày)**
- [ ] Implement silero-vad wrapper
- [ ] GPU/CPU detection
- [ ] Performance tracking

**Feature 2: Diarization Service (2-3 ngày)**
- [ ] Implement pyannote wrapper
- [ ] GPU/CPU detection
- [ ] Performance tracking

**Feature 3: SNR Service (1-2 ngày)**
- [ ] Implement SNR calculation
- [ ] Performance tracking

**Feature 4: ASR Service (3-4 ngày)**
- [ ] Implement PhoWhisper wrapper
- [ ] GPU/CPU detection
- [ ] Performance tracking

**Feature 5: VoiceBio Service (3-4 ngày)**
- [ ] Implement speechbrain wrapper
- [ ] GPU/CPU detection
- [ ] Performance tracking

**TEST SAU MỖI FEATURE:**
- [ ] Unit test với mocked AI models
- [ ] Integration test với AI models thật (nếu có GPU)
- [ ] Test performance tracking

---

### PHASE 6: PRESENTATION LAYER - API

#### 6.1 API Routes (Theo từng feature)

**Feature 1: Upload Audio (2-3 ngày)**
- [ ] POST /api/v1/audio/upload
- [ ] Validate file
- [ ] Call UseCase
- [ ] Return response

**Feature 2: Task Routes (2-3 ngày)**
- [ ] POST /api/v1/tasks
- [ ] GET /api/v1/tasks
- [ ] GET /api/v1/tasks/{task_id}
- [ ] DELETE /api/v1/tasks/{task_id}
- [ ] GET /api/v1/tasks/{task_id}/export

**Feature 3: Voiceprint Routes (2-3 ngày)**

**Feature 4: Performance Routes (1-2 ngày)**

**Feature 5: WebSocket Routes (2-3 ngày)**
- [ ] WS /api/v1/ws/tasks/{task_id}
- [ ] Real-time updates

**TEST SAU MỖI FEATURE:**
- [ ] Unit test cho routes
- [ ] Integration test cho endpoints
- [ ] Test error handling
- [ ] Manual test với Postman/curl

---

### PHASE 7: WEB FRONTEND - ANGULAR CLEAN ARCH

#### 7.1 Angular Foundation (2 ngày)
- [ ] Create Angular project
- [ ] Setup folder structure (Clean Arch)
- [ ] Install dependencies

#### 7.2 Domain Layer - Angular (2-3 ngày)
- [ ] Entities (plain TS classes)
- [ ] Value Objects
- [ ] Repository Interfaces

#### 7.3 Infrastructure Layer - Angular (3-4 ngày)
- [ ] HTTP Repository implementations
- [ ] WebSocket Repository implementation
- [ ] Services

#### 7.4 Application Layer - Angular (3-4 ngày)
- [ ] Use Cases implementation
- [ ] DTOs

#### 7.5 Presentation Layer - Features (Theo thứ tự)

**Feature 1: Upload Page (3-4 ngày)**
- [ ] Upload page component
- [ ] Upload form component
- [ ] Progress component
- [ ] Error handling

**Feature 2: Task List Page (3-4 ngày)**
- [ ] Task list page
- [ ] Task table component
- [ ] Filter component
- [ ] Pagination

**Feature 3: Task Detail Page (4-5 ngày)**
- [ ] Task detail page
- [ ] Real-time log viewer
- [ ] Progress display
- [ ] Segment list

**Feature 4: Performance Dashboard (4-5 ngày)**
- [ ] Dashboard page
- [ ] Stats cards
- [ ] Charts
- [ ] Logs table

**Feature 5-7:** Voice Sampling, Voiceprint Management, Verify (mỗi feature 3-4 ngày)

**TEST SAU MỖI FEATURE:**
- [ ] Unit test cho components
- [ ] Unit test cho use cases
- [ ] Integration test cho repositories
- [ ] Manual test browser

---

### PHASE 8: END-TO-END TESTING

- [ ] Upload → Process → View Result
- [ ] Enroll voiceprint
- [ ] Verify 1:1
- [ ] Identify 1:N
- [ ] Performance dashboard
- [ ] Real-time updates

---

### PHASE 9: BUG FIXES & REFACTORING

- [ ] Fix tất cả bugs
- [ ] Refactor nếu cần
- [ ] Optimize performance

---

### PHASE 10: DEPLOYMENT

- [ ] Dockerize API
- [ ] Dockerize Web
- [ ] Deploy setup

---

## GHI CHÚ

**Dependencies cần cài đặt:**

Python API:
- **Core:** fastapi, uvicorn, sqlalchemy, pydantic, alembic
- **Database:** psycopg2-binary (PostgreSQL driver)
- **Queue:** pika/celery (RabbitMQ client)
- **Storage:** httpx/aiohttp (FSEL API calls)
- **AI Core:** torch, torchaudio, transformers
- **VAD:** silero-vad (qua torch hub)
- **Diarization:** pyannote.audio, huggingface-hub
- **ASR:** phowhisper (hoặc openai-whisper)
- **VoiceBio:** speechbrain
- **Audio Processing:** librosa, soundfile, pydub
- **Monitoring:** psutil (CPU/memory), nvidia-ml-py3 (GPU monitoring)

Angular Web:
- @angular/core, @angular/material
- rxjs, lodash-es
- ngx-file-drop, ngx-audio-player
- @angular-architects/module-boundaries (optional)
- rxjs-websockets / socket.io-client
- chart.js / ngx-charts (cho performance dashboard)

**External Services (đã có sẵn):**
- PostgreSQL 14+ (đã có)
- RabbitMQ (đã có)
- FSEL Storage Gateway API (đã có)

**AI Models (HuggingFace):**
- silero-vad: snakers4/silero-vad
- pyannote: pyannote/speaker-diarization-3.1
- PhoWhisper: vinai/phowhare-v2 (hoặc model khác)

---

## TỔNG HỢP QUYẾT ĐỊNH KỸ THUẬT

### Yêu cầu đã xác nhận:
| Yêu cầu | Quyết định |
|---------|------------|
| **Database** | PostgreSQL (đã có sẵn) |
| **Queue** | RabbitMQ (đã có sẵn) |
| **Storage** | FSEL Storage Gateway API |
| **GPU/CPU** | Auto-detect, hỗ trợ cả 2 mode |
| **ASR Model** | PhoWhisper (độ chính xác cao tiếng Việt) |
| **Priority** | Độ chính xác cao hơn tốc độ |
| **Monitoring** | Đo lường performance để scale |

### AI Stack đã chọn:
| Module | Công nghệ | Lý do |
|--------|-----------|-------|
| **VAD** | silero-vad | Chính xác cao, nhẹ, real-time |
| **Diarization** | pyannote.audio 3.1 | State-of-the-art, đã có HF token |
| **ASR** | PhoWhisper | Tối ưu tiếng Việt, độ chính xác cao |
| **VoiceBio** | speechbrain ECAPA-TDNN | State-of-the-art verification |

### Performance Metrics:
- Đo thời gian xử lý từng module (VAD, Diarization, SNR, ASR, VoiceBio)
- Đo throughput (audio_sec / process_sec)
- Log device (CPU/GPU), GPU memory, CPU usage
- Lưu vào DB để phân tích và scaling

### FSEL API Integration:
```
POST https://fsel-gateway-testing-api.fsel.edu.vn/storage-gateway/v1.1/file/Files
Query: ?isResize=false&isValidEmpty=false&isAddSuffix=true
Response: {"result": "S3_URL", "isOK": true}
```

### API Endpoints Summary:
**Audio & Tasks:**
- POST /api/v1/audio/upload - Upload file
- POST /api/v1/tasks - Tạo task
- GET /api/v1/tasks - List tasks (with filters)
- GET /api/v1/tasks/{task_id} - Chi tiết task
- DELETE /api/v1/tasks/{task_id} - Xóa task
- GET /api/v1/tasks/{task_id}/export - Export kết quả

**Voiceprints:**
- POST /api/v1/voiceprints/enroll - Đăng ký voiceprint
- POST /api/v1/voiceprints/verify - Verify 1:1
- POST /api/v1/voiceprints/identify - Identify 1:N
- GET /api/v1/voiceprints - List voiceprints
- GET /api/v1/voiceprints/{voiceprint_id} - Chi tiết voiceprint
- DELETE /api/v1/voiceprints/{voiceprint_id} - Xóa voiceprint

**Performance (Mới):**
- GET /api/v1/performance/stats - Thống kê hiệu năng
- GET /api/v1/performance/logs - Logs chi tiết (with pagination)
- GET /api/v1/performance/summary - Tổng hợp hiệu năng
- GET /api/v1/performance/charts - Data cho charts

**WebSocket (Mới - Real-time):**
- WS /api/v1/ws/tasks/{task_id} - Real-time task updates
  - Events: task_status, task_log, task_progress, task_complete

### Web Features Summary:
| Feature | Mô tả | Real-time |
|---------|-------|-----------|
| Upload | Upload file audio/video | ❌ |
| Task List | Danh sách tasks | ✅ (status updates) |
| Task Detail | Chi tiết task | ✅ (logs + progress) |
| Performance Dashboard | Thống kê hiệu năng | ✅ (live metrics) |
| Voice Sampling | Đăng ký voiceprint | ❌ |
| Voiceprint Management | Quản lý voiceprints | ❌ |
| Verify 1:1 | Xác thực giọng nói | ❌ |
| Identify 1:N | Tìm kiếm giọng nói | ❌ |

---

## TIÊU CHÍ HOÀN THÀNH

- [ ] Tất cả API endpoints hoạt động
- [ ] Tất cả web screens hoàn thiện
- [ ] Test suite pass
- [ ] Documentation hoàn chỉnh
- [ ] Deployment ready
