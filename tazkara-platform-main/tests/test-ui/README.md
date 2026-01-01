# Tazkara Flow Tester

Visual testing interface for the Recording & Transcription system.

## How to Use

### Option 1: Open directly in browser
```bash
# Just open the HTML file
open tests/test-ui/index.html
```

### Option 2: Serve with Python
```bash
cd tests/test-ui
python -m http.server 3000
# Open http://localhost:3000
```

### Option 3: Serve with Node
```bash
cd tests/test-ui
npx serve .
# Open http://localhost:3000
```

## Prerequisites

Make sure these are running:

```bash
# Terminal 1: Redis
redis-server

# Terminal 2: Celery Worker
celery -A app.workers.celery_app worker --loglevel=info --concurrency=2

# Terminal 3: FastAPI
uvicorn app.main:app --reload --port 8000

# Terminal 4: Flower (Optional - for monitoring)
celery -A app.workers.celery_app flower --port=5555
```

Or use Docker:
```bash
docker-compose up -d
```

## Testing Steps

1. **Test Connection** - Verify API is reachable
2. **Login** - Get access token via Google OAuth
3. **Set Provider** - Choose transcription provider (OpenAI, Google, etc.)
4. **Start Session** - Create new recording session
5. **Upload Chunks** - Upload audio files as chunks
6. **Check Progress** - Watch Celery transcribe in parallel
7. **Complete** - Merge chunks and get final transcript

## Files

- `index.html` - UI structure
- `styles.css` - Styling
- `app.js` - API calls and logic

## Screenshots

```
┌─────────────────────────────────────────────────────────────────┐
│  [1] Auth  →  [2] Settings  →  [3] Session  →  [4] Chunks  →   │
│                                                                 │
│  [5] Celery  →  [6] Complete                                   │
└─────────────────────────────────────────────────────────────────┘

Each step shows:
- Status indicator (pending/active/completed/error)
- Action buttons
- API response
- Console log
```
