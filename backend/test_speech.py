from app.services.tts_service import speech_wav

for language in ("Amharic", "Afaan Oromo"):
    for kind in ("fall", "request"):
        data = speech_wav(language, kind)
        print(f"{language} / {kind}: OK ({len(data)} bytes)")

print("Done. The audio files are in backend/tts_cache/")