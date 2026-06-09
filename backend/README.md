# AI Invoice Analyzer — Backend (FastAPI)

Extract, store, de-duplicate and query invoices using Azure OpenAI, with
Supabase (Postgres + Storage + Auth) as the data layer.

## Stack
- **FastAPI** — REST API
- **Supabase** — Postgres DB, file Storage, Auth
- **Azure OpenAI** (vision-capable deployment, e.g. gpt-4o) — structured extraction (text + vision OCR) and AI search
- **pdfplumber / python-docx / PyMuPDF** — text-layer extraction; PyMuPDF renders scanned PDF pages to images for vision OCR

## Endpoints
| Method | Path | Purpose |
|--------|------|---------|
| GET  | `/health` | liveness check |
| POST | `/invoices` | upload + full processing pipeline |
| GET  | `/invoices` | list current user's invoices |
| GET  | `/invoices/{id}` | get one invoice |
| DELETE | `/invoices/{id}` | delete an invoice |
| POST | `/search` | natural-language AI search query |
| GET  | `/dashboard/stats` | totals, monthly + vendor spend |

All endpoints except `/health` require `Authorization: Bearer <supabase-jwt>`.

## Setup

### 1. Python env
```powershell
cd "D:\Invoice reader\backend"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. System dependencies (Windows)
None required. Scanned PDFs are rendered to page images by PyMuPDF and sent to
the Azure OpenAI vision model, images are sent directly, and digital PDFs/DOCX
are parsed by pure-Python libraries. (Tesseract / Poppler are **not** needed.)

### 3. Environment
There is a **single shared `.env` at the project root** (`../.env`), used by both
the backend and the frontend. The backend resolves it by absolute path, so it
works regardless of the working directory.
```powershell
cd ..
copy .env.example .env
# edit .env: SUPABASE_SERVICE_ROLE_KEY, AZURE_OPENAI_ENDPOINT,
#            AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT,
#            AZURE_OPENAI_API_VERSION (default 2024-10-21), etc.
```

### 4. Database
Open Supabase Dashboard → SQL Editor → paste & run `schema.sql`.

### 5. Run
```powershell
uvicorn app.main:app --reload
```
Open http://localhost:8000/docs for interactive API docs.

## Project layout
```
backend/
├── app/
│   ├── main.py            # FastAPI app + CORS + routers
│   ├── config.py          # env settings
│   ├── db.py              # Supabase client (service_role)
│   ├── auth.py            # JWT verification dependency
│   ├── schemas.py         # pydantic models
│   ├── routers/           # invoices, search, dashboard
│   └── services/          # ocr, extraction, duplicates, rag (AI search), storage
├── schema.sql             # Supabase tables + RLS (+ unused legacy chunks RPC)
├── requirements.txt
└── .env.example
```
