# Smart-Voice Project - Developer Guide

## Project Overview
Hệ thống xử lý file ghi âm bằng AI: tách người nói, cắt audio, sinh transcript, tạo voiceprint.

**Tech Stack:**
- **API:** Python + FastAPI + SQLAlchemy + PostgreSQL (Clean Architecture)
- **Web:** Angular 17+ + Angular Material (Clean Architecture)
- **Queue:** RabbitMQ (đã có sẵn)
- **Storage:** FSEL Storage Gateway API (đã có sẵn)
- **AI:** VAD (silero-vad), Diarization (pyannote), ASR (PhoWhisper), VoiceBio (speechbrain)

---

## CLEAN ARCHITECTURE - QUAN TRỌNG

### Python API Structure (4 Layers)
```
src/
├── domain/              # DOMAIN LAYER (Core Business) - No dependencies
│   ├── entities/        # Pure Python dataclasses
│   ├── value_objects/   # Value Objects (enums, validations)
│   └── repositories/    # Repository Interfaces (Ports)
├── application/         # APPLICATION LAYER (Use Cases)
│   ├── use_cases/       # Business logic, gọi repositories qua interfaces
│   └── dto/             # Data Transfer Objects
├── infrastructure/      # INFRASTRUCTURE LAYER (Details)
│   ├── persistence/     # SQLAlchemy models, repository implementations
│   ├── external_services/  # FSEL API, RabbitMQ
│   ├── ai/              # AI model wrappers (VAD, Diarization, ASR, VoiceBio)
│   └── websocket/       # WebSocket implementation
└── presentation/        # PRESENTATION LAYER (API)
    └── api/             # FastAPI routes, schemas
```

### Angular Web Structure (4 Layers)
```
app/
├── domain/              # DOMAIN LAYER (Core Business)
│   ├── entities/        # Plain TypeScript classes
│   ├── value-objects/   # Value Objects
│   ├── repositories/    # Repository Interfaces (Ports)
│   └── use-cases/       # Use Cases (Application Logic)
├── infrastructure/      # INFRASTRUCTURE LAYER (Details)
│   └── repositories/    # HTTP/WebSocket implementations (Adapters)
├── shared/              # SHARED LAYER (UI Components)
│   └── components/      # Reusable components
└── features/            # PRESENTATION LAYER (Feature Modules)
    └── [feature-name]/  # Feature components, pages
```

---

## CODING RULES

### Python API Rules
1. **Domain Entities:** KHÔNG import SQLAlchemy, FastAPI, any framework
2. **Use Cases:** Chỉ gọi repositories qua interfaces, không gọi trực tiếp infrastructure
3. **API Routes:** Chỉ gọi Use Cases, KHÔNG chứa business logic
4. **Dependency Injection:** Sử dụng dependency injection pattern

### Angular Web Rules
1. **Domain Entities:** Plain TypeScript classes, KHÔNG inject Angular services
2. **Use Cases:** Chỉ gọi repositories qua interfaces
3. **Components:** Chỉ gọi Use Cases, KHÔNG gọi HTTP services trực tiếp
4. **Services:** Infrastructure layer implement interfaces từ domain

---

## DEVELOPMENT WORKFLOW (QUAN TRỌNG)

```
Feature Flow:
1. Define Use Case & Domain Model
2. Implement Domain Layer → TEST (>80% coverage)
3. Implement Application Layer → TEST
4. Implement Infrastructure Layer → TEST
5. Implement Presentation Layer → TEST
6. MANUAL TEST + FIX ALL BUGS
7. → Next feature (không làm nhiều feature cùng lúc)
```

### Definition of Done (mỗi feature)
- [ ] Code theo Clean Architecture
- [ ] Unit tests pass (>80% coverage)
- [ ] Integration tests pass
- [ ] Manual test qua các scenarios
- [ ] Không còn bugs P0, P1

---

## EXTERNAL SERVICES CONFIG

### PostgreSQL (đã có)
- Connection string trong `.env`

### RabbitMQ (đã có)
- Connection config trong `src/infrastructure/external_services/rabbitmq/`

### FSEL Storage Gateway API
```
POST https://fsel-gateway-testing-api.fsel.edu.vn/storage-gateway/v1.1/file/Files
Query: ?isResize=false&isValidEmpty=false&isAddSuffix=true
Response: {"result": "S3_URL", "isOK": true, "statusCode": 200}
```

---

## AI MODELS CONFIG

### GPU/CPU Auto-Detection
```python
# Config trong .env
DEVICE=auto  # auto, cpu, cuda
FORCE_CPU=false

import torch
def get_device():
    if os.getenv("DEVICE") == "cpu":
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"
```

### AI Stack
| Module | Model | HuggingFace |
|--------|-------|-------------|
| VAD | silero-vad | snakers4/silero-vad |
| Diarization | pyannote 3.1 | pyannote/speaker-diarization-3.1 |
| ASR | PhoWhisper | vinai/phowhare-v2 |
| VoiceBio | ECAPA-TDNN | speechbrain/spkrec-ecapa-voxceleb |

---

## API ENDPOINTS

### Audio & Tasks
- POST /api/v1/audio/upload
- POST /api/v1/tasks
- GET /api/v1/tasks
- GET /api/v1/tasks/{task_id}
- DELETE /api/v1/tasks/{task_id}
- GET /api/v1/tasks/{task_id}/export

### Voiceprints
- POST /api/v1/voiceprints/enroll
- POST /api/v1/voiceprints/verify
- POST /api/v1/voiceprints/identify
- GET /api/v1/voiceprints
- GET /api/v1/voiceprints/{voiceprint_id}
- DELETE /api/v1/voiceprints/{voiceprint_id}

### Performance
- GET /api/v1/performance/stats
- GET /api/v1/performance/logs
- GET /api/v1/performance/summary

### WebSocket
- WS /api/v1/ws/tasks/{task_id} - Real-time task updates

---

## TESTING

### Python Tests
```bash
# Unit tests
pytest tests/unit/ -v --cov=src --cov-report=html

# Integration tests
pytest tests/integration/ -v

# All tests
pytest tests/ -v
```

### Angular Tests
```bash
# Unit tests
ng test

# E2E tests
ng e2e
```

---

## FILE STRUCTURE REFERENCE

Xem chi tiết tại [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)

---

## COMMANDS

### API
```bash
# Run dev server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Run migrations
alembic upgrade head

# Create migration
alembic revision --autogenerate -m "description"
```

### Web
```bash
# Run dev server
ng serve

# Build prod
ng build --configuration production
```
