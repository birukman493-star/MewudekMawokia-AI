import traceback

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.routes.auth_routes import get_current_user
from app.services.tts_service import MODEL_IDS, speech_wav

router = APIRouter(prefix="/api", tags=["speech"])


@router.get("/speak")
def speak(language: str, kind: str, user: dict = Depends(get_current_user)):
    if language not in MODEL_IDS:
        raise HTTPException(400, "This language has no offline voice.")
    if kind not in ("fall", "request"):
        raise HTTPException(400, "Unknown alert type.")

    try:
        data = speech_wav(language, kind)
    except Exception:
        print("\n=== Speech error ===")
        traceback.print_exc()
        print("====================\n")
        raise HTTPException(503, "Offline voice is not ready. See the server window.")

    return Response(content=data, media_type="audio/wav")