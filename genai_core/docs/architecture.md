# GenAI Core â€” Application Architecture

## 1. System overview

GenAI Core is organized around a React browser application, a FastAPI backend, an agent orchestration layer, PostgreSQL persistence, and a separate document retrieval subsystem.

```mermaid
flowchart TB
    Browser[Browser]
    FE[React / TypeScript / Vite]
    API[FastAPI application]
    Auth[Authentication and authorization]
    Agent[Agent class]
    LLM[LLM chat-completions provider]
    Tools[Tool registry]
    RAG[Document ingestion and retrieval]
    Vector[(FAISS indexes)]
    Files[Document files]
    DB[(PostgreSQL)]

    Browser --> FE
    FE -->|JSON API requests| API
    API --> Auth
    API --> Agent
    Agent --> LLM
    Agent --> Tools
    Agent --> RAG
    RAG --> Vector
    RAG --> Files
    API --> DB
```

## 2. Frontend

The frontend is a React and TypeScript application built with Vite. React Router provides page navigation. The inspected page structure includes chat, documents, login, registration, settings, administration, and SSO callback pages.

`frontend/src/services/api.ts` centralizes calls to the backend and adds the authorization headers used by authenticated requests.

The Chat page:
1. Loads the user's conversation list.
2. Creates a session when the user starts a new chat.
3. Loads messages for a selected session.
4. Sends a message through `sendMessage(sessionId, content)`.
5. Displays the returned assistant reply and refreshes the session list.

The Chat page currently calls `POST /message/send`. It does not currently consume the backend SSE endpoint.

## 3. FastAPI backend

`server.py` creates the FastAPI application, configures middleware such as CORS, defines core routes, and registers feature routers.

The separately registered routers include:
- User administration.
- MFA.
- Passkeys.
- SSO.
- Password setup.
- Emergency recovery.

Authenticated routes use dependencies such as `get_current_user`; administrator-only operations additionally use an administrator dependency. Session access is checked against the authenticated user.

### Main chat request/response path

```mermaid
sequenceDiagram
    participant UI as React ChatPage
    participant API as FastAPI
    participant DB as PostgreSQL
    participant A as Agent
    participant L as LLM / Tools

    UI->>API: POST /message/send {session_id, content}
    API->>API: Validate JWT and resolve current user
    API->>DB: Verify session ownership
    API->>DB: Insert user message
    API->>A: await agent.run(user_id, agent_session_id, content)
    A->>L: LLM request and optional tool calls
    L-->>A: Tool results / answer
    A-->>API: Assistant reply
    API->>DB: Insert assistant message and update title
    API-->>UI: {reply: "..."}
```

The backend persists the user message before invoking the agent, then persists the assistant response after agent execution. The endpoint returns a JSON object containing `reply`.

## 4. Agent orchestration

The active agent implementation is `agent/agent.py`. The `Agent` class is initialized with an LLM client and constructs:
- `MultiUserMemory` for short- and long-term user memory operations.
- `SemanticMemory`.
- Hugging Face sentence-transformer embeddings.
- `DocumentIngestion`, configured with `DOCUMENT_STORE_PATH`.
- In-memory session and history dictionaries.
- A tool registry and tool schemas.
- A maximum of three tool-selection iterations.

The tool registry includes math, web search, time, and echo tools. Document retrieval is also represented in the LLM tool schema and is handled by the document retrieval path.

The shared `_run_tool_loop()` method is used by both `run()` and `stream_events()`. It prepares context, asks the LLM whether a tool is needed, executes selected tools, and builds the final response context.

The older `agent/router.py` and `agent/tool_chain.py` files are not part of the active call path identified in the source-reference inspection. Treat them as legacy/supporting modules unless future code explicitly wires them into the application.

## 5. Chat modes

### Non-streaming

`POST /message/send` calls `agent.run(...)` and returns a JSON response. This is the path currently used by the React Chat page.

### Streaming

`POST /stream` returns a FastAPI `StreamingResponse` with media type `text/event-stream`. The agent's `stream_events()` method emits structured events such as status, token, done, and error. This is a backend capability; the inspected frontend does not currently consume it.

## 6. Persistence boundaries

| Data | Primary persistence |
|---|---|
| Users, roles, sessions, messages, authentication records | PostgreSQL |
| Document vectors and retrieval index data | FAISS under the configured document-store path |
| Uploaded source documents | Document-store filesystem layout |
| Agent session state | In-memory agent dictionaries during process lifetime |
| Multi-user memory | JSON-backed memory component, subject to its configured path |

Do not assume all agent context is stored in PostgreSQL. The relational chat history and the agent's in-process state are distinct concerns.

## 7. Operational considerations

The in-memory agent state is process-local. A process restart or multiple backend workers can affect continuity unless state is reconstructed or shared through a durable/shared mechanism. Validate this behavior before scaling horizontally.

FAISS persistence and filesystem document storage also require explicit backup, restore, and multi-instance design. PostgreSQL backups alone do not necessarily protect the document index or source files.
