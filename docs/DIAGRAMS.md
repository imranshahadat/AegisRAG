# Diagrams (Mermaid)

## Architecture Diagram

```mermaid
flowchart TB
    Client[Client / API] --> App[Application Services]
    App -->|port| ILLM[ILLMProvider]
    App -->|port| IEmb[EmbeddingProvider]
    App -->|port| IVS[VectorStore]
    ILLM --> GW[LLMGateway]
    GW -->|retry + fallback| P1[OpenAI]
    GW --> P2[Gemini]
    GW --> P3[Anthropic]
    GW --> P4[OpenRouter]
    IEmb --> E1[Cohere]
    IEmb --> E2[OpenAI Embed]
    IVS --> V1[Qdrant]
    IVS --> V2[Pinecone]
    App --> DB[(PostgreSQL)]
    App --> RD[(Redis)]
    SRC[S3 / GDrive / SharePoint / LocalFS] --> App
```

## Sequence Diagram — RAG Query

```mermaid
sequenceDiagram
    participant C as Client
    participant A as RAGService
    participant V as VectorStore
    participant G as LLMGateway
    participant P as LLM Provider

    C->>A: query("What is X?")
    A->>V: retrieve(embed(query), top_k=5)
    V-->>A: chunks[]
    A->>G: complete(LLMRequest(messages=[system, user+context]))
    G->>P: POST /chat/completions
    alt Success
        P-->>G: response
        G-->>A: Completion
    else Rate Limit / Timeout
        G->>G: sleep(backoff * 2^n)
        G->>P: retry
        P-->>G: response
        G-->>A: Completion
    else Auth Error
        G->>G: skip to fallback
        G->>P: fallback provider
        P-->>G: response
        G-->>A: Completion
    end
    A-->>C: answer + citations
```

## ER Diagram

```mermaid
erDiagram
    DOCUMENT {
        uuid id PK
        str title
        str source_type
        str source_uri
        json metadata
        ts created_at
    }
    CHUNK {
        uuid id PK
        uuid document_id FK
        int chunk_index
        text content
        vector embedding
        int token_count
    }
    QUERY_LOG {
        uuid id PK
        text query
        text answer
        str llm_provider
        str llm_model
        int tokens_used
        float latency_ms
        ts created_at
    }
    DOCUMENT ||--o{ CHUNK : "contains"
    QUERY_LOG }o--o{ CHUNK : "retrieved"
```

## Class Diagram

```mermaid
classDiagram
    class ILLMProvider {
        <<abstract>>
        +name: str
        +complete(request: LLMRequest) LLMResponse
        +stream(request: LLMRequest) AsyncIterator[StreamChunk]
        +close() None
        +health_check() bool
    }
    class LLMRequest {
        +messages: tuple[Message, ...]
        +model: str | None
        +temperature: float | None
        +max_tokens: int | None
        +tools: list[dict] | None
        +simple(prompt, system) LLMRequest$     }
    class LLMResponse {
        <<frozen dataclass>>
        +text: str
        +provider: str
        +model: str
        +usage: TokenUsage
        +finish_reason: FinishReason
        +latency_ms: float
    }
    class Completion {
        <<frozen dataclass>>
        +raw: dict | None
    }
    class LLMGateway {
        -_primary: ILLMProvider
        -_fallbacks: list[ILLMProvider]
        +complete(request) Completion
        +stream(request) AsyncIterator
        +close() None
    }
    class LLMErrorMapper {
        +map(provider, exc) LLMError$     }
    ILLMProvider <|-- Completion
    ILLMProvider <|-- OpenAIProvider
    ILLMProvider <|-- GeminiProvider
    ILLMProvider <|-- AnthropicProvider
    LLMGateway --> ILLMProvider : "orchestrates"
    LLMGateway ..> LLMErrorMapper : "uses"
```
