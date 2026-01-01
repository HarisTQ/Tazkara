# Chunked Recording Flow - Frontend Guide

## Issue Summary
Recordings fail with `400 Bad Request` or `Object not found` because the session is not being completed after uploading chunks.

---

## How Chunked Recording Works

### Step 1: Create Session
```
POST /recordings/sessions
```
**Response:**
```json
{
  "session_id": "414e7bc6-4521-4510-8fee-187ee3f135c8",
  "recording_id": "687014a4-df6a-479e-8d56-8b46662cc097"
}
```

### Step 2: Upload Chunks (Loop)
```
POST /recordings/sessions/{session_id}/chunks
```
- Upload each chunk (every 5-10 seconds of audio)
- Include `chunk_number` (1, 2, 3, ...)
- Include `duration_ms` (chunk duration)

### Step 3: Complete Session ⚠️ CRITICAL!
```
POST /recordings/sessions/{session_id}/complete
```
**This step is REQUIRED!** It:
1. Merges all chunks into one audio file
2. Uploads merged file to storage
3. Updates `storage_path` in database
4. Marks session as "completed"

### Step 4: Transcribe
```
POST /api/transcription/orchestrator/recording/{recording_id}
```
Only works AFTER session is completed!

---

## Current Problem

### What's Happening:
1. Frontend creates session ✅
2. Frontend uploads chunks ✅
3. Frontend skips "complete session" ❌
4. Frontend tries to transcribe immediately ❌

### Why It Fails:
- `storage_path` is still `sessions/{session_id}` (a directory)
- Should be `recordings/{recording_id}/recording_xxx.m4a` (actual file)
- Backend can't download a directory → `400 Bad Request`

---

## Database State

### Before Complete (BROKEN):
| Field | Value |
|-------|-------|
| storage_path | `sessions/414e7bc6-...` |
| status | `active` |
| file_url | `NULL` |

### After Complete (WORKING):
| Field | Value |
|-------|-------|
| storage_path | `recordings/687014a4-.../recording_687014a4-....m4a` |
| status | `completed` |
| file_url | `https://...supabase.co/storage/v1/object/public/...` |

---

## Frontend Fix Required

### Option A: Always Complete Session
```javascript
// After recording stops
await api.post(`/recordings/sessions/${sessionId}/complete`);

// Then transcribe
await api.post(`/api/transcription/orchestrator/recording/${recordingId}`);
```

### Option B: Complete Before Transcribe
```javascript
// Check if session needs completing
const status = await api.get(`/recordings/sessions/${sessionId}/status`);

if (status.status === 'active') {
  await api.post(`/recordings/sessions/${sessionId}/complete`);
}

// Then transcribe
await api.post(`/api/transcription/orchestrator/recording/${recordingId}`);
```

---

## Short Recordings (< 10 seconds)

For very short recordings (like 9 seconds):
- Only 1-2 chunks may be uploaded
- Session STILL needs to be completed
- The merge step combines even a single chunk into the final file

---

## API Endpoints Reference

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/recordings/sessions` | POST | Create new session |
| `/recordings/sessions/{session_id}/chunks` | POST | Upload a chunk |
| `/recordings/sessions/{session_id}/complete` | POST | **COMPLETE SESSION** |
| `/recordings/sessions/{session_id}/status` | GET | Check session status |
| `/api/transcription/orchestrator/recording/{recording_id}` | POST | Transcribe recording |

---

## Error Messages

### If session not completed:
```json
{
  "detail": "Recording session is still active. Please complete the session first by calling POST /recordings/sessions/{session_id}/complete"
}
```

### If storage path invalid:
```json
{
  "detail": "Recording has invalid storage path. Session may not have been merged properly. Status: active, path: sessions/xxx"
}
```

---

## Flow Diagram

```
[Start Recording]
       ↓
[Create Session] → session_id, recording_id
       ↓
[Upload Chunk 1] → chunk saved to sessions/{session_id}/chunk_0001.m4a
       ↓
[Upload Chunk 2] → chunk saved to sessions/{session_id}/chunk_0002.m4a
       ↓
[Stop Recording]
       ↓
[Complete Session] ← ⚠️ DON'T SKIP THIS!
       ↓
    (Backend merges chunks)
       ↓
    (Uploads to recordings/{recording_id}/recording_xxx.m4a)
       ↓
    (Updates database with correct storage_path)
       ↓
[Transcribe] → Works! ✅
```

---

---

## CURRENT BUG: Chunks Not Being Uploaded!

### What We See in Logs:
```
POST /recordings/sessions/start          ← ✅ Session created
                                         ← ❌ NO CHUNK UPLOADS!
POST /recordings/sessions/.../complete   ← ✅ Session completed (but nothing to merge!)
POST /api/transcription/...              ← ❌ FAILS - no file exists
```

### What Should Happen:
```
POST /recordings/sessions/start          ← Session created
POST /recordings/sessions/.../chunks     ← Chunk 1 uploaded
POST /recordings/sessions/.../chunks     ← Chunk 2 uploaded
POST /recordings/sessions/.../chunks     ← Final chunk uploaded
POST /recordings/sessions/.../complete   ← Session completed (chunks merged!)
POST /api/transcription/...              ← SUCCESS!
```

### Frontend Must Upload Chunks During Recording!

```javascript
// During recording - upload chunks every X seconds
const uploadChunk = async (blob, chunkNumber) => {
  const formData = new FormData();
  formData.append('file', blob, `chunk_${chunkNumber}.m4a`);
  formData.append('chunk_number', chunkNumber);
  formData.append('duration_ms', chunkDurationMs);

  await api.post(
    `/recordings/sessions/${sessionId}/chunks`,
    formData,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  );
};

// On stop - upload final chunk before completing
const handleStop = async () => {
  recorder.stop();

  // IMPORTANT: Upload final chunk!
  const finalBlob = getFinalAudioBlob();
  await uploadChunk(finalBlob, currentChunkNumber);

  // Then complete
  await completeSession();
};
```

### Even Short Recordings Need At Least 1 Chunk!
- 5 second recording → 1 chunk
- 30 second recording → 3-6 chunks (depending on interval)
- 0 chunks = transcription WILL FAIL

---

## Questions?

Contact backend team if:
1. Complete endpoint returns error
2. Chunks upload fails
3. Transcription still fails after completing session
