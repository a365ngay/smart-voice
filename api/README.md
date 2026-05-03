# Smart-Voice API

FastAPI backend scaffold for Smart-Voice, organized by Clean Architecture.

## Run Locally

```bash
cd api
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
python -m src.main
```

Health check:

```bash
curl http://localhost:8000/api/v1/health
```

## Tests

```bash
cd api
pytest
```

Coverage, after installing dev dependencies:

```bash
python -m pytest --cov=src --cov-report=term-missing
```
