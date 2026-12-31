# ShopEase AI service

The support chatbot of the ShopEase store. Part 1, in progress, answers customer questions about the store's policies (returns and refunds, cancellation, cash on delivery, shipping, FAQ) from uploaded documents, and returns the passages it used. Later parts add order tools, a multi-agent supervisor and more: see the [roadmap](#roadmap).

The rules for changing the code are in [CLAUDE.md](CLAUDE.md).

It is built with Python 3.12, FastAPI, LangChain and LangGraph, OpenAI models, PostgreSQL with pgvector, and Celery with Redis. The SQL is written by hand with asyncpg. There is no ORM.

## What works today

- **Upload policy documents:** PDF, DOCX, TXT or CSV, up to 20 MB. A background worker splits each one into chunks, embeds them with OpenAI and stores them in Postgres. The same file can't be uploaded twice.
- **Ask a question:** hybrid retrieval picks the 5 best chunks. It combines vector search and full-text search with Reciprocal Rank Fusion (RRF), drops duplicates and lets an LLM rerank the rest. The answer model then replies from those chunks only.
- **Filter by policy type:** a document gets a `doc_type` at upload, and a question can be limited to one type.
- **Follow-up questions:** each question and answer is saved in `messages`. The next question in the same conversation sees the recent messages word for word and a summary of the older ones, so a follow-up like "and for COD orders?" is rewritten into a standalone question before retrieval.
- **Orders:** a supervisor agent sends each question to the policy agent, the order agent or both. The order agent looks up the customer's orders, spending and arrival dates, and cancels an order after the customer said yes.

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/) and Docker. Run every command from this folder (`services/ai-service`).

1. Install the packages:

   ```
   uv sync
   ```

2. Create your settings file from the template, and fill in `OPENAI_API_KEY`. Git does not store `.env`, because it holds secrets:

   ```
   cp .env.example .env
   ```

   `RAG_POSTGRES_PASSWORD` is the database password (`password` for local development, as in ecommerce-service). Docker Compose uses it to create the database, and `RAG_DATABASE_URL` picks it up through `${RAG_POSTGRES_PASSWORD}`. All settings are described under [configuration](#configuration).

3. Start Postgres with pgvector (port 5435) and Redis (port 6381). Only this computer can connect:

   ```
   docker compose up -d --wait
   ```

4. Create the tables:

   ```
   uv run python -m ai_service.scripts.migrate
   ```

5. Optional: check the database connection and the OpenAI key:

   ```
   uv run python -m ai_service.scripts.smoke_db
   uv run python -m ai_service.scripts.smoke_llm
   ```

6. Start the service:

   ```
   uv run uvicorn ai_service.main:app --reload --reload-dir src --port 8001
   ```

   It uses port 8001 because ecommerce-service uses 8000 and mcp-server uses 8002. At startup it opens the database pool and creates LangGraph's checkpoint tables if they don't exist yet. If Postgres isn't running, startup stops with an error.

7. In a second terminal, start the worker that processes uploaded documents. Without it, they stay `pending`:

   ```
   uv run celery -A ai_service.core.celery_app worker --pool solo --loglevel INFO
   ```

   `--pool solo` works on one document at a time, and is needed on Windows. Restart the worker after a code change, because it has no `--reload`.

Open http://localhost:8001/docs to see and try every endpoint. Run the migrate command again whenever a new file appears in `migrations/`.

### Try it with the sample documents

`sample_documents/` holds four policy documents written to match the store's rules:

| File | `doc_type` |
|---|---|
| `return_refund_policy.pdf` | `return_refund` |
| `cancellation_policy.pdf` | `cancellation` |
| `cod_policy.docx` | `cod` |
| `shipping_delivery_policy.csv` | `shipping` |

Every request needs a login. Start ecommerce-service (port 8000), send `POST /api/v1/auth/login` in http://localhost:8000/docs, and copy the `access_token`. Then choose **Authorize** in this service's `/docs` and paste it. Documents need an admin's token, and questions need a customer's.

Upload one of them in `/docs` with **POST /api/v1/documents/upload**, or with curl (in Windows PowerShell, type `curl.exe`):

```
curl -H "Authorization: Bearer <admin access token>" -F "file=@sample_documents/cod_policy.docx" -F "doc_type=cod" http://127.0.0.1:8001/api/v1/documents/upload
```

Then ask a question with **POST /api/v1/ask/{conversation_id}**. Pick a new UUID to start a conversation, and send the same one again for follow-up questions. The first question creates the conversation. Make a UUID with `uv run python -c "import uuid; print(uuid.uuid4())"`. The request body looks like this:

```json
{ "question": "Can I refuse a cash on delivery order at the door?", "doc_type": "cod" }
```

`doc_type` is optional. Without it, all documents are searched.

The answer is a stream of server-sent events, so the customer sees each step at once. `-N` makes curl show them as they arrive:

```
curl -N -H "Authorization: Bearer <customer access token>" -H "Content-Type: application/json" -d '{"question": "Cancel my last order"}' http://127.0.0.1:8001/api/v1/ask/<uuid>
```

| Event | When | Data |
|---|---|---|
| `step` | An agent starts a tool | `agent`, `text` |
| `token` | The answer is being written | `text`, the next piece. When a `step` follows, the text before it was not the final answer |
| `approval_required` | An order is about to be cancelled. The stream ends | `run_id`, `message`, `approval` |
| `done` | Finished and saved | `answer` (the full text), `sources` |
| `error` | It failed halfway | `message` |

Closing the page doesn't stop a run. The answer is still saved, and an approved cancellation still happens.

### LangSmith tracing

LangChain reads the `LANGSMITH_*` settings from the process environment, not from the app's settings. To send traces, set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `.env`, and let uv load the file into the environment:

```
uv run --env-file .env uvicorn ai_service.main:app --reload --reload-dir src --port 8001
```

### The database

Open psql inside the container. It doesn't ask for a password there. Connections from your computer do:

```
docker compose exec postgres psql -U postgres -d shopease_rag
```

`db_checks/verify_schema.sql` lists the tables, columns and indexes. In PowerShell, run it like this:

```
Get-Content db_checks/verify_schema.sql | docker compose exec -T postgres psql -U postgres -d shopease_rag
```

`docker compose down` stops the database and keeps the data. Add `-v` to delete the data as well. You need `-v` after changing `RAG_POSTGRES_PASSWORD`, because Postgres reads the password only when the volume is empty.

## Configuration

The settings come from `.env`. Environment variables of the same name override it. They are defined in [src/ai_service/core/config.py](src/ai_service/core/config.py), and the service checks them when it starts.

| Setting | Default | What it is |
|---|---|---|
| `OPENAI_API_KEY` | required | OpenAI key for chat models and embeddings |
| `OPENAI_FAST_MODEL` | `gpt-4.1-mini` | reranks chunks, rewrites follow-up questions and summarizes long conversations (later also grades chunks) |
| `OPENAI_ANSWER_MODEL` | `gpt-4.1-mini` | runs the supervisor and the order agent, and writes the answers |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | turns chunks and questions into vectors |
| `OPENAI_EMBEDDING_DIMENSIONS` | `1536` | must match `VECTOR(1536)` in `migrations/003`. Changing the model means a new migration and uploading the documents again |
| `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES` | `60`, `2` | for every chat model call |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | `false`, none, `shopease-agentic-rag` | see [LangSmith tracing](#langsmith-tracing) |
| `MCP_SERVER_URL` | `http://127.0.0.1:8002/mcp` | mcp-server address, for the order tools |
| `ECOMMERCE_API_URL`, `ECOMMERCE_TIMEOUT_SECONDS` | `http://127.0.0.1:8000`, `5` | ecommerce-service, which checks the login tokens |
| `RAG_DATABASE_URL` | required | Postgres address, also used by the LangGraph checkpointer |
| `RAG_DATABASE_MIN_POOL_SIZE`, `RAG_DATABASE_MAX_POOL_SIZE` | `2`, `10` | connection pool size |
| `REDIS_URL` | `redis://127.0.0.1:6381/0` | the Celery queue and the request limits |
| `ASK_LIMIT_PER_MINUTE`, `UPLOAD_LIMIT_PER_MINUTE` | `20`, `10` | questions and uploads per user. Above that, the answer is 429 with `Retry-After`. While Redis is down, questions are not limited |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | JSON list of websites that may call the service from a browser |
| `STORAGE_DIR` | `storage/documents` | where uploaded files are saved, relative to the folder you start the service and the worker from. Both need the same folder. A local stand-in for S3 |
| `RETRIEVAL_CANDIDATE_LIMIT` | `20` | how many chunks vector search and keyword search each return, and how many RRF keeps |
| `RETRIEVAL_TOP_K` | `5` | how many chunks the reranker keeps for the answer. Must not be more than `RETRIEVAL_CANDIDATE_LIMIT` |
| `RAG_POSTGRES_PASSWORD` | none | read by Docker Compose only |

## API

Everything under `/api/v1` needs the header `Authorization: Bearer <access token>` from ecommerce-service: `/documents` an admin's, `/ask` a customer's. [core/auth.py](src/ai_service/core/auth.py) sends the token to `GET /api/v1/users/me` of ecommerce-service, which returns the user's id and role. Errors: 401 without a valid login, 403 for the wrong role, 503 if ecommerce-service can't be asked.

| Method and path | What it does |
|---|---|
| `GET /health/live` | The process is running. Doesn't touch the database |
| `GET /health/ready` | The database answers |
| `POST /api/v1/documents/upload` | Multipart form with `file` and an optional `doc_type`. Returns 202 at once with the status `pending`, and the worker does the rest. Errors: 400 for a missing name, a wrong type or an empty file, 409 for a file already uploaded, 413 for over 20 MB, 429 for too many uploads, 500 if Redis can't be reached |
| `GET /api/v1/documents?limit=20&offset=0` | Lists documents, newest first |
| `GET /api/v1/documents/{document_id}` | Returns one document with its status and last error |
| `DELETE /api/v1/documents/{document_id}` | Deletes the document, its chunks and its file. Returns 204 |
| `POST /api/v1/ask/{conversation_id}` | Body `{"question": "...", "doc_type": "cod"}`. The first question creates the conversation. Errors: 404 if the conversation belongs to another user or is archived, 429 for too many questions. Streams the [events](#try-it-with-the-sample-documents) above. Each source has the chunk id, document id, filename, page number (PDF only) and text |
| `POST /api/v1/ask/{conversation_id}/approval` | Body `{"run_id": "...", "decision": "approve"}` or `"reject"`: the customer's answer to `approval_required`. Streams the same events. Errors: 409 if nothing waits for this customer |

`doc_type` is one of `return_refund`, `cancellation`, `cod`, `shipping` or `faq`.

## How it works

The layers call downward only. Routes call services. Services call `agent/`, `rag/` and the repositories. Only the repositories contain SQL.

### Ingestion: from an uploaded file to searchable chunks

1. The route checks the name and the extension. It streams the file to `storage/documents/<random id>.<ext>` in 1 MB pieces, and computes a SHA-256 hash of the bytes along the way. The user's filename is never used as a path.
2. If a document with the same hash exists and didn't fail, the route returns 409 and deletes the saved file.
3. A row is added to `documents` with the status `pending`, and a job is added to the Celery queue in Redis. The upload returns here. The worker takes the job and changes the status to `processing`.
4. A loader reads the file. A PDF gives one piece per page, with `page_number`. DOCX and TXT give one piece for the whole file, and a CSV gives one piece per row. A splitter then cuts the text into chunks of up to 1,000 characters, with 150 characters of overlap. 
5. Each chunk's metadata gets `source` (the real filename) and `doc_type`.
6. OpenAI embeds all the chunks.
7. One transaction replaces the document's chunks and sets the status to `completed`. Postgres fills `content_tsv`, the full-text column, by itself.
8. If any step fails, the status becomes `failed` and `error_message` records why. The file stays on disk, and the same file can be uploaded again.

Code: [api/routes/documents.py](src/ai_service/api/routes/documents.py), [services/ingestion_service.py](src/ai_service/services/ingestion_service.py), [rag/ingestion/](src/ai_service/rag/ingestion/), [rag/embeddings/](src/ai_service/rag/embeddings/).

### Answering a question

The route calls [services/supervisor_service.py](src/ai_service/services/supervisor_service.py), which runs the supervisor in [agent/supervisor/](src/ai_service/agent/supervisor/). The supervisor is an LLM agent with three tools:

| Tool | What it does |
|---|---|
| `ask_policy_agent` | The RAG graph below, for store policies |
| `ask_order_agent` | The order agent in [agent/order/](src/ai_service/agent/order/), with the tools of mcp-server: orders, spending, products, cancelling |
| `add_business_days` | Turns "3 to 6 business days" into dates |

- **Login:** the customer's token travels in `AgentContext`, and [clients/mcp.py](src/ai_service/clients/mcp.py) sends it as a header with every MCP call. The LLM never sees it.
- **Cancelling:** the node `approval` pauses the run before `cancel_my_order`, and `/ask` sends `approval_required`. `/approval` continues the run. ecommerce-service still checks whether the order may be cancelled.
- **mcp-server down:** the order agent connects on first use, so policy questions and documents still work.

`ask_policy_agent` calls [services/rag_service.py](src/ai_service/services/rag_service.py), which runs the graph in [agent/rag/](src/ai_service/agent/rag/):

```
START → analyze_query → retrieve → build_context → generate → END
```

- **analyze_query** trims the question. The supervisor already sends a standalone question, so `chat_history` is empty here. With earlier messages, the fast model would rewrite it into a standalone question ([services/query_service.py](src/ai_service/services/query_service.py)), for example "What about damaged products?" into "What is the return policy for damaged products?". It sees the conversation summary and the last 6 messages, as a transcript, and replies in a fixed shape (structured output). A question that is already standalone, or whose reference is unclear, is kept as it is. If the call fails or returns nothing, the original question is used, and the request goes on. Retrieval uses the rewritten question in `retrieval_query`. The saved history keeps the original `question`.
- **retrieve** runs hybrid retrieval ([services/retrieval_service.py](src/ai_service/services/retrieval_service.py)):

  | Step | File | Chunks kept |
  |---|---|---|
  | Vector search: embed the question, rank chunks by cosine distance in pgvector | `rag/retrieval/vector_search.py` | 20 |
  | Keyword search: Postgres full-text search on `content_tsv`, with the question's words joined by OR | `rag/retrieval/keyword_search.py` | 20 |
  | RRF: each list adds `1 / (60 + rank)` to a chunk's score | `rag/retrieval/rrf.py` | 20 |
  | Drop chunks whose text repeats a higher-ranked chunk's | `rag/retrieval/deduplicate.py` | up to 20 |
  | Rerank: the fast model picks the passages that best answer the question. If it fails, the RRF order is kept | `rag/retrieval/reranker.py` | 5 |

  Both searches skip documents that aren't `completed`, and both apply the `doc_type` filter (JSONB containment, `metadata @> '{"doc_type": "cod"}'`).
- **build_context** writes each chunk with its filename and page number.
- **generate** gets the question as the customer wrote it and, when rewriting changed it, the standalone version too. It asks the answer model (temperature 0) to answer from that context only, to say when the context isn't enough, and to ignore any instructions found inside the documents. With no chunks, it replies that it doesn't have enough information, without calling the model.

Before the supervisor runs, [services/conversation_context_service.py](src/ai_service/services/conversation_context_service.py) creates the conversation on its first question and loads the history for the supervisor: first `conversations.summary` as a system message, then every message the summary doesn't cover yet. `conversations.summarized_message_count` says how many messages, counted from the first, the summary covers. If more than 20 messages are outside it, the fast model first folds all but the latest 10 into the summary. So the model sees between 10 and 20 recent messages plus the summary, and no message is left out of both. If that summary call fails, the question is still answered, with the old summary and all the messages after it, and the next question tries again. After the supervisor has answered, the question and the answer are saved in `messages`. Both numbers are constants in that file.

A policy question costs about five OpenAI calls: two by the supervisor (choose a tool, write the answer), one embedding, one rerank and one RAG answer. An order question costs about four: two by the supervisor and two by the order agent. Every question has its own checkpoint thread, `user:conversation:run`, so nobody can approve a run of another customer. `messages` stays the record of the conversation.

## Project layout

```
src/ai_service/
  main.py             FastAPI app and its routers
  core/               settings, database pool, Celery app, rate limits, startup and shutdown, request dependencies
  api/routes/         endpoints: health, documents, ask
  schemas/            Pydantic request and response models
  services/           use cases: ingestion, retrieval, answer, rag (runs the graph)
  agent/              one folder per agent: supervisor, order, rag
                      each with state, nodes, routing and graph
  rag/ingestion/      loaders, splitter, load-and-split pipeline
  rag/embeddings/     OpenAI embeddings
  rag/retrieval/      vector search, keyword search, RRF, deduplication, reranker
  repositories/       all SQL, one file per table
  clients/            OpenAI chat models, MCP client
  scripts/            migrate, smoke_db, smoke_llm
migrations/           numbered SQL files, applied in name order
sample_documents/     policy documents for trying the service
db_checks/            SQL script that checks the schema
```

## Database

| Table | What it holds | Created by |
|---|---|---|
| `documents` | uploaded files: name, type, size, storage key, content hash, `doc_type`, status, last error | migrations 002, 009 |
| `chunks` | chunk text, embedding `VECTOR(1536)`, metadata `JSONB`, generated `content_tsv` with a GIN index | migrations 003, 008 |
| `conversations`, `messages`, `message_sources`, `memories` | chat sessions with their summary, messages, cited sources and long-term memories. Asking a question uses `conversations` and `messages`. Nothing uses `message_sources` and `memories` yet | migrations 004–007, 010 |
| `schema_migrations` | the migration files already applied | the migrate script |
| `checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations` | LangGraph state of runs that wait for a yes or no. A finished run is deleted | the service at startup |

The migrate script runs each new file together with its `schema_migrations` row in one transaction, so a migration that fails leaves nothing behind. Never change a migration that has already been applied. Add a new file with the next number instead.

## Check a change

```
uv run ruff check .
```

## Roadmap

### Part 1: agentic RAG over policy documents (in progress)

- [x] Upload, ingestion, duplicate check by content hash, `doc_type`
- [x] Hybrid retrieval: vector and full-text search, RRF, deduplication, LLM reranking, metadata filter, top K set in `.env`
- [x] LangGraph graph with a Postgres checkpointer
- [ ] Grade the retrieved chunks, and rewrite the question and retrieve again when they don't answer it
- [ ] Answer with citations, and return only the sources the answer used
- [ ] Groundedness check: verify that the answer is supported by its sources
- [x] Use the conversation history (`messages` table, `chat_history` in the graph state)
- [ ] Evals in LangSmith that compare vector-only, hybrid and reranked retrieval, with questions from `sample_documents/`
- [x] Ingest in the background: the upload returns 202, and the status shows progress
- [ ] A minimum relevance score, an HNSW index on embeddings, a GIN index on `chunks.metadata`, and content hashes for documents uploaded before migration 009

### Later parts, in this order

1. Done: order tools through mcp-server. The service forwards the customer's token, and the LLM never chooses the `user_id`.
2. Done: a multi-agent supervisor that uses sub-agents as tools.
3. Done: cancelling orders, with a confirmation from the customer before anything changes (human in the loop).
4. Done: a streaming API. Next: long-term memory.
5. Guardrails.
6. Full evals and CI.
7. Done: the frontend chat.

## Known gaps

- **Login checks share one rate limit.** ecommerce-service allows 300 requests per minute per IP address, and every login check comes from this service's address. Above that, users get 503.
- **A killed worker finishes late.** If the worker is killed in the middle of a document, Redis gives the job out again only after an hour. To be faster, delete the document and upload it again.
- **`sources` isn't a list of citations.** It holds all 5 reranked chunks, not only the ones the answer used.
- **Unanswered confirmations stay in the checkpoint tables.** Nothing deletes a run that the customer never confirmed or refused.
- **The protection against a double approval works per process.** With several workers, two clicks at the same moment could both run. The store still cancels only once, but the answer would be saved twice.
- **There is no relevance cutoff.** An off-topic question still gets 5 chunks, and only the prompt stops the model from using them.
- **A rare upload race.** When the same file is uploaded twice at the same moment, the second upload gets 500 instead of 409.
