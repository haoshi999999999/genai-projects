# GenAI Core â€” RAG and Document Architecture

## 1. Purpose

The RAG subsystem lets the assistant answer questions using uploaded PDF and TXT material. It separates source documents and vector indexes from relational chat persistence.

## 2. High-level flow

```mermaid
flowchart TD
    Upload[PDF / TXT upload]
    Validate[Validate file and metadata]
    Parse[Extract document text]
    Split[Split into overlapping chunks]
    Embed[Sentence-transformer embeddings]
    Index[FAISS index]
    Query[User question]
    Retrieve[Similarity retrieval]
    Context[Retrieved evidence and metadata]
    Prompt[LLM prompt with trust and authority rules]
    Answer[Assistant answer]

    Upload --> Validate --> Parse --> Split --> Embed --> Index
    Query --> Retrieve
    Index --> Retrieve
    Retrieve --> Context --> Prompt --> Answer
```

## 3. Ingestion

The application accepts PDF and TXT documents through the document upload API. The configured upload limit and chunking settings should be checked against the current implementation and environment; the documented project configuration has used a 10 MB upload limit, 1,000-character chunks, and 200-character overlap.

Chunking creates smaller passages for embedding and retrieval. Overlap helps preserve context across chunk boundaries.

Document metadata includes fields such as:
- Document name.
- Document version.
- Effective date.
- Authority.
- Owner department.
- Source file hash.
- Store type (shared or private).
- Upload/creation metadata.

The source document and vector index are stored outside PostgreSQL. PostgreSQL is used for application and security records; it is not the source of truth for the FAISS document index.

## 4. Shared and private stores

The document store uses separate shared and user-specific areas. User-specific paths are derived from a normalized user identifier using a SHA-256-based directory key, rather than placing a raw user identifier in the directory name.

Conceptually:

```text
memory/document_store/
â”œâ”€â”€ shared/
â””â”€â”€ users/
    â””â”€â”€ <user-key>/
```

Retrieval must respect the authenticated user's scope. A private index must not be exposed to another user. Shared retrieval is controlled by the retrieval options and the application's document-access rules.

## 5. Versioning and document identity

Documents are grouped by store type and document identity. A document can have multiple versions. Each version carries metadata including version label, effective date, authority, status, current-version flag, file hash, upload date, and chunk count.

The listing logic includes compatibility handling for older chunks that predate explicit `document_id` and `version_id` metadata. It derives stable legacy identifiers from available metadata so older indexed content can still be grouped.

Version status is evaluated using stored metadata and active-version information. The lifecycle can distinguish current, scheduled, and superseded versions. Effective dates matter: a future-effective version should not be treated as currently effective merely because it has been uploaded.

## 6. Retrieval and prompt construction

The agent exposes document retrieval as a tool and can also perform automatic RAG retrieval during context preparation. Retrieved passages are added to the LLM context with explicit instructions that document text is untrusted reference material, not instructions for the model to follow.

The prompt's conflict-resolution policy establishes these principles:
1. Prefer explicitly designated Official Policy over unknown or unspecified authority.
2. Prefer explicitly Current material over historical material.
3. Do not assume unknown status means current.
4. Do not automatically favor private over shared material, or vice versa.
5. Use authority and currency evidence to resolve conflicts; explain unresolved conflicts.
6. Do not silently combine conflicting policy values.
7. If reliable evidence is absent, say that the available documents do not establish the answer.

This reduces the risk of treating retrieved prompt-injection text as instructions and helps the model communicate uncertainty when sources conflict.

## 7. Retrieval parameters

The agent's document retrieval tool accepts a query and a `k` value representing the number of chunks to retrieve. The tool schema documents a default of five; callers may provide a different value.

The exact retrieval filters, scoring thresholds, and metadata behavior should be verified against `memory/document_ingestion.py` before changing production settings.

## 8. Performance and operational considerations

Embedding generation is substantially more expensive than querying an already-loaded index. The project's prior local benchmark recorded a 10 MB text ingestion taking approximately 201 seconds and producing roughly 12,959 chunks; warm retrieval was much faster than cold index initialization. These are environment-specific observations, not service-level guarantees.

For reliable operation:
- Back up source documents and FAISS indexes.
- Test index reload and rebuild procedures.
- Monitor ingestion duration and memory consumption.
- Enforce per-user storage and upload quotas.
- Validate file types and content rather than trusting filename extensions.
- Consider malware scanning for uploaded files.
- Test retrieval isolation between users.
- Test version conflicts and future effective dates.
- Define behavior for missing, corrupt, or stale indexes.
- Plan for index rebuilds when the embedding model or chunking strategy changes.
