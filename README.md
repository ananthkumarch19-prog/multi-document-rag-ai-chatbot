# Multi-document Research Assistant

Upload PDFs, ask a question across them, and open the cited page beside the answer. A FastAPI backend extracts text and indexes chunks in Chroma. LlamaIndex retrieves relevant passages and Gemini generates the answer. Short or scanned pages use Gemini OCR.

## Start the backend

With Python 3.12 and an activated virtual environment, run these commands from the repository root.

```sh
cd backend
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` in `backend/`. Set `GOOGLE_API_KEY` to your own Gemini API key. The key needs access to the configured generation and embedding models. Then start the API from `backend/`.

```sh
python -m uvicorn app.main:app --port 8001
```

Visit `http://localhost:8001/docs` for interactive API documentation. The health endpoint at `/` starts without a key. Document indexing and question answering require Gemini credentials.

## Start the interface

In a second terminal, run the following commands from the repository root with Node.js 22 or 24.

```sh
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`, upload a PDF, and ask a question about a specific passage. Select a citation to open the original page.

For a separately hosted frontend, set `NEXT_PUBLIC_API_URL` to the backend's HTTPS address before building. Set `ALLOWED_ORIGINS` on the backend to the frontend origin. Uploaded files and the vector index are shared by this app instance. Use non-sensitive sample documents on shared deployments.

The API exposes `GET /` for process health and `GET /ready` to check whether the model and index can initialize. `FRONTEND_ORIGIN` can add a production frontend to the existing CORS allowlist.
