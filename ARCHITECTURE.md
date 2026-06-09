# AI Invoice Analyzer — Architecture

A full-stack, AI-powered invoice processing platform. Users upload invoices
(PDF / image / Word); the system extracts structured data with Azure OpenAI
(text + vision), detects duplicates, stores everything in Supabase, and answers
natural-language questions over the invoices with Azure OpenAI.

---

## 1. High-level diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│  Browser — React + Vite + TypeScript + MUI                             │
│                                                                        │
│  Login │ Dashboard │ Upload │ Invoices │ AI Search                     │
│     │         │         │         │          │                         │
│     │         └─────────┴─────────┴──────────┘                         │
│     │            REST calls (fetch + JWT)                              │
│     ▼                                                                   │
│  @supabase/supabase-js  ── Auth (email/password) → session JWT         │
└───────────┬──────────────────────────────────────────┬───────────────┘
            │  Authorization: Bearer <JWT>              │ (login only)
            ▼                                            ▼
┌──────────────────────────────────┐        ┌──────────────────────────┐
│  FastAPI backend (Python 3.12)   │        │  Supabase Auth            │
│                                  │        │  (issues/validates JWT)   │
│  auth.py   verify JWT → user_id  │◀───────┤                          │
│                                  │        └──────────────────────────┘
│  routers/                        │
│   ├ invoices  POST/GET/DELETE    │        ┌──────────────────────────┐
│   ├ search    POST (AI search)   │ ─────▶ │  Azure OpenAI API        │
│   └ dashboard GET stats          │        │  • extraction (tool use) │
│                                  │        │  • vision OCR (img/pages)│
│  services/                       │        │  • AI search answering   │
│   ├ ocr        text extraction   │        └──────────────────────────┘
│   ├ extraction model → fields    │
│   ├ duplicates scored detection  │        ┌──────────────────────────┐
│   ├ rag        model over rows   │ ─────▶ │  Supabase Storage        │
│   └ storage    file upload+hash  │        │  bucket: invoices/<uid>/ │
│                                  │        └──────────────────────────┘
│  db.py  Supabase client          │
│         (service_role key)       │        ┌──────────────────────────┐
└───────────────┬──────────────────┘        │  Supabase Postgres        │
                │  SQL                       │  • invoices               │
                └───────────────────────────▶│  • RLS policies           │
                                             │                          │
                                             └──────────────────────────┘
```

---

## 2. Components

### Frontend (`frontend/`)
- **React + Vite + TypeScript**, **MUI** for UI, **Recharts** for charts.
- Talks to Supabase directly **only for auth**. All data operations go through
  the FastAPI backend.
- Holds the **anon (publishable) key** — safe in the browser because RLS is on.
- `lib/api.ts` attaches the Supabase JWT to every backend request.

### Backend (`backend/`)
- **FastAPI** REST API. Stateless; verifies the Supabase JWT on every request.
- Holds the **service_role key** server-side only (full DB access, bypasses RLS).
- Orchestrates the whole processing pipeline (below).

### Data layer (Supabase)
- **Postgres** — invoice metadata.
- **Storage** — raw uploaded files, namespaced per user (`<user_id>/...`).
- **Auth** — email/password, issues JWTs.
- **RLS** — every table policy ties rows to `auth.uid()`.

### AI (Azure OpenAI)
- Accessed via the `openai` Python SDK's `AzureOpenAI` client.
- **Extraction** — a forced function/tool call (`tool_choice` forcing a
  `save_invoice` function) → strict JSON arguments parsed into the 7 fields.
- **Vision OCR** — images are sent as base64 data URLs; scanned PDFs (no text
  layer) are rendered to page PNGs with PyMuPDF (fitz) and sent as images
  (capped at 5 pages). The chat API accepts images, not PDFs. No Tesseract.
- **AI search** — the model answers questions over the user's invoice rows
  (loaded from Postgres into its context window). No embeddings / vector DB needed.
- **No training / fine-tuning.** Prompt engineering only.
- The deployment is configurable via `AZURE_OPENAI_DEPLOYMENT` (the Azure
  deployment name of a vision-capable model, e.g. a gpt-4o deployment).

---

## 3. The processing pipeline (`POST /invoices`)

```
1. Receive file (multipart) + verify JWT → user_id
2. storage.upload_file()      → Supabase Storage, returns path; compute SHA-256
3. ocr.extract_text()         → get text layer where one exists:
     • PDF text layer (pdfplumber)
     • DOCX         → python-docx
     • scanned PDF / image → "" (no text layer; use vision in step 4)
4. extraction → if text present: Azure OpenAI text extraction;
                else (scanned PDF → PyMuPDF page PNGs / image): Azure OpenAI
                vision OCR + extraction → 7 fields
5. duplicates.evaluate()      → compare vs user's existing invoices (scored)
6. insert into `invoices`     → metadata + duplicate verdict
7. return extracted data + duplicate verdict + text preview
```

### Text-extraction routing
| Input | Detection | Path |
|-------|-----------|------|
| PDF (digital) | text layer length ≥ 50 chars | `pdfplumber` → model (text) |
| PDF (scanned) | text layer < 50 chars | PyMuPDF → page PNGs → model vision (≤ 5 pages) |
| JPG / PNG | mime / extension | model vision (base64 data-URL image) |
| DOCX | mime / extension | `python-docx` → model (text) |

### Duplicate detection (scored, threshold 70%)
| Signal | Confidence |
|--------|-----------|
| Identical file re-uploaded (hash match) | 100% |
| Same invoice # + same vendor (fuzzy) | 95% |
| Same amount + date + vendor | 90% |
| Similar vendor + identical amount | 75% |

Plus `fraud_flags()`: GST math check (`subtotal + gst ≈ total`).

### AI search (`POST /search`)
```
question → load the user's invoice rows from Postgres (RLS-scoped, capped at 500)
        → format as a compact CSV table
        → Azure OpenAI answers the question over that table
        → { answer, matched_invoice_ids }
```
The model's large context window holds the invoice table directly, so no embeddings
or vector search are required at MVP scale.

---

## 4. Data model

### `invoices`
| column | type | notes |
|--------|------|-------|
| id | uuid PK | |
| user_id | uuid → auth.users | RLS key |
| invoice_number | text | |
| vendor_name | text | |
| gstin | text | |
| invoice_date | date | |
| subtotal / gst_amount / total_amount | numeric(12,2) | |
| file_path | text | Storage path |
| file_hash | text | SHA-256, dup detection |
| is_duplicate | bool | |
| duplicate_of | uuid → invoices | |
| duplicate_confidence | numeric(5,2) | |
| created_at | timestamptz | |

> Note: `schema.sql` still defines an `invoice_chunks` table and a
> `match_invoice_chunks` RPC from the original vector design. They are **unused
> / legacy** in the current Azure OpenAI-based AI search and can be ignored or dropped.

---

## 5. Security model

| Concern | Mitigation |
|---------|-----------|
| Browser holds a Supabase key | Only the **anon** key; **RLS** restricts all access to `auth.uid()` |
| `service_role` key | Lives **only** in the FastAPI process / `.env`, never shipped to browser |
| DB password | Not used by the app at all; never in code; keep it secret/rotated |
| Per-user isolation | RLS on `invoices`, `invoice_chunks`, and Storage objects (folder = user_id) |
| Auth | Supabase JWT verified on every backend request (`auth.py`) |
| Secrets | `.env` / `.env.local` are git-ignored; only `.example` files are committed |
| CORS | Backend restricts origins to the configured frontend URLs |

---

## 6. Request flow (sequence — upload)

```
User → Frontend: choose file, click "Process"
Frontend → Supabase: getSession() → JWT
Frontend → Backend: POST /invoices (file, Bearer JWT)
Backend → Supabase Auth: validate JWT → user_id
Backend → Supabase Storage: upload file
Backend → (ocr) extract text layer (if any)
Backend → Azure OpenAI: extract structured fields (text, or vision for scans/images)
Backend → Supabase DB: SELECT existing invoices (dup check)
Backend → Supabase DB: INSERT invoice
Backend → Frontend: { invoice, extracted, duplicate, preview }
Frontend → User: show extracted data + duplicate warning
```

---

## 7. Tech stack summary

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Material UI, Recharts, React Router |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic |
| AI | Azure OpenAI (vision-capable deployment, e.g. gpt-4o) — extraction + vision OCR + AI search |
| Parsing | pdfplumber, python-docx, PyMuPDF (renders scanned PDF pages to images) |
| Database | Supabase Postgres |
| Storage / Auth | Supabase Storage, Supabase Auth (JWT), Row Level Security |
| Dedup | rapidfuzz (fuzzy vendor matching) + hashing |

---

## 8. Deployment notes (future)
- **Frontend** → Vercel / Netlify (static build from `npm run build`).
- **Backend** → Render / Railway / Fly.io / a container; set env vars there.
- **Database/Storage/Auth** → already hosted by Supabase.
- Set production `CORS_ORIGINS` and the deployed `VITE_API_BASE_URL`.
- Consider a background worker/queue if invoice volume grows (OCR + LLM are
  the slow steps); the pipeline is already isolated in `services/` to make that
  refactor easy.
