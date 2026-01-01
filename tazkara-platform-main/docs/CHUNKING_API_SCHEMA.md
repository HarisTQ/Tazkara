# Audio Chunking API Schema

## Overview

This document describes the chunking system for handling long audio recordings (> 30 seconds). The system splits audio into 30-second chunks during recording, uploads them progressively, and merges them when recording completes.

---

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     AUDIO CHUNKING FLOW                         │
└─────────────────────────────────────────────────────────────────┘

FRONTEND                                              BACKEND
    │                                                    │
    │  ══════════ RECORDING START (> 30 sec) ═════════  │
    │                                                    │
    │  1. POST /recordings/sessions/start                │
    │  ─────────────────────────────────────────────────►│
    │                                                    │
    │  ◄─────────────────────────────────────────────────│
    │     { session_id, recording_id, status: "active" } │
    │                                                    │
    │  ══════════ EVERY 30 SECONDS ═════════════════════ │
    │                                                    │
    │  2. POST /recordings/sessions/{id}/chunks          │
    │  ─────────────────────────────────────────────────►│
    │     { file, chunk_number, duration_ms }            │
    │                                                    │
    │  ◄─────────────────────────────────────────────────│
    │     { chunk_id, file_url, status: "uploaded" }     │
    │                                                    │
    │  ══════════ RECORDING STOP ═══════════════════════ │
    │                                                    │
    │  3. POST /recordings/sessions/{id}/complete        │
    │  ─────────────────────────────────────────────────►│
    │                                                    │
    │                    ┌────────────────────┐          │
    │                    │ MERGE PROCESS      │          │
    │                    │ • Download chunks  │          │
    │                    │ • Merge (ffmpeg)   │          │
    │                    │ • Upload merged    │          │
    │                    └────────────────────┘          │
    │                                                    │
    │  ◄─────────────────────────────────────────────────│
    │     { recording_id, file_url (merged), status }    │
    │                                                    │
    │  ══════════ TRANSCRIPTION ════════════════════════ │
    │                                                    │
    │  4. POST /api/transcription/orchestrator/recording/{id}
    │  ─────────────────────────────────────────────────►│
    │     Backend reads file_url from recordings table   │
    │                                                    │
    ▼                                                    ▼
```

---

## API Endpoints

### 1. Start Session

**Endpoint:** `POST /recordings/sessions/start`

**Purpose:** Create a new recording session for chunked uploads.

**Request:**
```json
{
  "session_id": "optional-custom-id"  // Auto-generated if not provided
}
```

**Response:**
```json
{
  "session_id": "abc-123-def",
  "recording_id": "xyz-789-uvw",
  "status": "active",
  "created_at": "2025-12-01T12:00:00Z",
  "chunk_config": {
    "chunk_duration_seconds": 30,
    "chunk_duration_ms": 30000,
    "chunk_max_size_mb": 10
  }
}
```

---

### 2. Upload Chunk

**Endpoint:** `POST /recordings/sessions/{session_id}/chunks`

**Purpose:** Upload an audio chunk (call every 30 seconds during recording).

**Request (multipart/form-data):**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| file | File | Yes | Audio file (m4a recommended) |
| chunk_number | int | Yes | Sequence number (1, 2, 3...) |
| duration_ms | int | No | Duration in milliseconds |

**Response:**
```json
{
  "chunk_id": "chunk-001-abc",
  "recording_id": "xyz-789-uvw",
  "chunk_number": 1,
  "status": "uploaded",
  "file_url": "https://storage.../chunk_0001.m4a",
  "file_size": 48302,
  "duration_ms": 30000,
  "created_at": "2025-12-01T12:00:30Z"
}
```

---

### 3. Complete Session

**Endpoint:** `POST /recordings/sessions/{session_id}/complete`

**Purpose:** Finalize recording, merge all chunks into single file.

**Response:**
```json
{
  "session_id": "abc-123-def",
  "recording_id": "xyz-789-uvw",
  "status": "completed",
  "total_chunks": 3,
  "total_duration_ms": 90000,
  "completed_at": "2025-12-01T12:01:30Z",
  "file_url": "https://storage.../recording_xyz-789-uvw.m4a",
  "storage_path": "recordings/xyz-789-uvw/recording_xyz-789-uvw.m4a"
}
```

---

### 4. Get Session Status (Optional)

**Endpoint:** `GET /recordings/sessions/{session_id}/status`

**Purpose:** Check upload progress.

**Response:**
```json
{
  "session_id": "abc-123-def",
  "recording_id": "xyz-789-uvw",
  "status": "active",
  "chunks_uploaded": 3,
  "chunks_transcribed": 0,
  "progress": 0,
  "total_duration_ms": 90000
}
```

---

### 5. Get Chunk Config

**Endpoint:** `GET /recordings/chunk-config`

**Purpose:** Get chunking configuration for frontend.

**Response:**
```json
{
  "chunk_duration_seconds": 30,
  "chunk_duration_ms": 30000,
  "chunk_max_size_mb": 10,
  "recommended_format": "audio/m4a",
  "supported_formats": ["audio/m4a", "audio/mp4", "audio/wav", "audio/webm"]
}
```

---

### 6. Simple Upload (Short Recordings)

**Endpoint:** `POST /recordings`

**Purpose:** Direct upload for recordings < 30 seconds.

**Request (multipart/form-data):**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| file | File | Yes | Audio file |
| detected_language | string | No | Language code |

**Response:**
```json
{
  "id": "recording-id",
  "file_url": "https://storage.../file.m4a",
  "storage_path": "recordings/...",
  "created_at": "2025-12-01T12:00:00Z"
}
```

---

## Database Schema

### recordings table

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| session_id | UUID | Session identifier (for chunked uploads) |
| filename | TEXT | Original filename |
| storage_path | TEXT | Path in storage bucket |
| file_url | TEXT | Public URL (merged file for chunks) |
| status | TEXT | active / completed |
| total_chunks | INT | Number of chunks |
| total_duration_ms | BIGINT | Total duration |
| completed_at | TIMESTAMP | When session completed |
| user_id | UUID | Owner (optional) |
| created_at | TIMESTAMP | Creation time |

### recording_chunks table

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| recording_id | UUID | FK to recordings |
| chunk_number | INT | Sequence number |
| storage_path | TEXT | Path in storage |
| file_url | TEXT | Public URL |
| file_size | BIGINT | Size in bytes |
| duration_ms | INT | Duration |
| status | TEXT | uploaded / transcribed |
| created_at | TIMESTAMP | Creation time |

---

## Frontend Implementation

### Decision Logic

```javascript
// Pseudocode for frontend
let sessionStarted = false;
let sessionId = null;
let recordingId = null;
let chunkNumber = 0;

// Called every 30 seconds during recording
async function onChunkReady(audioBlob) {
  if (!sessionStarted) {
    // First chunk - start session
    const res = await fetch('/recordings/sessions/start', {
      method: 'POST',
      body: new FormData()
    });
    const data = await res.json();
    sessionId = data.session_id;
    recordingId = data.recording_id;
    sessionStarted = true;
  }

  chunkNumber++;

  // Upload chunk
  const formData = new FormData();
  formData.append('file', audioBlob, `chunk_${chunkNumber}.m4a`);
  formData.append('chunk_number', chunkNumber);
  formData.append('duration_ms', 30000);

  await fetch(`/recordings/sessions/${sessionId}/chunks`, {
    method: 'POST',
    body: formData
  });
}

// Called when recording stops
async function onRecordingStop(finalBlob) {
  if (sessionStarted) {
    // Long recording - complete session (triggers merge)
    const res = await fetch(`/recordings/sessions/${sessionId}/complete`, {
      method: 'POST'
    });
    const data = await res.json();
    // data.recording_id - use for transcription
    // data.file_url - merged audio file
  } else {
    // Short recording (< 30 sec) - simple upload
    const formData = new FormData();
    formData.append('file', finalBlob);

    const res = await fetch('/recordings', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    // data.id - use for transcription
  }
}
```

### Flow Summary

| Recording Duration | API Flow |
|--------------------|----------|
| < 30 seconds | `POST /recordings` (simple upload) |
| >= 30 seconds | `start` → `chunks` (repeat) → `complete` |

---

## Transcription Integration

After recording completes, use the **same recording_id** for transcription:

```
POST /api/transcription/orchestrator/recording/{recording_id}
```

The transcription API reads `file_url` from recordings table - it works the same whether:
- Short recording (direct upload)
- Long recording (chunks merged)

No changes needed to transcription API.

---

## Configuration

Settings in `app/core/config.py`:

```python
CHUNK_DURATION_SECONDS = 30  # Chunk duration
CHUNK_DURATION_MS = 30000    # Same in milliseconds
CHUNK_MAX_SIZE_MB = 10       # Maximum chunk file size
```
