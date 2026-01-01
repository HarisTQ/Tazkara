# Recording & Transcription System - Complete Flow

This document explains how Redis, Celery, and the transcription system work together from user authentication to final transcript.

---

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Authentication Flow](#authentication-flow)
3. [Recording Flow](#recording-flow)
4. [Transcription Flow (Celery + Redis)](#transcription-flow)
5. [API Endpoints Reference](#api-endpoints-reference)
6. [Database Tables](#database-tables)
7. [Component Diagram](#component-diagram)

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              TAZKARA SYSTEM                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────┐     ┌──────────────┐     ┌─────────────┐     ┌────────────┐ │
│   │ Frontend │────►│   FastAPI    │────►│    Redis    │────►│   Celery   │ │
│   │  (App)   │◄────│   Backend    │◄────│   (Broker)  │◄────│  Workers   │ │
│   └──────────┘     └──────────────┘     └─────────────┘     └────────────┘ │
│                           │                    │                    │       │
│                           ▼                    ▼                    ▼       │
│                    ┌──────────────┐     ┌─────────────┐     ┌────────────┐ │
│                    │   Supabase   │     │   Pub/Sub   │     │ AI Providers│ │
│                    │  (Database)  │     │  (SSE)      │     │(OpenAI etc)│ │
│                    └──────────────┘     └─────────────┘     └────────────┘ │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Components Explained

| Component | Role | Technology |
|-----------|------|------------|
| Frontend | User interface, audio recording | React/Next.js |
| FastAPI Backend | REST APIs, business logic | Python FastAPI |
| Redis | Message broker, task queue, pub/sub | Redis 7.x |
| Celery Workers | Parallel transcription processing | Celery 5.x |
| Supabase | Database, storage, authentication | PostgreSQL |
| AI Providers | Speech-to-text transcription | OpenAI, Google, etc. |

---

## Authentication Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AUTHENTICATION FLOW                                  │
└─────────────────────────────────────────────────────────────────────────────┘

Step 1: User Opens App
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐                      ┌──────────────┐
    │ Frontend │ ─── GET /api/auth/login ───► │   FastAPI    │
    └──────────┘                      └──────────────┘
                                             │
                                             ▼
                                      Returns OAuth URL
                                      (Google Login Page)


Step 2: User Logs In with Google
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐                      ┌──────────────┐
    │  Google  │ ─── Callback with code ───► │   FastAPI    │
    └──────────┘                      └──────────────┘
                                             │
                                             ▼
                                      ┌──────────────┐
                                      │   Supabase   │
                                      │    Auth      │
                                      └──────────────┘
                                             │
                                             ▼
                                      Creates/Gets User
                                      Returns Tokens:
                                      - access_token
                                      - refresh_token


Step 3: User is Authenticated
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐
    │ Frontend │  Stores tokens locally
    └──────────┘  (localStorage/SecureStore)
         │
         │  All future API calls include:
         │  Header: Authorization: Bearer <access_token>
         ▼
```

### Authentication APIs

| API | Method | Description |
|-----|--------|-------------|
| `/api/auth/login` | GET | Get Google OAuth URL |
| `/api/auth/callback` | GET | Handle OAuth callback |
| `/api/auth/verify` | GET | Verify token is valid |
| `/api/auth/user` | GET | Get current user info |
| `/api/auth/user` | PATCH | Update user profile |
| `/api/auth/refresh` | POST | Refresh expired token |
| `/api/auth/logout` | POST | Sign out user |

---

## Recording Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            RECORDING FLOW                                    │
└─────────────────────────────────────────────────────────────────────────────┘

Step 1: Start Recording Session
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐                      ┌──────────────┐
    │ Frontend │                      │   FastAPI    │
    └──────────┘                      └──────────────┘
         │                                   │
         │  POST /recordings/sessions/start  │
         │  Header: Authorization: Bearer... │
         │ ──────────────────────────────────►
         │                                   │
         │                                   ▼
         │                            ┌──────────────┐
         │                            │   Supabase   │
         │                            │  recordings  │
         │                            │    table     │
         │                            └──────────────┘
         │                                   │
         │                                   │ INSERT recording
         │                                   │ status: "active"
         │                                   │
         │◄──────────────────────────────────┤
         │  Response:                        │
         │  {                                │
         │    session_id: "uuid",            │
         │    recording_id: "uuid"           │
         │  }                                │


Step 2: Upload Chunks (Every 30 seconds)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    Recording: 0:00 ──────── 0:30 ──────── 1:00 ──────── 1:30
                │             │             │             │
                └─ Chunk 1 ───┘─ Chunk 2 ───┘─ Chunk 3 ───┘

    For each chunk:

    ┌──────────┐                      ┌──────────────┐
    │ Frontend │                      │   FastAPI    │
    └──────────┘                      └──────────────┘
         │                                   │
         │  POST /recordings/sessions/{id}/chunks
         │  - chunk_number (1, 2, 3...)      │
         │  - file (audio blob)              │
         │  - duration_ms (30000)            │
         │ ──────────────────────────────────►
         │                                   │
         │                                   ▼
         │                         ┌─────────────────┐
         │                         │  chunk_service  │
         │                         └─────────────────┘
         │                                   │
         │           ┌───────────────────────┼───────────────────────┐
         │           │                       │                       │
         │           ▼                       ▼                       ▼
         │    ┌──────────────┐       ┌──────────────┐       ┌──────────────┐
         │    │   Supabase   │       │   Supabase   │       │    Celery    │
         │    │   Storage    │       │   Database   │       │    Queue     │
         │    └──────────────┘       └──────────────┘       └──────────────┘
         │           │                       │                       │
         │     Upload audio           Save chunk              Queue task
         │     to bucket              metadata              for transcription
         │                                   │
         │◄──────────────────────────────────┤
         │  Response:                        │
         │  {                                │
         │    chunk_id: "uuid",              │
         │    status: "queued",              │
         │    transcription_job_id: "..."    │
         │  }                                │


Step 3: Complete Session
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐                      ┌──────────────┐
    │ Frontend │                      │   FastAPI    │
    └──────────┘                      └──────────────┘
         │                                   │
         │  POST /recordings/sessions/{id}/complete
         │ ──────────────────────────────────►
         │                                   │
         │                                   ▼
         │                         ┌─────────────────┐
         │                         │  Merge chunks   │
         │                         │  with ffmpeg    │
         │                         └─────────────────┘
         │                                   │
         │                                   ▼
         │                         ┌─────────────────┐
         │                         │  Update status  │
         │                         │  to "completed" │
         │                         └─────────────────┘
         │                                   │
         │◄──────────────────────────────────┤
         │  Response:                        │
         │  {                                │
         │    file_url: "merged audio url",  │
         │    total_duration_ms: 90000,      │
         │    status: "completed"            │
         │  }                                │
```

### Recording APIs

| API | Method | Description |
|-----|--------|-------------|
| `/recordings/sessions/start` | POST | Create new recording session (optional: `?session_id=xxx`) |
| `/recordings/sessions/{id}/status` | GET | Get session status with progress |
| `/recordings/sessions/{id}/complete` | POST | Complete session, merge chunks |
| `/recordings/sessions/{id}/chunks` | POST | Upload audio chunk (FormData: file, chunk_number, duration_ms, provider) |
| `/recordings/sessions/{id}/chunks` | GET | Get all chunks for session |
| `/recordings/chunk-config` | GET | Get chunk settings & limits |
| `/recordings/sessions/{id}` | DELETE | Delete session and all chunks |
| `/recordings` | POST | Direct file upload (non-chunked) |
| `/recordings` | GET | List all recordings |
| `/recordings/{id}` | DELETE | Delete a recording |

---

## Transcription Flow (Celery + Redis)

This is where the magic happens! Here's how Celery and Redis work together:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    TRANSCRIPTION FLOW (CELERY + REDIS)                       │
└─────────────────────────────────────────────────────────────────────────────┘

OVERVIEW:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   FastAPI   │────►│    Redis    │────►│   Celery    │────►│     AI      │
│  (Producer) │     │   (Broker)  │     │  (Workers)  │     │  Provider   │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                          │                    │
                          │                    │
                    Task Queue            10 Workers
                    (FIFO)               (Parallel)


DETAILED FLOW:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Step 1: Task is Queued (When chunk is uploaded)
───────────────────────────────────────────────

    chunk_service.py:
    ┌─────────────────────────────────────────────────────────┐
    │                                                         │
    │  # Get user's transcription settings                    │
    │  user_settings = get_user_transcription_settings(user)  │
    │  provider = user_settings.provider or "openai"          │
    │  api_key = user_settings.api_key                        │
    │                                                         │
    │  # Queue Celery task                                    │
    │  transcribe_chunk.delay(                                │
    │      chunk_id=chunk_id,                                 │
    │      recording_id=recording_id,                         │
    │      session_id=session_id,                             │
    │      file_url=file_url,                                 │
    │      provider=provider,      ◄── User's provider        │
    │      api_key=api_key,        ◄── User's API key         │
    │  )                                                      │
    │                                                         │
    └─────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │      Redis      │
                    │   Task Queue    │
                    │                 │
                    │  [Task 1]       │
                    │  [Task 2]       │
                    │  [Task 3]       │
                    │  [...]          │
                    └─────────────────┘


Step 2: Celery Workers Pick Up Tasks
────────────────────────────────────

    Redis Queue                         Celery Workers (10 parallel)
    ┌─────────────┐                    ┌──────────────────────────────┐
    │             │                    │                              │
    │  [Task 1] ──┼────────────────────┼──► Worker 1 ──► Transcribe   │
    │  [Task 2] ──┼────────────────────┼──► Worker 2 ──► Transcribe   │
    │  [Task 3] ──┼────────────────────┼──► Worker 3 ──► Transcribe   │
    │  [Task 4] ──┼────────────────────┼──► Worker 4 ──► Transcribe   │
    │  [Task 5] ──┼────────────────────┼──► Worker 5 ──► Transcribe   │
    │  [...]      │                    │  ...                         │
    │             │                    │                              │
    └─────────────┘                    └──────────────────────────────┘

    Without Celery (1 worker):        With Celery (10 workers):
    ┌────────────────────────┐        ┌────────────────────────┐
    │ Task 1 ─► Task 2 ─►... │        │ Task 1 ┐               │
    │                        │        │ Task 2 ├──► All done   │
    │ 10 tasks = 10 minutes  │        │ Task 3 ├──► in 1 min!  │
    │ (sequential)           │        │ ...    ┘               │
    └────────────────────────┘        └────────────────────────┘


Step 3: Inside a Celery Worker (transcribe_chunk task)
──────────────────────────────────────────────────────

    celery_transcription.py:
    ┌─────────────────────────────────────────────────────────┐
    │                                                         │
    │  @celery_app.task                                       │
    │  def transcribe_chunk(chunk_id, file_url, provider,     │
    │                       api_key, ...):                    │
    │                                                         │
    │      # 1. Update status to "processing"                 │
    │      update_chunk_status(chunk_id, "processing")        │
    │                                                         │
    │      # 2. Download audio from Supabase Storage          │
    │      audio_data = download_audio(file_url)              │
    │                                                         │
    │      # 3. Transcribe with AI provider                   │
    │      result = ai_service.transcribe(                    │
    │          provider=provider,                             │
    │          audio_data=audio_data,                         │
    │          api_key=api_key,  ◄── Uses user's key!         │
    │      )                                                  │
    │                                                         │
    │      # 4. Save transcript to database                   │
    │      save_transcription(chunk_id, result.text)          │
    │                                                         │
    │      # 5. Update status to "transcribed"                │
    │      update_chunk_status(chunk_id, "transcribed")       │
    │                                                         │
    │      # 6. Publish to Redis Pub/Sub (for SSE)            │
    │      redis.publish(f"recording:{session_id}", {         │
    │          "event": "chunk_transcribed",                  │
    │          "chunk_id": chunk_id,                          │
    │          "transcript": result.text,                     │
    │          "progress": 50  # percentage                   │
    │      })                                                 │
    │                                                         │
    │      # 7. If all chunks done, assemble final transcript │
    │      if all_chunks_done:                                │
    │          assemble_transcript.delay(recording_id)        │
    │                                                         │
    └─────────────────────────────────────────────────────────┘


Step 4: AI Provider Service (with fallback)
───────────────────────────────────────────

    ai_provider_service.py:
    ┌─────────────────────────────────────────────────────────┐
    │                                                         │
    │  def transcribe(provider, audio_data, api_key):         │
    │                                                         │
    │      # Use user's API key if provided                   │
    │      if api_key:                                        │
    │          credentials = {"api_key": api_key}             │
    │      else:                                              │
    │          credentials = system_defaults[provider]        │
    │                                                         │
    │      # Try providers with fallback                      │
    │      providers = [provider, "google", "uplift", ...]    │
    │                                                         │
    │      for p in providers:                                │
    │          try:                                           │
    │              result = transcribe_with_provider(p)       │
    │              if result.text:                            │
    │                  return result  ◄── Success!            │
    │          except:                                        │
    │              continue  ◄── Try next provider            │
    │                                                         │
    │      return None  ◄── All failed                        │
    │                                                         │
    └─────────────────────────────────────────────────────────┘

    Fallback Chain:
    ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌───────────┐
    │ OpenAI  │────►│ Google  │────►│ Uplift  │────►│ AssemblyAI│
    │ (try 1) │ ❌  │ (try 2) │ ❌  │ (try 3) │ ❌  │  (try 4)  │
    └─────────┘     └─────────┘     └─────────┘     └───────────┘


Step 5: Final Transcript Assembly
─────────────────────────────────

    When all chunks are transcribed:

    assemble_transcript task:
    ┌─────────────────────────────────────────────────────────┐
    │                                                         │
    │  # Get all chunk transcripts in order                   │
    │  chunks = get_chunks_ordered_by_number(recording_id)    │
    │                                                         │
    │  # Combine into full transcript                         │
    │  full_text = " ".join(chunk.transcript for chunk in     │
    │                       chunks)                           │
    │                                                         │
    │  # 1. Save to recordings table                          │
    │  update_recording(recording_id, {                       │
    │      "transcript": full_text,                           │
    │      "status": "transcribed"                            │
    │  })                                                     │
    │                                                         │
    │  # 2. Create transcription entry                        │
    │  transcription = create_transcription(                  │
    │      recording_id, user_id, full_text, provider         │
    │  )                                                      │
    │                                                         │
    │  # 3. Update history_log with transcript                │
    │  update_history_with_transcription(                     │
    │      recording_id, user_id,                             │
    │      transcription_id, full_text                        │
    │  )                                                      │
    │                                                         │
    │  # 4. Publish completion event (SSE)                    │
    │  redis.publish(f"recording:{session_id}", {             │
    │      "event": "transcription_complete",                 │
    │      "transcript": full_text                            │
    │  })                                                     │
    │                                                         │
    └─────────────────────────────────────────────────────────┘

    Data saved to multiple tables:
    ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
    │   recordings    │  │ transcriptions  │  │   history_log   │
    ├─────────────────┤  ├─────────────────┤  ├─────────────────┤
    │ transcript ✓    │  │ transcript ✓    │  │ full_text ✓     │
    │ status ✓        │  │ provider ✓      │  │ transcription_id│
    │ transcribed_at ✓│  │ recording_id ✓  │  │                 │
    └─────────────────┘  └─────────────────┘  └─────────────────┘
```

### Redis Roles

Redis serves **TWO** purposes in this system:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           REDIS DUAL ROLE                                    │
└─────────────────────────────────────────────────────────────────────────────┘

ROLE 1: Message Broker (Celery Task Queue)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────┐         ┌─────────────────┐         ┌─────────────┐
    │ FastAPI  │ ──────► │  Redis Queue    │ ──────► │   Celery    │
    │ (enqueue)│         │  [task1,task2]  │         │  (dequeue)  │
    └──────────┘         └─────────────────┘         └─────────────┘

    - Stores pending tasks
    - FIFO (First In, First Out)
    - Workers pull tasks from queue
    - Ensures no task is lost


ROLE 2: Pub/Sub (Real-time Updates)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌─────────────┐                              ┌──────────────┐
    │   Celery    │ ── PUBLISH ──────────────────┤              │
    │   Worker    │   "recording:abc123"         │              │
    └─────────────┘   {chunk_id, transcript}     │    Redis     │
                                                 │   Pub/Sub    │
    ┌─────────────┐                              │              │
    │   FastAPI   │ ── SUBSCRIBE ────────────────┤              │
    │    (SSE)    │   "recording:abc123"         │              │
    └─────────────┘                              └──────────────┘
          │
          ▼
    ┌─────────────┐
    │  Frontend   │  ◄── Server-Sent Events
    │  (browser)  │      Real-time updates!
    └─────────────┘
```

---

## API Endpoints Reference

### Authentication APIs

```
/api/auth/
├── GET  /login                         → Get OAuth URL
├── GET  /callback                      → Handle OAuth callback
├── GET  /verify                        → Verify token
├── GET  /user                          → Get current user
├── PATCH /user                         → Update user profile
├── GET  /user/transcription-settings   → Get transcription settings
├── PUT  /user/transcription-settings   → Update transcription settings
├── DELETE /user/transcription-settings → Clear transcription settings
├── POST /refresh                       → Refresh token
└── POST /logout                        → Sign out
```

### Recording APIs

```
/recordings/
├── POST   /recordings                           → Direct file upload (non-chunked)
├── GET    /recordings                           → List all recordings
├── GET    /recordings/{id}                      → Get single recording
├── DELETE /recordings/{id}                      → Delete recording
├── GET    /recordings/chunk-config              → Get chunk configuration & limits
│
│  Session-based Chunked Recording:
├── POST   /recordings/sessions/start            → Start session (?session_id=optional)
├── POST   /recordings/sessions/{id}/chunks      → Upload chunk (FormData)
├── POST   /recordings/sessions/{id}/complete    → Complete & merge chunks
├── GET    /recordings/sessions/{id}/status      → Get status with progress %
├── GET    /recordings/sessions/{id}/chunks      → List all chunks
└── DELETE /recordings/sessions/{id}             → Delete session + chunks
```

### SSE (Optional Real-time)

```
/sse/
└── GET /sse/transcription/{session_id}          → Stream transcription updates
```

---

## Database Tables

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATABASE SCHEMA                                    │
└─────────────────────────────────────────────────────────────────────────────┘

profiles (User settings)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│ id                       │ UUID (PK, refs auth.users) │ ◄── Primary Key
│ display_name             │ TEXT                       │
│ avatar_url               │ TEXT                       │
│ transcription_provider   │ TEXT (openai/google/...)   │
│ transcription_api_key    │ TEXT (encrypted)           │
│ created_at               │ TIMESTAMP                  │
│ updated_at               │ TIMESTAMP                  │
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

recordings (Recording sessions)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│ id                       │ UUID (PK)                  │
│ session_id               │ UUID (unique)              │
│ user_id                  │ UUID (FK to auth.users)    │
│ status                   │ TEXT (active/completed/...)│
│ total_chunks             │ INTEGER                    │
│ total_duration_ms        │ INTEGER                    │
│ file_url                 │ TEXT (merged audio URL)    │
│ transcript               │ TEXT (full transcript)     │
│ created_at               │ TIMESTAMP                  │
│ completed_at             │ TIMESTAMP                  │
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

recording_chunks (Individual chunks)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│ id                       │ UUID (PK)                  │
│ recording_id             │ UUID (FK to recordings)    │
│ chunk_number             │ INTEGER (1, 2, 3...)       │
│ file_url                 │ TEXT (chunk audio URL)     │
│ duration_ms              │ INTEGER                    │
│ status                   │ TEXT (uploaded/transcribed)│
│ transcript               │ TEXT (chunk transcript)    │
│ transcription_provider   │ TEXT                       │
│ transcription_confidence │ FLOAT                      │
│ created_at               │ TIMESTAMP                  │
│ transcribed_at           │ TIMESTAMP                  │
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        COMPLETE SYSTEM DIAGRAM                               │
└─────────────────────────────────────────────────────────────────────────────┘


                                    ┌───────────────────┐
                                    │     FRONTEND      │
                                    │   (React App)     │
                                    └─────────┬─────────┘
                                              │
                           ┌──────────────────┼──────────────────┐
                           │                  │                  │
                           ▼                  ▼                  ▼
                    ┌────────────┐     ┌────────────┐     ┌────────────┐
                    │   Auth     │     │ Recording  │     │    SSE     │
                    │   APIs     │     │   APIs     │     │ (optional) │
                    └────────────┘     └────────────┘     └────────────┘
                           │                  │                  │
                           └──────────────────┼──────────────────┘
                                              │
                                              ▼
                    ┌─────────────────────────────────────────────┐
                    │              FASTAPI BACKEND                 │
                    │                                              │
                    │  ┌─────────────┐  ┌─────────────────────┐   │
                    │  │ auth_service│  │    chunk_service    │   │
                    │  └─────────────┘  └─────────────────────┘   │
                    │         │                    │               │
                    │         ▼                    ▼               │
                    │  ┌─────────────┐  ┌─────────────────────┐   │
                    │  │   profiles  │  │  _queue_transcription│   │
                    │  │   table     │  │  (Celery .delay())  │   │
                    │  └─────────────┘  └─────────────────────┘   │
                    │                              │               │
                    └──────────────────────────────┼───────────────┘
                                                   │
                                                   ▼
                    ┌──────────────────────────────────────────────┐
                    │                    REDIS                      │
                    │                                               │
                    │  ┌─────────────────┐  ┌─────────────────┐    │
                    │  │   Task Queue    │  │     Pub/Sub     │    │
                    │  │  (Celery Jobs)  │  │  (SSE Events)   │    │
                    │  └────────┬────────┘  └────────┬────────┘    │
                    │           │                    │              │
                    └───────────┼────────────────────┼──────────────┘
                                │                    │
                                ▼                    │
                    ┌───────────────────────┐        │
                    │    CELERY WORKERS     │        │
                    │    (10 parallel)      │        │
                    │                       │        │
                    │  ┌─────────────────┐  │        │
                    │  │ transcribe_chunk│  │        │
                    │  │     task        │──┼────────┘
                    │  └────────┬────────┘  │   (publish events)
                    │           │           │
                    └───────────┼───────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │   AI PROVIDER SERVICE  │
                    │                        │
                    │  ┌────────┐ ┌────────┐ │
                    │  │ OpenAI │ │ Google │ │
                    │  └────────┘ └────────┘ │
                    │  ┌────────┐ ┌────────┐ │
                    │  │ Uplift │ │Assembly│ │
                    │  └────────┘ └────────┘ │
                    │                        │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌───────────────────────┐
                    │       SUPABASE        │
                    │                       │
                    │  ┌─────────────────┐  │
                    │  │    Database     │  │
                    │  │  (PostgreSQL)   │  │
                    │  └─────────────────┘  │
                    │  ┌─────────────────┐  │
                    │  │    Storage      │  │
                    │  │  (Audio Files)  │  │
                    │  └─────────────────┘  │
                    │                       │
                    └───────────────────────┘
```

---

## Quick Reference: Complete User Journey

```
1. User opens app
   └──► GET /api/auth/login ──► Google OAuth

2. User logs in
   └──► OAuth callback ──► Tokens saved

3. User sets transcription preferences (optional)
   └──► PUT /api/auth/user/transcription-settings
        { provider: "openai", api_key: "sk-xxx" }

4. User starts recording
   └──► POST /recordings/sessions/start
        Returns: { session_id, recording_id }

5. Every 30 seconds, chunk is uploaded
   └──► POST /recordings/sessions/{id}/chunks
        - Saves to Supabase Storage
        - Queues Celery task
        - Uses user's provider + API key

6. Celery workers transcribe in parallel
   └──► transcribe_chunk task
        - Downloads audio
        - Calls AI provider (with user's key)
        - Saves transcript to DB
        - Publishes progress to Redis

7. (Optional) Frontend receives real-time updates
   └──► GET /sse/transcription/{session_id}
        SSE events: chunk_transcribed, progress

8. User stops recording
   └──► POST /recordings/sessions/{id}/complete
        - Merges all chunks with ffmpeg
        - Final transcript assembled

9. User gets full transcript
   └──► GET /recordings/sessions/{id}/status
        Returns: { transcript, file_url, ... }
```

---

## Database Migrations Required

Before running the system, ensure these migrations are applied in Supabase SQL Editor:

### Migration 1: Profiles Table
```sql
-- Create profiles table (if not exists)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    display_name TEXT,
    avatar_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Add transcription settings columns
ALTER TABLE profiles ADD COLUMN IF NOT EXISTS transcription_provider TEXT;
ALTER TABLE profiles ADD COLUMN IF NOT EXISTS transcription_api_key TEXT;

-- Enable RLS
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Create policies
CREATE POLICY "Users can view own profile" ON profiles FOR SELECT USING (auth.uid() = id);
CREATE POLICY "Users can update own profile" ON profiles FOR UPDATE USING (auth.uid() = id);
```

### Migration 2: Recording Chunks Table
```sql
-- Create recording_chunks table
CREATE TABLE IF NOT EXISTS recording_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
    chunk_number INTEGER NOT NULL,
    storage_path TEXT NOT NULL,
    file_url TEXT,
    file_size BIGINT,
    content_type TEXT DEFAULT 'audio/m4a',
    duration_ms INTEGER,
    status TEXT DEFAULT 'uploaded',
    transcription_job_id UUID,
    transcript TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT unique_chunk_per_recording UNIQUE (recording_id, chunk_number)
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_recording_chunks_recording_id ON recording_chunks(recording_id);
CREATE INDEX IF NOT EXISTS idx_recording_chunks_status ON recording_chunks(status);
```

### Migration 3: Add Transcription Columns to Chunks
```sql
-- Add transcribed_at timestamp
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcribed_at TIMESTAMPTZ;

-- Add transcription provider tracking
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcription_provider TEXT;

-- Add transcription confidence score
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcription_confidence FLOAT DEFAULT 0.0;

-- Add error column
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS error TEXT;

-- Create index for transcribed_at
CREATE INDEX IF NOT EXISTS idx_recording_chunks_transcribed_at ON recording_chunks(transcribed_at);
```

### Migration 4: Add Transcription Columns to Recordings
```sql
-- Add transcribed_at timestamp
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS transcribed_at TIMESTAMPTZ;

-- Add transcript column for final assembled text
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS transcript TEXT;

-- Add session columns if not exists
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS session_id UUID;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS total_chunks INTEGER DEFAULT 0;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS total_duration_ms BIGINT DEFAULT 0;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ;

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_recordings_transcribed_at ON recordings(transcribed_at);
CREATE INDEX IF NOT EXISTS idx_recordings_session_id ON recordings(session_id);
CREATE INDEX IF NOT EXISTS idx_recordings_status ON recordings(status);
```

---

## Running the System

### Option 1: Docker (Recommended)

```bash
# Start all services (Redis, Celery, FastAPI, Flower)
docker-compose up -d

# View logs
docker-compose logs -f celery-worker

# Check status
docker-compose ps
```

### Option 2: Local Development

```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery Workers (from tazkara-platform directory!)
cd /path/to/tazkara-platform
celery -A app.workers.celery_app worker --loglevel=info -Q transcription_jobs --concurrency=10

# Terminal 3: Start FastAPI
uvicorn app.main:app --reload --port 8000

# Terminal 4: Monitor Celery (optional)
celery -A app.workers.celery_app flower --port=5555
```

**Important Notes:**
- Celery must be run from the `tazkara-platform` directory (where `app` module exists)
- The `-Q transcription_jobs` flag is required to listen on the correct queue
- If you see "ModuleNotFoundError: No module named 'app'", you're in the wrong directory

### URLs

| Service | URL |
|---------|-----|
| FastAPI (Swagger) | http://localhost:8000/docs |
| Flower (Celery Monitor) | http://localhost:5555 |
| Test UI | http://localhost:3000 (run: `python -m http.server 3000 --directory tests/test-ui`) |

---

## Summary

| Component | Purpose |
|-----------|---------|
| **FastAPI** | REST API server, handles requests |
| **Redis (Queue)** | Stores pending transcription tasks |
| **Redis (Pub/Sub)** | Real-time event broadcasting |
| **Celery** | 10 parallel workers for transcription |
| **AI Providers** | OpenAI, Google, etc. for speech-to-text |
| **Supabase** | Database + File Storage + Auth |

The key innovation is **parallel processing**: Instead of transcribing chunks one-by-one (slow), Celery workers process multiple chunks simultaneously (fast)!
