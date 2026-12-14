from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="GenHack AI API",
    description="AI and Computer Vision Backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "GenHack AI Backend is running!",
        "status": "success"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}