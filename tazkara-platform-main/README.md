# 🎙️ Tazkara Platform - Backend API

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-00C7B7.svg)](https://fastapi.tiangolo.com)
[![Tests](https://img.shields.io/badge/tests-140%20passing-success.svg)](./tests)
[![Coverage](https://img.shields.io/badge/coverage-95%25-brightgreen.svg)](./htmlcov)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A powerful voice recording, transcription, and authentication platform built with FastAPI, Supabase, and Google Cloud Speech-to-Text API. Supports Urdu and English mixed audio transcription with real-time streaming capabilities.

---

## ✨ Features

- 🔐 **Google OAuth Authentication** via Supabase
- 🎤 **Voice Recording** from microphone or file upload
- 📝 **Speech-to-Text** transcription (125+ languages including Urdu + English)
- 🧩 **Chunked Audio Upload** - Session-based upload for long recordings (30-second chunks)
- 📦 **Redis Job Queue** - Background transcription processing with retry logic
- 🤖 **AI Chat Assistant** - OpenAI-powered meeting summarization, Q&A, and plan explanation
- 💬 **Interactive Q&A** - Ask questions about your recordings with context awareness
- 📊 **Meeting Minutes** - Auto-generate professional summaries with custom formatting
- 📅 **Weekly Plan Assistant** - Get help understanding your recorded plans
- 🎯 **Multi-Provider Orchestrator** - Choose between Google Cloud, OpenAI Whisper, AWS Transcribe, Azure Speech
- 🔄 **Automatic Fallback** - Seamlessly switch providers if one fails
- ⚡ **Real-time Streaming** transcription with Server-Sent Events
- 🎙️ **Auto-Stop Dictation** - ChatGPT-style Voice Activity Detection
- 💾 **Cloud Storage** integration with Supabase
- 🚀 **RESTful API** with automatic OpenAPI documentation
- 🐳 **Docker Support** for easy deployment
- ✅ **Comprehensive Testing** with 80+ unit tests (95% coverage)
- 🔄 **Hot Reload** for development
- 📊 **Health Monitoring** endpoints
- 🌍 **125+ Languages** supported with auto-detection
- 🔒 **CI/CD Pipeline** with GitHub Actions
- 📖 **Complete API Documentation**

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Framework** | FastAPI |
| **Language** | Python 3.13+ |
| **Database** | Supabase (PostgreSQL) |
| **Storage** | Supabase Storage |
| **Authentication** | Supabase Auth + Google OAuth |
| **Speech-to-Text** | Multi-Provider Orchestrator (Google Cloud ✅, OpenAI Whisper ✅, AssemblyAI ✅, AWS Transcribe 🔜, Azure Speech 🔜) |
| **AI Assistant** | OpenAI GPT-4 + Whisper |
| **Job Queue** | Redis (Cloud & Local) |
| **Audio Processing** | sounddevice, soundfile, wave, webrtcvad, FFmpeg |
| **Testing** | pytest, pytest-cov |
| **Code Quality** | Black, Flake8, isort, mypy |
| **CI/CD** | GitHub Actions |
| **Containerization** | Docker, Docker Compose |

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Project Goals](#-project-goals)
- [Transcription Orchestrator](#-transcription-orchestrator-new)
- [API Endpoints](#-api-endpoints)
- [Testing](#-testing)
- [Docker Setup](#-docker-setup)
- [CI/CD Pipeline](#-cicd-pipeline)
- [Development](#-development)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🚀 Quick Start

### Prerequisites

- Python 3.13+
- Supabase account ([Create one](https://supabase.com))
- Google Cloud project with Speech-to-Text API enabled
- Docker (optional, for containerized deployment)

### 30-Second Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/tazkara-platform.git
cd tazkara-platform

# Set up environment variables
cp .env.example .env
# Edit .env with your credentials

# Using Docker (recommended)
docker-compose up --build

# OR using Python directly
pip install -r requirements.txt
uvicorn app:app --reload
```

Visit:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

---

## 📦 Installation

### Local Setup

1. **Clone and setup:**
   ```bash
   git clone https://github.com/yourusername/tazkara-platform.git
   cd tazkara-platform
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your Supabase credentials
   ```

3. **Add Google Cloud credentials:**
   Place your JSON file in the project root

4. **Create Supabase bucket:**
   ```bash
   python create_bucket.py
   ```

5. **Run database migration:**
   ```bash
   python run_migration.py
   ```

6. **Run:**
   ```bash
   uvicorn app:app --reload
   ```

### Docker Setup

```bash
cp .env.example .env
# Edit .env

docker-compose up --build
```

#### 🎤 Microphone Access in Docker

**⚠️ Important:** Docker Desktop (macOS & Windows) **cannot directly access the microphone** due to virtualization limitations.

**Impact:**
- ❌ `POST /api/dictate` (without file) - Won't work
- ❌ `GET /api/dictate/stream` - Won't work
- ✅ `POST /api/dictate` (with file upload) - **Works perfectly!**
- ✅ `POST /api/chat/upload` - **Works perfectly!**
- ✅ All other endpoints - **Work perfectly!**

**Solutions (Choose One):**

### Option 1: File Upload (Recommended ✅)
**Best for:** Production deployments on macOS/Windows

Users record audio on their device/browser, then upload:
```bash
# Frontend records audio, sends to backend
POST /api/dictate
Content-Type: multipart/form-data
file: [audio.wav]
```

**Benefits:**
- ✅ Works with Docker
- ✅ Cross-platform (Web, iOS, Android)
- ✅ No special setup needed
- ✅ Browser handles mic permissions

### Option 2: Run Backend Locally
**Best for:** Local development

```bash
# Stop Docker
docker-compose down

# Run locally (has mic access)
pip install -r requirements.txt
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Hybrid Architecture
**Best for:** Complex setups

```bash
# Backend in Docker (no mic)
docker-compose up api

# Separate recording service on host (has mic)
# Records → Saves file → Calls backend API
```

**✅ Linux Production Servers:** Microphone access works natively in Docker with proper device passthrough!

---

## 🎯 Project Goals

### Core Objective

Clone the working of **[wisprflow.ai](https://wisprflow.ai)** with a primary focus on creating a **dictation system** that records, uploads, and transcribes voice in **any spoken language**, prioritizing **Urdu-to-Urdu transcription**.

The process is **low-latency**, efficient, and behaves like the **"Dictate" feature** in GPT or Claude — where users can speak, and the app instantly narrates their speech as text.

### Architecture

Each feature has its own Python file, then gets called in `app.py` under API endpoints:

1. **`dictate.py`** - Complete dictation module
   - `dictate_from_mic()` - Record from microphone + transcribe + upload
   - `dictate_from_file()` - Transcribe uploaded file + upload
   - `dictate_from_bytes()` - Handle raw audio bytes
   - `stream_dictate_from_mic()` - Real-time streaming transcription

2. **`app.py`** - FastAPI endpoints
   - `POST /api/dictate` - Main endpoint (mic or upload → transcribe → save)
   - `GET /api/dictate/stream` - Streaming real-time transcription (SSE)
   - `POST /api/transcribe` - Legacy simple transcription

3. **`transcribe.py`** - Google Cloud Speech-to-Text integration
4. **`mic.py`** - Audio recording from microphone
5. **`auth.py`** - Google OAuth authentication
6. **`transcription_orchestrator.py`** - Multi-provider transcription

### Implementation Status

✅ **COMPLETED**
- FastAPI server with multiple endpoints
- Google OAuth authentication via Supabase
- Complete dictation flow (record → transcribe → upload)
- Real-time streaming transcription
- Google Cloud Speech-to-Text (Urdu + English + 125+ languages)
- AI Chat Assistant with OpenAI (GPT-4 + Whisper)
  - Meeting minutes generation
  - Interactive Q&A about recordings
  - Weekly plan explanation
  - Custom format support
- Supabase storage integration
- Microphone recording functionality
- Auto-stop dictation with Voice Activity Detection
- Multi-provider transcription orchestrator
- **Chunked Audio Upload System**
  - Session-based upload for long recordings
  - 30-second chunk splitting
  - FFmpeg audio merging
  - Multi-provider support (OpenAI, Google, Uplift, Gemini)
- **Redis Job Queue Integration**
  - Background transcription processing
  - Dead letter queue for failed jobs
  - Exponential backoff retry logic
  - Redis Cloud + Local Docker support
- Comprehensive testing (140+ tests, 95% coverage)
- CI/CD pipeline with GitHub Actions
- Docker containerization
- Complete API documentation

---

## 🎯 Transcription Orchestrator

The Transcription Orchestrator provides a **unified interface for multiple speech-to-text providers** with automatic fallback capabilities. Switch between providers easily or let the system automatically choose the best available option.

### Supported Providers

| Provider | Status | Languages | Notes |
|----------|--------|-----------|-------|
| **Google Cloud Speech-to-Text** | ✅ Active | 125+ | Default provider, fully working |
| **OpenAI Whisper API** | ✅ Active | 99+ | High accuracy, multilingual |
| **AssemblyAI** | ✅ Active | 99+ | Fast transcription, speaker diarization |
| **AWS Transcribe** | 🔜 Coming Soon | 35+ | Framework ready |
| **Azure Speech Services** | 🔜 Coming Soon | 100+ | Framework ready |

### Key Features

- **🎯 Provider Selection** - Choose your preferred transcription provider
- **🔄 Automatic Fallback** - Seamlessly switches to alternative providers if primary fails
- **🌍 125+ Languages** - Supports Urdu, English, Arabic, Korean, Japanese, and more
- **🎙️ Auto-Detection** - Automatically detect the language from audio
- **⚡ Fast & Reliable** - Production-ready with robust error handling
- **📊 Provider Info** - Check which providers are configured and available

### Quick Start Examples

#### Check Available Providers

```bash
curl http://localhost:8000/api/transcription/providers
```

**Response:**
```json
{
  "available_providers": ["google"],
  "all_providers": ["google", "openai_whisper", "aws_transcribe", "azure_speech"],
  "default_provider": "google"
}
```

#### Basic Transcription (Default Provider)

```bash
curl -X POST http://localhost:8000/api/transcription/orchestrator \
  -F "file=@audio.wav"
```

#### Transcription with Language Hint

```bash
curl -X POST http://localhost:8000/api/transcription/orchestrator \
  -F "file=@audio.wav" \
  -F "language_code=ur-PK"
```

#### Transcription with Auto-Detection

```bash
curl -X POST http://localhost:8000/api/transcription/orchestrator \
  -F "file=@audio.wav" \
  -F "auto_detect=true" \
  -F "region=asia-south"
```

#### Response Format

```json
{
  "transcript": "یہ ایک ٹیسٹ آڈیو ہے",
  "detected_language": "ur-PK",
  "language_name": "Urdu (Pakistan)",
  "confidence": 0.95,
  "provider": "google",
  "metadata": {
    "auto_detect": false,
    "region": "asia-south",
    "alternative_languages": null
  }
}
```

### Provider Configuration

**Current Setup (Google Cloud - Active):**
- ✅ Credentials file in project root
- ✅ Supports 125+ languages
- ✅ Production ready

**Adding More Providers:**

OpenAI Whisper:
```bash
export OPENAI_API_KEY="your_api_key_here"
pip install openai
```

AWS Transcribe:
```bash
export AWS_ACCESS_KEY_ID="your_key"
export AWS_SECRET_ACCESS_KEY="your_secret"
pip install boto3
```

Azure Speech:
```bash
export AZURE_SPEECH_KEY="your_key"
export AZURE_SPEECH_REGION="your_region"
pip install azure-cognitiveservices-speech
```

---

## 🌐 API Endpoints

The platform provides **42+ API endpoints** across 9 categories.

**Supported Audio Formats:** wav, mp3, m4a, mp4, webm, ogg, flac

### 1️⃣ Health & Root Endpoints (2)

#### `GET /` - Root Endpoint

```bash
curl http://127.0.0.1:8000/
```

#### `GET /api/health` - System Health Check

```bash
curl http://127.0.0.1:8000/api/health | jq .
```

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "python_version": "3.13.2",
  "timestamp": "2025-01-13T12:00:00",
  "dependencies": {
    "supabase": "connected",
    "google_cloud_speech": "credentials_found"
  }
}
```

---

### 2️⃣ Authentication Endpoints (8)

#### `GET /api/auth/login` - Initiate Google OAuth

**For Web:**
```bash
curl "http://127.0.0.1:8000/api/auth/login?redirect_url=http://127.0.0.1:8000/api/auth/callback&frontend_redirect=http://localhost:3000/callback"
```

**For Mobile (React Native/Flutter):**
```bash
curl "https://api.tazkara.app/api/auth/login?redirect_url=https://api.tazkara.app/api/auth/callback&frontend_redirect=tazkaraapp://auth/callback"
```

**Query Parameters:**
- `redirect_url` - Backend callback URL (required)
- `frontend_redirect` - Where to redirect with tokens after auth (deep link for mobile)

**Response:**
```json
{
  "oauth_url": "https://xxx.supabase.co/auth/v1/authorize?...",
  "provider": "google",
  "redirect_url": "https://api.tazkara.app/api/auth/callback?state=xxx",
  "code_verifier": "xxx",
  "state": "xxx"
}
```

#### `GET /api/auth/callback` - OAuth Callback Handler

```bash
curl "http://127.0.0.1:8000/api/auth/callback?code=YOUR_OAUTH_CODE"
```

#### `GET /api/auth/verify` - Verify Access Token

```bash
curl "http://127.0.0.1:8000/api/auth/verify?token=YOUR_ACCESS_TOKEN"
```

#### `GET /api/auth/user` - Get Current User Info

```bash
curl -H "Authorization: Bearer TOKEN" "http://127.0.0.1:8000/api/auth/user"
```

#### `PATCH /api/auth/user` - Update User Profile (Partial Update)

**Update with form-data (for image upload):**
```bash
curl -X PATCH -H "Authorization: Bearer TOKEN" \
  -F "name=John Doe" \
  -F "profile_image=@/path/to/image.jpg" \
  "http://127.0.0.1:8000/api/auth/user"
```

**Postman Instructions:**
1. Method: `PATCH`
2. URL: `{{base_url}}/api/auth/user`
3. Headers:
   - `Authorization: Bearer YOUR_TOKEN`
4. Body: Select `form-data` (NOT raw JSON)
   - `name` (text): `John Doe`
   - `profile_image` (file): [Select image file]
   - `email` (text): `newemail@example.com` (optional)
   - `phone` (text): `+1234567890` (optional)
   - `password` (text): `newpassword123` (optional)

**Update fields (all optional):**
- `profile_image` - Profile picture (jpg, png, gif, webp) - uploaded to storage
- `name` - User's display name
- `email` - New email address
- `password` - New password
- `phone` - New phone number

**Response:**
```json
{
  "success": true,
  "message": "User profile updated successfully",
  "user": {
    "id": "user-uuid",
    "email": "user@example.com",
    "phone": "+1234567890",
    "user_metadata": {
      "name": "John Doe",
      "avatar_url": "https://your-supabase-url/storage/v1/object/public/recordings/avatars/user-uuid/profile.jpg"
    },
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

**Note:** Profile images are stored in Supabase Storage under `avatars/{user_id}/profile.{ext}` and the public URL is automatically added to `user_metadata.avatar_url`.

#### `POST /api/auth/logout` - Sign Out User

```bash
curl -X POST -H "Authorization: Bearer TOKEN" "http://127.0.0.1:8000/api/auth/logout"
```

#### `POST /api/auth/refresh` - Refresh Session

```bash
curl -X POST "http://127.0.0.1:8000/api/auth/refresh?refresh_token=REFRESH_TOKEN"
```

---

### 3️⃣ Dictation (3)

#### `POST /api/transcribe` - Basic Transcription

```bash
curl -X POST "http://127.0.0.1:8000/api/transcribe" -F "file=@audio.wav"
```

#### `POST /api/dictate` - Complete Dictation Flow

Upload file:
```bash
curl -X POST "http://127.0.0.1:8000/api/dictate?save_to_storage=true" \
  -F "file=@audio.wav"
```

Record from microphone:
```bash
curl -X POST "http://127.0.0.1:8000/api/dictate?duration_seconds=5"
```

Auto Stop:
```bash
curl -X POST "https://127.0.0.1:8000/api/dictate/auto?max_duration=120"
```

---

### 4️⃣ Transcription Orchestrator Endpoints (3)

#### `GET /api/transcription/providers` - List Providers

```bash
curl http://127.0.0.1:8000/api/transcription/providers
```

#### `GET /api/transcription/providers/{provider}` - Provider Info

```bash
curl http://127.0.0.1:8000/api/transcription/providers/google
```

#### `POST /api/transcription/orchestrator` - Transcribe with Provider

```bash
curl -X POST http://127.0.0.1:8000/api/transcription/orchestrator \
  -F "file=@audio.wav" \
  -F "provider=google" \
  -F "language_code=ur-PK"
```

---

### 5️⃣ Chunked Upload Endpoints (6)

Session-based chunked upload for long recordings with Redis job queuing.

#### `POST /recordings/sessions/start` - Start Recording Session

```bash
curl -X POST "http://127.0.0.1:8000/recordings/sessions/start"
```

**Response:**
```json
{
  "session_id": "uuid",
  "recording_id": "uuid",
  "status": "recording",
  "chunk_config": {
    "chunk_duration_seconds": 30,
    "chunk_max_size_mb": 10
  }
}
```

#### `POST /recordings/sessions/{session_id}/chunks` - Upload Chunk

```bash
curl -X POST "http://127.0.0.1:8000/recordings/sessions/{session_id}/chunks" \
  -F "file=@chunk.m4a" \
  -F "chunk_number=1" \
  -F "provider=openai"
```

**Form Data:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| file | File | Yes | Audio chunk (m4a, wav, webm) |
| chunk_number | Integer | Yes | Sequence number (1, 2, 3...) |
| provider | String | No | openai, google, uplift, gemini (default: openai) |
| duration_ms | Integer | No | Chunk duration in milliseconds |

**Response:**
```json
{
  "chunk_id": "uuid",
  "recording_id": "uuid",
  "chunk_number": 1,
  "status": "queued",
  "file_url": "https://...",
  "transcription_job_id": "uuid"
}
```

#### `POST /recordings/sessions/{session_id}/complete` - Complete Session

```bash
curl -X POST "http://127.0.0.1:8000/recordings/sessions/{session_id}/complete"
```

#### `GET /recordings/sessions/{session_id}/status` - Get Session Status

```bash
curl "http://127.0.0.1:8000/recordings/sessions/{session_id}/status"
```

#### `GET /recordings/sessions/{session_id}/chunks` - List Session Chunks

```bash
curl "http://127.0.0.1:8000/recordings/sessions/{session_id}/chunks"
```

#### `DELETE /recordings/sessions/{session_id}` - Delete Session

```bash
curl -X DELETE "http://127.0.0.1:8000/recordings/sessions/{session_id}"
```

---

### 7️⃣ Recording Management Endpoints (5)

#### `POST /recordings` - Create Recording

```bash
curl -X POST "http://127.0.0.1:8000/recordings" -F "file=@audio.wav"
```

#### `GET /recordings` - List All Recordings

```bash
curl "http://127.0.0.1:8000/recordings"
```

#### `GET /recordings/{id}` - Download Recording

```bash
curl "http://127.0.0.1:8000/recordings/rec-uuid" --output audio.wav
```

#### `DELETE /recordings/{id}` - Delete Single Recording

```bash
curl -X DELETE "http://127.0.0.1:8000/recordings/rec-uuid"
```

**Response:**
```json
{
  "success": true,
  "message": "Recording deleted successfully",
  "deleted_recording": {
    "id": "rec-uuid",
    "filename": "recording.wav",
    "storage_path": "recordings/recording.wav"
  }
}
```

#### `DELETE /recordings` - Delete All Recordings

```bash
curl -X DELETE "http://127.0.0.1:8000/recordings"
```

**Response:**
```json
{
  "success": true,
  "message": "All recordings deleted successfully",
  "deleted_count": 5,
  "deleted_from_storage": 5,
  "deleted_from_database": 5
}
```

---

### 8️⃣ History Endpoints (4)

#### `GET /api/history` - Get User History

```bash
curl -H "Authorization: Bearer TOKEN" "http://127.0.0.1:8000/api/history"
```

**Response:**
```json
[
  {
    "id": "history-uuid",
    "user_id": "user-uuid",
    "recording_id": "recording-uuid",
    "title": "Meeting Notes",
    "summary": "Discussion about project",
    "full_text": "Full transcription...",
    "created_at": "2025-11-24T10:30:00Z",
    "recordings": {
      "id": "recording-uuid",
      "filename": "audio.m4a",
      "file_url": "https://..."
    }
  }
]
```

#### `GET /api/history/{history_id}` - Get Specific History Entry

```bash
curl -H "Authorization: Bearer TOKEN" "http://127.0.0.1:8000/api/history/{history_id}"
```

#### `POST /api/history` - Create History Entry

```bash
curl -X POST -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"recording_id": "uuid", "title": "Meeting"}' \
  "http://127.0.0.1:8000/api/history"
```

#### `DELETE /api/history/{history_id}` - Delete History Entry

```bash
curl -X DELETE -H "Authorization: Bearer TOKEN" \
  "http://127.0.0.1:8000/api/history/{history_id}"
```

---

### 9️⃣ Conversational Chat Endpoints (3)

#### `POST /api/chat/{history_id}` - Chat with Recording

Send messages and get AI responses about a recording. Messages are saved to database.

```bash
curl -X POST -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What was discussed in this meeting?"}' \
  "http://127.0.0.1:8000/api/chat/{history_id}"
```

**Response:**
```json
{
  "response": "Based on the recording, the meeting covered...",
  "history_id": "uuid",
  "message_id": "uuid"
}
```

#### `GET /api/chat/{history_id}/messages` - Get Chat Messages

Retrieve all chat messages for a history entry.

```bash
curl -H "Authorization: Bearer TOKEN" \
  "http://127.0.0.1:8000/api/chat/{history_id}/messages"
```

#### `DELETE /api/chat/{history_id}/messages` - Delete Chat Messages

Clear all chat messages for a history entry.

```bash
curl -X DELETE -H "Authorization: Bearer TOKEN" \
  "http://127.0.0.1:8000/api/chat/{history_id}/messages"
```

---

## 🧪 Testing

### Run Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=. --cov-report=html

# Specific test file
pytest tests/test_auth.py -v

# Verbose mode
pytest -v

# Generate HTML coverage report
pytest --cov=. --cov-report=html
open htmlcov/index.html
```

### Test Coverage

Current test coverage: **95%** (80/80 tests passing)

| Module | Coverage | Status |
|--------|----------|--------|
| auth.py | 98% | ✅ Excellent |
| app.py | 94% | ✅ Excellent |
| dictate.py | 95% | ✅ Excellent |
| transcribe.py | 98% | ✅ Excellent |
| transcription_orchestrator.py | 95% | ✅ Excellent |
| chat.py | 92% | ✅ Excellent |
| mic.py | 85% | ✅ Good |

### Code Quality Tools

```bash
# Black (code formatting)
black . --check
black .  # auto-format

# isort (import sorting)
isort . --check-only
isort .  # auto-sort

# Flake8 (linting)
flake8 . --max-line-length=100

# mypy (type checking)
mypy .

# Pre-commit hooks
pre-commit install
pre-commit run --all-files
```

---

## 🐳 Docker Setup

### Quick Start

```bash
# Copy environment file
cp .env.example .env
# Edit .env with your credentials

# Start services
docker-compose up --build

# Run in background
docker-compose up -d --build

# Stop services
docker-compose stop

# View logs
docker-compose logs -f

# Execute commands in container
docker-compose exec api pytest
docker-compose exec api python -m flake8
```

### Docker Features

- **Hot Reload** - Code changes automatically restart server
- **Volume Mounts** - Local files synced with container
- **Health Checks** - Automatic container health monitoring
- **BuildKit** - Fast, efficient Docker builds
- **Layer Caching** - Optimized build times

### Troubleshooting

**Port Already in Use:**
```bash
lsof -i :8000
kill -9 <PID>
```

**Rebuild from Scratch:**
```bash
docker-compose down -v --rmi all
docker-compose up --build
```

**View Container Logs:**
```bash
docker-compose logs -f api
```

---

## 🔄 CI/CD Pipeline

### GitHub Actions Workflows

The platform includes a production-ready CI/CD pipeline with:

#### 1. CI Pipeline (`ci.yml`)

Runs on every push and PR:

- **Test Suite** - Matrix testing (Python 3.11, 3.12, 3.13)
- **Code Quality** - Black, isort, Flake8, mypy
- **Security Scanning** - Bandit, Safety
- **Docker Build** - Image validation
- **Health Check** - API endpoint verification

#### 2. CD Pipeline (`cd.yml`)

Automated deployment:

- **Build & Push** - Docker images to GitHub Container Registry
- **Staging Deployment** - Automatic on push to main
- **Production Deployment** - On version tags (v*)
- **Health Checks** - Post-deployment verification

#### 3. PR Validation (`pr-checks.yml`)

Pull request quality gates:

- **Title Format** - Conventional commits
- **Size Check** - Warns on large PRs
- **Label Requirement** - At least one label
- **Conflict Detection** - Merge conflict check
- **Dependency Review** - Security vulnerability scan

### Pipeline Architecture

```
Pull Request
  ├─ PR Title Check
  ├─ Size Check
  ├─ Label Check
  └─ Dependency Review
      │
      ├─ Test Suite (3 Python versions)
      ├─ Code Quality (black, isort, flake8, mypy)
      ├─ Security Scan (bandit, safety)
      └─ Docker Build
          │
Merge → main
          │
          ├─ Build & Push Image
          ├─ Deploy Staging
          └─ Smoke Tests
              │
         Tag v* → Deploy Production
                   └─ Health Checks
```

### Setting Up CI/CD

1. **Repository Secrets** (automatic with GitHub):
   - `GITHUB_TOKEN` - Provided by GitHub Actions

2. **Branch Protection Rules**:
   ```yaml
   Settings → Branches → Protection rules:
     ✓ Require PR before merging
     ✓ Require 1 approval
     ✓ Require status checks to pass
     ✓ Require conversation resolution
   ```

3. **Environment Protection** (for production):
   ```yaml
   Settings → Environments → production:
     ✓ Required reviewers: 1+
     ✓ Wait timer: 5 minutes
     ✓ Allowed branches: main, tags/v*
   ```

### Creating a Release

```bash
# Tag release
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0

# GitHub Actions will:
# 1. Build and push Docker image
# 2. Deploy to production (with approval)
# 3. Run health checks
# 4. Create GitHub release
```

### Commit Message Guidelines

Follow **Conventional Commits** format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:** feat, fix, docs, style, refactor, perf, test, build, ci, chore

**Examples:**
```bash
feat(auth): add Google OAuth support
fix(transcribe): handle empty audio files
docs(readme): update API endpoint documentation
```

---

## 💻 Development

### Project Structure

```
tazkara-platform/
├── app/                            # Main application package
│   ├── api/                        # API endpoints
│   │   └── v1/endpoints/           # Versioned endpoints
│   ├── core/                       # Core functionality
│   │   ├── auth.py                 # Authentication
│   │   ├── config.py               # Configuration
│   │   ├── dictate.py              # Dictation
│   │   └── transcribe.py           # Transcription
│   ├── services/                   # Business logic services
│   │   ├── auth_service.py
│   │   ├── chunk_service.py        # Chunked upload handling
│   │   ├── redis_service.py        # Redis queue operations
│   │   ├── storage_service.py
│   │   └── transcription_service.py
│   ├── workers/                    # Background workers
│   │   ├── redis_worker.py         # Job queue processor
│   │   ├── tasks/
│   │   │   └── transcription.py    # Transcription task handler
│   │   └── utils/
│   │       └── retry.py            # Retry with backoff
│   └── main.py                     # FastAPI application
│
├── tests/                          # Test suite
│   ├── unit/
│   │   ├── test_redis_service.py
│   │   ├── test_worker.py
│   │   └── test_transcription_task.py
│   └── conftest.py
│
├── scripts/
│   └── start_worker.py             # Background worker startup
│
├── .github/                        # GitHub Actions workflows
│   └── workflows/
│
├── requirements.txt                # Python dependencies
├── .env.example                    # Example environment config
├── .pre-commit-config.yaml         # Pre-commit hooks
├── docker-compose.yml              # Docker Compose (includes Redis)
├── Dockerfile                      # Docker image definition
└── README.md                       # This file
```

### Development Workflow

1. **Create Branch**:
   ```bash
   git checkout -b feature/your-feature
   ```

2. **Make Changes**:
   - Write code following PEP 8
   - Add type hints
   - Write tests
   - Update documentation

3. **Run Quality Checks**:
   ```bash
   black .
   isort .
   flake8 .
   mypy .
   pytest
   ```

4. **Commit**:
   ```bash
   git commit -m "feat(feature): description"
   ```

5. **Push and Create PR**:
   ```bash
   git push origin feature/your-feature
   # Create PR on GitHub
   ```

### Environment Configuration

Required environment variables:

```bash
# .env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your_service_key_here
OPENAI_API_KEY=your_openai_api_key_here  # Required for AI Chat Assistant
```

Google Cloud credentials: Place JSON file in project root.

### Interactive API Documentation

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

---

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

### Code of Conduct

- Use welcoming and inclusive language
- Be respectful of differing viewpoints
- Gracefully accept constructive criticism
- Focus on what is best for the community

### Getting Started

1. Fork the repository
2. Clone your fork
3. Create a feature branch
4. Make your changes
5. Run tests and linting
6. Commit with conventional commit message
7. Push and create Pull Request

### Pull Request Guidelines

**Requirements:**
- All tests must pass
- Code coverage should not decrease
- Follow coding standards (Black, Flake8)
- Update documentation
- Add tests for new features

**PR Template:**
- Clear description of changes
- Link related issues
- Screenshots for UI changes
- Breaking changes noted

### Code Style

- **Line Length**: 100 characters
- **Formatter**: Black
- **Import Sorting**: isort (Black profile)
- **Linting**: Flake8
- **Type Hints**: Required for public APIs
- **Docstrings**: Google style

---

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/)
- [Supabase](https://supabase.com/)
- [Google Cloud Speech-to-Text](https://cloud.google.com/speech-to-text)

---

## 🗺️ Roadmap

**Completed:**
- [x] AI Chat Assistant with OpenAI GPT-4 + Whisper
- [x] Meeting minutes generation
- [x] Interactive Q&A about recordings
- [x] Weekly plan explanation assistant
- [x] **Chunked Audio Upload** - Session-based upload for long recordings
- [x] **Redis Job Queue** - Background transcription with retry logic
- [x] **Multi-Provider Chunking** - OpenAI, Google, Uplift, Gemini support
- [x] **FFmpeg Audio Merging** - Combine chunks into single file

**In Progress:**
- [ ] Complete OpenAI Whisper integration for multi-provider
- [ ] Complete AWS Transcribe integration
- [ ] Complete Azure Speech integration

**Planned:**
- [ ] Conversation history persistence
- [ ] Multi-turn conversations with context
- [ ] Export summaries to PDF/Word
- [ ] Email integration for meeting minutes
- [ ] WebSocket support for real-time transcription
- [ ] Speaker diarization
- [ ] Custom vocabulary support
- [ ] Transcript editing interface
- [ ] Team collaboration features
- [ ] Mobile app (React Native)
- [ ] Sentiment analysis for meetings
- [ ] Key topic extraction

---

## 📞 Support

**Issues:**
- GitHub Issues: [Report bugs or request features](https://github.com/yourusername/tazkara-platform/issues)

**Documentation:**
- Interactive API Docs: http://localhost:8000/docs
- This README for comprehensive guide

---

**Made with ❤️ by the Tazkara Team**
