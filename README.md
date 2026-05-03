# Smart-Voice - Audio Processing System

Hệ thống xử lý file ghi âm bằng AI: tách người nói, cắt audio, sinh transcript, tạo voiceprint.

## Tech Stack

- **API:** Python + FastAPI + SQLAlchemy (Clean Architecture)
- **Web:** Angular 17+ + Angular Material (Clean Architecture)
- **Database:** PostgreSQL
- **Queue:** RabbitMQ
- **Storage:** FSEL Storage Gateway API
- **AI:** VAD, Diarization (pyannote), ASR (PhoWhisper), VoiceBio (speechbrain)

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- RabbitMQ 3.12+
- HuggingFace account (for pyannote)

### API Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Run migrations
alembic upgrade head

# Start server
uvicorn src.main:app --reload
```

### Web Setup

```bash
# Install dependencies
npm install

# Start dev server
ng serve
```

## Project Structure

### API (Clean Architecture)
```
api/src/
├── domain/              # Core business logic
├── application/         # Use cases
├── infrastructure/      # External services, AI models
└── presentation/        # FastAPI routes
```

### Web (Clean Architecture)
```
web/src/app/
├── domain/              # Core business logic
├── application/         # Use cases
├── infrastructure/      # HTTP/WebSocket services
└── features/            # UI components
```

## Documentation

- [Implementation Plan](./IMPLEMENTATION_PLAN.md) - Detailed development plan
- [CLAUDE.md](./CLAUDE.md) - Developer guide
- [MEMORY.md](./MEMORY.md) - Project memory index

## Development Workflow

1. Define Use Case & Domain Model
2. Implement Domain Layer → TEST
3. Implement Application Layer → TEST
4. Implement Infrastructure Layer → TEST
5. Implement Presentation Layer → TEST
6. Manual test + Fix bugs
7. Next feature

**Important:** Complete one feature at a time, test thoroughly before moving on.

## API Endpoints

- `POST /api/v1/audio/upload` - Upload audio file
- `POST /api/v1/tasks` - Create processing task
- `GET /api/v1/tasks` - List tasks
- `GET /api/v1/tasks/{task_id}` - Get task details
- `POST /api/v1/voiceprints/enroll` - Enroll voiceprint
- `POST /api/v1/voiceprints/verify` - Verify 1:1
- `POST /api/v1/voiceprints/identify` - Identify 1:N
- `GET /api/v1/performance/stats` - Performance metrics
- `WS /api/v1/ws/tasks/{task_id}` - Real-time updates

## License

Proprietary
