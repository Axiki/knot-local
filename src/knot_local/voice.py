"""Opt-in local speech recognition. No audio is intentionally stored in history."""
from pathlib import Path
import threading
import wave

REQUIRED_FILES = ("model.bin", "config.json", "tokenizer.json")
LANGUAGES = {"Auto": None, "Arabic": "ar", "French": "fr", "English": "en"}

def local_model(model):
    selected = Path(model).expanduser()
    if not selected.is_dir() or any(not (selected / filename).is_file() for filename in REQUIRED_FILES):
        raise ValueError("Select a downloaded faster-whisper model folder containing model.bin, config.json and tokenizer.json.")
    return str(selected)

def transcribe(source, model, language=None):
    model_path = local_model(model)
    # Use only the explicit local directory; the tokenizer file is required too.
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Install the optional voice dependencies: pip install '.[voice]'") from exc
    engine = WhisperModel(model_path, device="cpu", compute_type="int8", local_files_only=True)
    segments, _info = engine.transcribe(source, language=language, task="transcribe", vad_filter=True)
    transcript = "".join(s.text for s in segments).strip()
    if not transcript:
        raise ValueError("No speech detected. Try speaking closer to your microphone.")
    return transcript

class Recorder:
    """Limit capture to 10 minutes at 16 kHz mono; memory only until stop."""
    rate = 16000
    max_frames = rate * 600
    def __init__(self):
        self.stream = None
        self.chunks = []
        self.frames = 0
        self.lock = threading.Lock()
        self.overflowed = False

    def start(self):
        import sounddevice as sd
        if self.stream is not None:
            raise RuntimeError("Already recording")
        self.chunks.clear()
        self.frames = 0
        self.overflowed = False
        def callback(data, frames, _time, status):
            with self.lock:
                self.overflowed |= bool(status)
                count = min(frames, self.max_frames - self.frames)
                if count > 0:
                    self.chunks.append(bytes(data)[:count*2])
                    self.frames += count
        self.stream = sd.RawInputStream(samplerate=self.rate, channels=1, dtype="int16", callback=callback)
        try:
            self.stream.start()
        except Exception:
            self.stream.close()
            self.stream = None
            raise

    def stop(self):
        if self.stream is None:
            raise RuntimeError("Not recording")
        stream, self.stream = self.stream, None
        try:
            stream.stop()
        finally:
            stream.close()
        with self.lock:
            blocks, self.chunks = self.chunks, []
        return b"".join(blocks)

    def discard(self):
        if self.stream is not None:
            self.stop()
        self.chunks.clear()

def write_wav(path, pcm):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(Recorder.rate)
        out.writeframes(pcm)
