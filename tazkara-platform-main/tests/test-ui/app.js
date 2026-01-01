/**
 * Tazkara Flow Tester
 * Test Recording, Chunking, Celery & Transcription
 */

// ============================================================================
// STATE
// ============================================================================

const state = {
    apiUrl: 'http://localhost:8000',
    accessToken: '',
    sessionId: null,
    recordingId: null,
    chunks: [],
    isRecording: false,
};

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    // Load saved values
    state.apiUrl = localStorage.getItem('apiUrl') || 'http://localhost:8000';
    state.accessToken = localStorage.getItem('accessToken') || '';

    document.getElementById('api-url').value = state.apiUrl;
    document.getElementById('access-token').value = state.accessToken;

    // Get chunk config on load
    getChunkConfig();

    log('INFO', 'Tazkara Flow Tester initialized');
});

// ============================================================================
// API HELPER
// ============================================================================

async function apiCall(method, endpoint, body = null, isFormData = false) {
    const url = `${state.apiUrl}${endpoint}`;

    const headers = {};
    if (state.accessToken) {
        headers['Authorization'] = `Bearer ${state.accessToken}`;
    }
    if (!isFormData && body) {
        headers['Content-Type'] = 'application/json';
    }

    const options = {
        method,
        headers,
    };

    if (body) {
        options.body = isFormData ? body : JSON.stringify(body);
    }

    const startTime = Date.now();

    try {
        const response = await fetch(url, options);
        const duration = Date.now() - startTime;
        const data = await response.json();

        logApi(method, endpoint, response.status, duration);

        if (!response.ok) {
            throw new Error(data.detail || `HTTP ${response.status}`);
        }

        return { success: true, data };
    } catch (error) {
        logApi(method, endpoint, 'ERROR', Date.now() - startTime);
        return { success: false, error: error.message };
    }
}

// ============================================================================
// STEP 1: AUTHENTICATION
// ============================================================================

async function testConnection() {
    // Save values
    state.apiUrl = document.getElementById('api-url').value.replace(/\/$/, '');
    state.accessToken = document.getElementById('access-token').value;
    localStorage.setItem('apiUrl', state.apiUrl);
    localStorage.setItem('accessToken', state.accessToken);

    const resultEl = document.getElementById('auth-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Testing connection...';

    // Test health endpoint
    const healthResult = await apiCall('GET', '/api/health');

    if (!healthResult.success) {
        resultEl.className = 'result show error';
        resultEl.textContent = `Connection failed: ${healthResult.error}`;
        updateStepStatus('auth', 'error', 'Failed');
        return;
    }

    // Test user endpoint if token provided
    if (state.accessToken) {
        const userResult = await apiCall('GET', '/api/auth/user');

        if (userResult.success) {
            resultEl.className = 'result show success';
            resultEl.textContent = JSON.stringify({
                health: healthResult.data,
                user: userResult.data
            }, null, 2);
            updateStepStatus('auth', 'completed', 'Authenticated');
            log('SUCCESS', `Logged in as: ${userResult.data.email || userResult.data.id}`);
        } else {
            resultEl.className = 'result show error';
            resultEl.textContent = `Auth failed: ${userResult.error}\n\nHealth check passed, but token is invalid.`;
            updateStepStatus('auth', 'error', 'Token Invalid');
        }
    } else {
        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(healthResult.data, null, 2);
        updateStepStatus('auth', 'active', 'No Token');
        log('INFO', 'Connected without authentication');
    }
}

function openLogin() {
    const loginUrl = `${state.apiUrl}/api/auth/login/redirect`;
    window.open(loginUrl, '_blank');
    log('INFO', 'Opened login page in new tab');
}

// ============================================================================
// STEP 2: TRANSCRIPTION SETTINGS
// ============================================================================

async function getSettings() {
    const resultEl = document.getElementById('settings-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Loading settings...';

    const result = await apiCall('GET', '/api/auth/user/transcription-settings');

    if (result.success) {
        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);

        if (result.data.transcription_provider) {
            document.getElementById('provider').value = result.data.transcription_provider;
        }

        updateStepStatus('settings', 'completed', result.data.has_api_key ? 'Key Set' : 'Default');
        log('SUCCESS', 'Loaded transcription settings');
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
        updateStepStatus('settings', 'error', 'Failed');
    }
}

async function saveSettings() {
    const provider = document.getElementById('provider').value;
    const apiKey = document.getElementById('provider-api-key').value;

    const resultEl = document.getElementById('settings-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Saving settings...';

    const body = {
        transcription_provider: provider,
    };
    if (apiKey) {
        body.transcription_api_key = apiKey;
    }

    const result = await apiCall('PUT', '/api/auth/user/transcription-settings', body);

    if (result.success) {
        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);
        updateStepStatus('settings', 'completed', 'Saved');
        log('SUCCESS', `Settings saved: provider=${provider}`);
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
        updateStepStatus('settings', 'error', 'Failed');
    }
}

// ============================================================================
// STEP 3: RECORDING SESSION
// ============================================================================

async function startSession() {
    const resultEl = document.getElementById('session-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Starting session...';

    // No body needed - session_id is optional query param
    const result = await apiCall('POST', '/recordings/sessions/start', null, false);

    if (result.success) {
        state.sessionId = result.data.session_id;
        state.recordingId = result.data.recording_id;

        // Update UI
        document.getElementById('session-info').style.display = 'block';
        document.getElementById('current-session-id').textContent = state.sessionId;
        document.getElementById('current-recording-id').textContent = state.recordingId;
        document.getElementById('current-session-status').textContent = result.data.status;

        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);
        updateStepStatus('session', 'completed', 'Active');
        log('SUCCESS', `Session started: ${state.sessionId}`);
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
        updateStepStatus('session', 'error', 'Failed');
    }
}

async function getSessionStatus() {
    if (!state.sessionId) {
        alert('No active session. Start a session first.');
        return;
    }

    const resultEl = document.getElementById('session-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Loading status...';

    const result = await apiCall('GET', `/recordings/sessions/${state.sessionId}/status`);

    if (result.success) {
        document.getElementById('current-session-status').textContent = result.data.status;

        // Update progress
        updateProgress(result.data.progress, result.data.chunks_transcribed, result.data.chunks_uploaded);

        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);
        log('INFO', `Session status: ${result.data.status}, progress: ${result.data.progress}%`);
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
    }
}

async function deleteSession() {
    if (!state.sessionId) {
        alert('No active session.');
        return;
    }

    if (!confirm('Delete this session and all chunks?')) {
        return;
    }

    const result = await apiCall('DELETE', `/recordings/sessions/${state.sessionId}`);

    if (result.success) {
        state.sessionId = null;
        state.recordingId = null;
        state.chunks = [];

        document.getElementById('session-info').style.display = 'none';
        document.getElementById('chunks-list').innerHTML = '';
        document.getElementById('session-result').className = 'result';

        updateStepStatus('session', 'pending', 'Pending');
        updateStepStatus('chunks', 'pending', 'Pending');
        updateStepStatus('celery', 'pending', 'Pending');
        log('SUCCESS', 'Session deleted');
    } else {
        alert(`Failed to delete: ${result.error}`);
    }
}

// ============================================================================
// STEP 4: CHUNK UPLOAD
// ============================================================================

async function uploadChunk() {
    if (!state.sessionId) {
        alert('No active session. Start a session first.');
        return;
    }

    const fileInput = document.getElementById('audio-file');
    const chunkNumber = parseInt(document.getElementById('chunk-number').value);
    const durationMs = parseInt(document.getElementById('chunk-duration').value);
    const provider = document.getElementById('provider').value;

    if (!fileInput.files.length) {
        alert('Please select an audio file.');
        return;
    }

    const resultEl = document.getElementById('chunks-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Uploading chunk...';

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('chunk_number', chunkNumber);
    formData.append('duration_ms', durationMs);
    formData.append('provider', provider);

    const result = await apiCall('POST', `/recordings/sessions/${state.sessionId}/chunks`, formData, true);

    if (result.success) {
        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);

        // Increment chunk number for next upload
        document.getElementById('chunk-number').value = chunkNumber + 1;

        // Add to chunks list
        addChunkToList(result.data);

        updateStepStatus('chunks', 'completed', `${chunkNumber} uploaded`);
        updateStepStatus('celery', 'active', 'Processing...');
        log('SUCCESS', `Chunk ${chunkNumber} uploaded, job: ${result.data.transcription_job_id}`);

        // Refresh chunks list
        getChunks();
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
        updateStepStatus('chunks', 'error', 'Upload Failed');
    }
}

async function getChunks() {
    if (!state.sessionId) {
        return;
    }

    const result = await apiCall('GET', `/recordings/sessions/${state.sessionId}/chunks`);

    if (result.success) {
        state.chunks = result.data;
        renderChunksList(result.data);

        // Update celery status
        const transcribed = result.data.filter(c => c.status === 'transcribed').length;
        const total = result.data.length;

        if (total > 0) {
            updateProgress(Math.round((transcribed / total) * 100), transcribed, total);

            if (transcribed === total) {
                updateStepStatus('celery', 'completed', 'All Done');
            } else {
                updateStepStatus('celery', 'active', `${transcribed}/${total}`);
            }
        }
    }
}

function addChunkToList(chunk) {
    const list = document.getElementById('chunks-list');
    const item = document.createElement('div');
    item.className = 'chunk-item';
    item.id = `chunk-${chunk.chunk_id}`;
    item.innerHTML = `
        <span class="chunk-num">Chunk ${chunk.chunk_number}</span>
        <span class="chunk-status ${chunk.status}">${chunk.status}</span>
    `;
    list.appendChild(item);
}

function renderChunksList(chunks) {
    const list = document.getElementById('chunks-list');
    list.innerHTML = '';

    chunks.forEach(chunk => {
        const item = document.createElement('div');
        item.className = 'chunk-item';
        item.innerHTML = `
            <span class="chunk-num">Chunk ${chunk.chunk_number}</span>
            <span>${chunk.duration_ms ? (chunk.duration_ms / 1000) + 's' : '-'}</span>
            <span class="chunk-status ${chunk.status}">${chunk.status}</span>
        `;
        list.appendChild(item);
    });
}

// ============================================================================
// STEP 5: CELERY STATUS
// ============================================================================

async function checkProgress() {
    if (!state.sessionId) {
        alert('No active session.');
        return;
    }

    const resultEl = document.getElementById('celery-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Checking progress...';

    const result = await apiCall('GET', `/recordings/sessions/${state.sessionId}/status`);

    if (result.success) {
        updateProgress(result.data.progress, result.data.chunks_transcribed, result.data.chunks_uploaded);

        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);

        if (result.data.progress === 100) {
            updateStepStatus('celery', 'completed', 'Complete');
        } else {
            updateStepStatus('celery', 'active', `${result.data.progress}%`);
        }

        // Refresh chunks to update statuses
        getChunks();
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
    }
}

function openFlower() {
    window.open('http://localhost:5555', '_blank');
    log('INFO', 'Opened Flower dashboard');
}

function updateProgress(percentage, transcribed, total) {
    document.getElementById('transcription-progress').style.width = `${percentage}%`;
    document.getElementById('progress-text').textContent = `${percentage}%`;
    document.getElementById('chunks-transcribed').textContent = `${transcribed} / ${total}`;
}

// ============================================================================
// STEP 6: COMPLETE SESSION
// ============================================================================

async function completeSession() {
    if (!state.sessionId) {
        alert('No active session.');
        return;
    }

    const resultEl = document.getElementById('complete-result');
    resultEl.className = 'result show';
    resultEl.textContent = 'Completing session and merging chunks...';

    const result = await apiCall('POST', `/recordings/sessions/${state.sessionId}/complete`);

    if (result.success) {
        resultEl.className = 'result show success';
        resultEl.textContent = JSON.stringify(result.data, null, 2);

        updateStepStatus('complete', 'completed', 'Done!');
        log('SUCCESS', 'Session completed and merged');

        // Get final transcript
        await getFinalTranscript();
    } else {
        resultEl.className = 'result show error';
        resultEl.textContent = result.error;
        updateStepStatus('complete', 'error', 'Failed');
    }
}

async function getFinalTranscript() {
    // Get the recording with transcript
    const result = await apiCall('GET', `/recordings/${state.recordingId}`);

    if (result.success && result.data) {
        const transcriptBox = document.getElementById('transcript-box');
        transcriptBox.style.display = 'block';

        document.getElementById('final-transcript').textContent =
            result.data.transcript || 'No transcript available yet. Celery may still be processing.';
        document.getElementById('total-duration').textContent =
            result.data.total_duration_ms ? (result.data.total_duration_ms / 1000) + 's' : '-';
        document.getElementById('total-chunks').textContent =
            result.data.total_chunks || '-';
    }
}

// ============================================================================
// CHUNK CONFIG
// ============================================================================

async function getChunkConfig() {
    const result = await apiCall('GET', '/recordings/chunk-config');

    if (result.success) {
        document.getElementById('chunk-config').innerHTML = `
            <div><strong>Chunk Duration:</strong> ${result.data.chunk_duration_seconds}s</div>
            <div><strong>Max Recording:</strong> ${result.data.max_recording_minutes} minutes</div>
            <div><strong>Max Chunks:</strong> ${result.data.max_chunks}</div>
            <div><strong>Supported Formats:</strong> ${result.data.supported_formats?.join(', ')}</div>
        `;
    } else {
        document.getElementById('chunk-config').textContent = 'Failed to load config';
    }
}

// ============================================================================
// UI HELPERS
// ============================================================================

function updateStepStatus(step, state, text) {
    const stepEl = document.getElementById(`step-${step}`);
    const statusEl = document.getElementById(`${step}-status`);

    stepEl.className = 'flow-step';
    if (state === 'completed') stepEl.classList.add('completed');
    if (state === 'active') stepEl.classList.add('active');
    if (state === 'error') stepEl.classList.add('error');

    statusEl.textContent = text;
}

// ============================================================================
// CONSOLE LOGGING
// ============================================================================

function log(type, message) {
    const console = document.getElementById('console');
    const time = new Date().toLocaleTimeString();

    const line = document.createElement('div');
    line.className = 'console-line';
    line.innerHTML = `
        <span class="time">${time}</span>
        <span style="color: ${type === 'SUCCESS' ? '#00ff88' : type === 'ERROR' ? '#ff4757' : '#888'}">[${type}]</span>
        ${message}
    `;

    console.appendChild(line);
    console.scrollTop = console.scrollHeight;
}

function logApi(method, endpoint, status, duration) {
    const console = document.getElementById('console');
    const time = new Date().toLocaleTimeString();

    const isSuccess = typeof status === 'number' && status >= 200 && status < 300;
    const statusClass = isSuccess ? 'success' : 'error';

    const line = document.createElement('div');
    line.className = 'console-line';
    line.innerHTML = `
        <span class="time">${time}</span>
        <span class="method ${method}">${method}</span>
        <span class="url">${endpoint}</span>
        <span class="status ${statusClass}">${status}</span>
        <span style="color: #666">${duration}ms</span>
    `;

    console.appendChild(line);
    console.scrollTop = console.scrollHeight;
}

function clearConsole() {
    document.getElementById('console').innerHTML = '';
    log('INFO', 'Console cleared');
}

// ============================================================================
// AUTO REFRESH (Optional)
// ============================================================================

let refreshInterval = null;

function startAutoRefresh() {
    if (refreshInterval) return;

    refreshInterval = setInterval(() => {
        if (state.sessionId) {
            getChunks();
        }
    }, 3000);

    log('INFO', 'Auto-refresh started (every 3s)');
}

function stopAutoRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
        log('INFO', 'Auto-refresh stopped');
    }
}
