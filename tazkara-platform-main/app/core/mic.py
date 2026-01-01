import datetime
import importlib

# import struct
from pathlib import Path
from typing import Any, List, Optional

# Optional imports for record_voice_auto_stop
try:
    import numpy as np
    import webrtcvad

    HAS_VAD_DEPENDENCIES = True
except ImportError:
    np = None  # type: ignore
    webrtcvad = None  # type: ignore
    HAS_VAD_DEPENDENCIES = False


def _load_module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        raise ImportError(
            f"{name} is required. Install it with " f"`pip install sounddevice soundfile`."
        ) from exc


def record_voice(
    duration_seconds: float = 5.0,
    sample_rate: int = 44_100,
    channels: int = 1,
    output_dir: Path | str = "recordings",
    filename: Optional[str] = None,
) -> Path:
    """Record audio from the default microphone and save it to a WAV file."""
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be greater than zero.")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename:
        target = output_path / filename
    else:
        timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        target = output_path / f"recording-{timestamp}.wav"

    frames = int(duration_seconds * sample_rate)

    sounddevice = _load_module("sounddevice")
    soundfile = _load_module("soundfile")

    recording = sounddevice.rec(
        frames,
        samplerate=sample_rate,
        channels=channels,
        dtype="float32",
    )
    sounddevice.wait()

    soundfile.write(target, recording, sample_rate)
    return target


def mic_speaking() -> Path:
    """Convenience wrapper that records five seconds of audio."""
    return record_voice()


def record_voice_auto_stop(  # noqa: C901
    max_duration_seconds: float = 60.0,
    silence_duration: float = 1.5,
    sample_rate: int = 16000,
    channels: int = 1,
    output_dir: Path | str = "recordings",
    filename: Optional[str] = None,
    sensitivity: int = 3,
) -> Path:
    """
    Record audio from microphone with automatic stop when user
    finishes speaking.

    This function automatically detects when the user starts and stops
    speaking using Voice Activity Detection (VAD), similar to ChatGPT
    voice mode.

    Args:
        max_duration_seconds: Maximum recording duration (safety limit)
        silence_duration: Seconds of silence before auto-stopping
        sample_rate: Audio sample rate (16000 Hz recommended for VAD)
        channels: Number of audio channels (1 for mono)
        output_dir: Directory to save the recording
        filename: Optional filename (auto-generated if not provided)
        sensitivity: VAD sensitivity (1-3, where 3 is most aggressive)

    Returns:
        Path to the saved WAV file

    Example:
        # User speaks, system auto-detects end of speech
        audio_file = record_voice_auto_stop()
    """
    if not HAS_VAD_DEPENDENCIES:
        raise ImportError(
            "webrtcvad and numpy are required for auto-stop recording. "
            "Install with: pip install webrtcvad numpy"
        )

    sounddevice = _load_module("sounddevice")
    soundfile = _load_module("soundfile")

    # VAD works best with 16kHz sample rate
    if sample_rate not in (8000, 16000, 32000, 48000):
        raise ValueError("sample_rate must be 8000, 16000, 32000, " "or 48000 Hz for VAD")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename:
        target = output_path / filename
    else:
        timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        target = output_path / f"recording-auto-{timestamp}.wav"

    # Initialize VAD
    vad = webrtcvad.Vad(sensitivity)

    # Frame duration for VAD (30ms is optimal)
    frame_duration_ms = 30
    frame_size = int(sample_rate * frame_duration_ms / 1000)

    # Track speech state
    frames: List[bytes] = []
    is_speaking = False
    silence_frames = 0
    silence_threshold = int(silence_duration / (frame_duration_ms / 1000))

    print("🎤 Listening... Start speaking!")
    print("   (Will auto-stop after 1.5s of silence)")

    # Recording stream
    recording_complete = False
    total_frames_recorded = 0
    max_frames = int(max_duration_seconds * sample_rate / frame_size)

    def audio_callback(indata, frame_count, time_info, status):
        nonlocal is_speaking, silence_frames, recording_complete
        nonlocal total_frames_recorded

        if recording_complete:
            return

        # Convert to bytes for VAD
        audio_int16 = (indata[:, 0] * 32767).astype(np.int16)
        audio_bytes = audio_int16.tobytes()

        # Process each 30ms frame
        for i in range(0, len(audio_bytes), frame_size * 2):
            if total_frames_recorded >= max_frames:
                recording_complete = True
                print("\n⏱️  Max duration reached!")
                raise sounddevice.CallbackStop()

            frame = audio_bytes[i : i + frame_size * 2]
            if len(frame) != frame_size * 2:
                continue

            # Check if frame contains speech
            try:
                is_speech = vad.is_speech(frame, sample_rate)
            except Exception:
                is_speech = False

            frames.append(frame)
            total_frames_recorded += 1

            if is_speech:
                if not is_speaking:
                    is_speaking = True
                    print("🗣️  Speaking detected...")
                silence_frames = 0
            else:
                if is_speaking:
                    silence_frames += 1

                    # Check if silence threshold reached
                    if silence_frames >= silence_threshold:
                        recording_complete = True
                        print("\n✅ Speech ended. Processing...")
                        raise sounddevice.CallbackStop()

    # Start streaming
    try:
        with sounddevice.InputStream(
            samplerate=sample_rate,
            channels=channels,
            dtype="float32",
            callback=audio_callback,
            blocksize=int(frame_size),
        ):
            while not recording_complete:
                sounddevice.sleep(100)
    except KeyboardInterrupt:
        print("\n🛑 Recording stopped by user")

    # Convert frames to audio array
    if frames:
        audio_bytes_combined = b"".join(frames)
        audio_array = np.frombuffer(audio_bytes_combined, dtype=np.int16)
        audio_float = audio_array.astype(np.float32) / 32767.0

        # Save to file
        soundfile.write(target, audio_float.reshape(-1, channels), sample_rate)
        print(f"💾 Saved: {target}")
        print(f"⏱️  Duration: {len(audio_float) / sample_rate:.2f} seconds")
    else:
        print("⚠️  No audio recorded")

    return target
