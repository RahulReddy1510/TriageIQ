import logging
from pathlib import Path

from app.core.config import Settings

logger = logging.getLogger(__name__)


class TranscriptionService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model = None

    def transcribe(self, file_path: Path) -> str:
        try:
            model = self._load_model()
            segments, _info = model.transcribe(str(file_path), beam_size=5)
            text = " ".join(segment.text.strip() for segment in segments)
            return text.strip() or "Audio was processed but no speech was detected."
        except Exception as exc:
            logger.warning("Speech transcription failed: %s", exc)
            return (
                "Audio transcription is unavailable in this runtime. "
                "Configure faster-whisper dependencies or use the transcript upload endpoint."
            )

    def _load_model(self):
        if self._model:
            return self._model
        from faster_whisper import WhisperModel

        self._model = WhisperModel(
            self.settings.whisper_model,
            device=self.settings.whisper_device,
            compute_type="int8",
        )
        return self._model

