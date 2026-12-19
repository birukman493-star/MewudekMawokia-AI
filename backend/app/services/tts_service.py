import hashlib
import io
import threading
from pathlib import Path

import numpy as np
import torch
from scipy.io import wavfile

# Offline text-to-speech models (Meta MMS). Each model downloads once,
# then speech is generated on this computer.
MODEL_IDS = {
    "Amharic": "facebook/mms-tts-amh",
    "Afaan Oromo": "facebook/mms-tts-orm",
}

# Spoken phrases leave out the patient's name, because the model would
# mispronounce Latin-script names. The screen still shows the name.
PHRASES = {
    "Amharic": {
        "fall": "የመውደቅ ማንቂያ። አሁኑኑ ያረጋግጡ።",
        "request": "እርዳታ እየተጠየቀ ነው። አሁኑኑ ምላሽ ይስጡ።",
    },
    "Afaan Oromo": {
        "fall": "Akkaataan kufaa argameera. Amma ilaali.",
        "request": "Gargaarsa gaafatameera. Amma deebii kenni.",
    },
}

CACHE_DIR = Path(__file__).resolve().parents[2] / "tts_cache"

_models = {}
_romanizer = None
_lock = threading.Lock()


def _romanize(text: str, language: str) -> str:
    """The Amharic model expects Latin letters, so convert Ge'ez script first.
    Afaan Oromo is already Latin and is returned unchanged."""
    global _romanizer

    if language != "Amharic":
        return text

    if _romanizer is None:
        from uroman import Uroman
        _romanizer = Uroman()

    return _romanizer.romanize_string(text).strip()


def _load(language: str):
    from transformers import AutoTokenizer, VitsModel

    if language not in _models:
        model_id = MODEL_IDS[language]
        tokenizer = AutoTokenizer.from_pretrained(model_id)
        model = VitsModel.from_pretrained(model_id).eval()
        _models[language] = (tokenizer, model)
    return _models[language]


def speech_wav(language: str, kind: str) -> bytes:
    if language not in MODEL_IDS:
        raise ValueError(f"No offline voice for {language}.")
    if kind not in ("fall", "request"):
        raise ValueError(f"Unknown alert type: {kind}")

    text = PHRASES[language][kind]

    CACHE_DIR.mkdir(exist_ok=True)
    key = hashlib.sha256(f"{language}|{kind}|{text}".encode("utf-8")).hexdigest()[:24]
    path = CACHE_DIR / f"{key}.wav"

    if path.exists():
        return path.read_bytes()

    # One generation at a time: the model is not built for parallel calls
    with _lock:
        tokenizer, model = _load(language)

        spoken_text = _romanize(text, language)
        inputs = tokenizer(spoken_text, return_tensors="pt")

        if inputs["input_ids"].shape[-1] == 0:
            raise ValueError(
                f"The {language} text produced no speech tokens. "
                "Check that uroman is installed."
            )

        with torch.no_grad():
            waveform = model(**inputs).waveform[0].cpu().numpy()
        rate = model.config.sampling_rate

    pcm = (np.clip(waveform, -1.0, 1.0) * 32767).astype(np.int16)
    buffer = io.BytesIO()
    wavfile.write(buffer, rate, pcm)
    data = buffer.getvalue()

    path.write_bytes(data)
    return data