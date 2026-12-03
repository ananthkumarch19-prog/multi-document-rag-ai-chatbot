import os
from typing import Annotated

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from google.genai.errors import APIError

from app.pdf_ingest import process_uploaded_pdfs
from app.rag_engine import get_rag_engine
from app.schemas import AskRequest, AskResponse, UploadResponse


app = FastAPI(
    title="Multi-Document Research Assistant",
    description="Upload multiple PDFs and ask cited research questions.",
    version="1.0.0",
)


# Resolve upload directory absolute path
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploaded_files")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount static files to serve PDFs
app.mount("/files", StaticFiles(directory=UPLOAD_DIR), name="files")


# Configure CORS origins
allowed_origins_str = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(",") if origin.strip()]

frontend_origin = os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/")
if frontend_origin and frontend_origin not in allowed_origins:
    allowed_origins.append(frontend_origin)

# Wildcard '*' requires allow_credentials=False in CORS
allow_credentials = True
if "*" in allowed_origins:
    allow_credentials = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(APIError)
async def model_service_error(request, exc: APIError):
    if "user location is not supported" in str(exc).lower():
        detail = "Gemini is unavailable from this hosting location."
    elif exc.code == 429:
        detail = "Gemini quota is currently exhausted. Try again later."
    else:
        detail = "Gemini is unavailable. Check the backend model and credentials."
    return JSONResponse(status_code=503, content={"detail": detail}, headers={"Cache-Control": "no-store"})


@app.get("/ready")
def model_readiness():
    get_rag_engine()
    return {"status": "ok"}


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "Research Assistant API is running.",
    }


@app.post("/upload", response_model=UploadResponse)
async def upload_pdfs(
    files: Annotated[
        list[UploadFile],
        File(description="Upload one or more PDF files"),
    ],
):
    rag_engine = get_rag_engine()
    documents = await process_uploaded_pdfs(files)
    chunks_created = rag_engine.add_documents(documents)

    files_processed = sorted({doc.metadata["source_file"] for doc in documents})

    return UploadResponse(
        message="PDF files processed successfully.",
        files_processed=files_processed,
        chunks_created=chunks_created,
    )


@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):
    return get_rag_engine().ask(request.question)
