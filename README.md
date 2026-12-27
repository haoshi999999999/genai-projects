# GenAI Core

GenAI Core is a full-stack generative AI application that combines conversational AI, retrieval-augmented generation (RAG), document lifecycle management, and enterprise-oriented authentication and access controls.

The project demonstrates how an AI application can bring together an interactive web client, an API backend, LLM tool orchestration, private and shared document retrieval, relational persistence, and multiple authentication methods.

## Highlights

- **Conversational AI** with configurable response personas and LLM tool calling.
- **RAG document search** over uploaded PDF and TXT files using sentence-transformer embeddings and FAISS.
- **Document lifecycle management** with metadata, version tracking, effective dates, authority levels, and shared/private scopes.
- **User and conversation isolation** enforced through authenticated API access and session ownership checks.
- **Enterprise-oriented security** including JWT authentication, role-based access control (RBAC), OpenID Connect SSO, TOTP MFA, recovery codes, and WebAuthn passkeys.
- **Multilingual interface** with English, Simplified Chinese, Traditional Chinese, German, French, and Russian UI translations.
- **Async API and persistence** using FastAPI, SQLAlchemy, and PostgreSQL.

## Architecture at a glance

```mermaid
flowchart LR
    U[User] --> FE[React + TypeScript + Vite]
    FE -->|HTTPS / JSON| API[FastAPI]
    API --> AUTH[JWT / RBAC / SSO / MFA / Passkeys]
    API --> AGENT[Agent orchestration]
    AGENT --> LLM[LLM provider]
    AGENT --> TOOLS[Tools]
    AGENT --> RAG[Document retrieval]
    RAG --> FAISS[(FAISS indexes)]
    RAG --> EMB[Sentence-transformer embeddings]
    API --> DB[(PostgreSQL)]
    API --> STORE[Document files and metadata]
```

For more detail, see:
- [Application architecture](genai_core/docs/architecture.md)
- [RAG architecture](genai_core/docs/rag-architecture.md)
- [Authentication and security](genai_core/docs/authentication-security.md)
- [Database design](genai_core/docs/database-design.md)

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, React Router |
| Backend API | Python, FastAPI |
| Persistence | PostgreSQL, SQLAlchemy async, Alembic |
| LLM integration | Groq-compatible chat completions API |
| Agent tools | Function/tool calling for math, web search, time, echo, and document retrieval |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector search | FAISS |
| Authentication | JWT, Argon2/password verification, Keycloak OIDC integration, TOTP, WebAuthn |
| Supporting services | Redis for rate limiting; Keycloak for local OIDC development |

Exact dependency versions are maintained in `genai_core/requirements.txt` and `genai_core/frontend/package.json`.

## Repository layout

```text
genai-projects/
|-- README.md
`-- genai_core/
    |-- server.py
    |-- agent/
    |-- auth.py
    |-- db/
    |-- alembic/
    |-- memory/
    |-- mfa/
    |-- passkeys/
    |-- sso/
    |-- users/
    |-- tests/
    |-- frontend/
    |-- infra/
    |-- scripts/
    |-- requirements.txt
    `-- docs/
```

Some directories and modules have legacy or supporting responsibilities; the active application flow is described in the architecture documents.

## Local development

### Prerequisites

- Python version compatible with the pinned backend dependencies.
- Node.js version compatible with the pinned frontend dependencies and Vite.
- PostgreSQL.
- Redis if Redis-backed rate limiting is enabled.
- A Groq API key or other configured LLM provider credentials.
- Keycloak only when testing the OIDC SSO integration locally.

### Backend setup

From the repository root:

```powershell
cd .\genai_core

# Create and activate a virtual environment if one does not exist.
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install backend dependencies.
python -m pip install -r .\requirements.txt

# Create your local environment file from the example.
Copy-Item .\.env.example .\.env
```

Edit `.env` with local values. At minimum, configure the database connection, LLM API key, and a strong JWT secret. Configure Redis, SSO, and passkey settings according to the features being tested. Never commit `.env` or real credentials.

Apply database migrations:

```powershell
alembic upgrade head
```

Start the API:

```powershell
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend setup

In another terminal, from the repository root:

```powershell
cd .\genai_core\frontend
npm install
npm run dev
```

The local Vite development server commonly runs at `http://localhost:5173`. The frontend API base URL is configured through the Vite environment files.

## Main API capabilities

The backend includes endpoints for:
- Registration and login, including MFA completion.
- Login-policy discovery.
- Session creation, listing, and message retrieval.
- Non-streaming chat through `POST /message/send`.
- SSE streaming through `POST /stream`.
- Document upload and listing.
- User administration, MFA, passkeys, SSO, password setup, and emergency recovery through separately registered routers.

**Current frontend behavior:** the Chat page uses the non-streaming `POST /message/send` API. The backend also exposes an SSE streaming endpoint, but the inspected frontend source does not currently call it.

## Tests and validation

From `genai_core` with the project virtual environment active:

```powershell
python -m pytest -q
```

Frontend checks:

```powershell
cd .\frontend
npx tsc --noEmit
npm run build
```

Use the actual test and build results from your current checkout when reporting project status.

## Security and deployment notes

This repository is a development/demo application, not a claim of production certification. Before production deployment, review at least:
- Secret management and key rotation.
- TLS, trusted proxy, CORS, cookie, and browser-origin configuration.
- Database backup, restore, migration, and retention procedures.
- Redis availability and rate-limit behavior.
- FAISS persistence, backup, rebuild, and multi-instance consistency.
- File upload validation, malware scanning, storage permissions, and quotas.
- Audit-log retention, monitoring, alerting, and incident response.
- Load testing, concurrency behavior, and external-provider failure handling.

See [Authentication and security](genai_core/docs/authentication-security.md) for implemented controls and additional hardening considerations.
