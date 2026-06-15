# AI Invoice Analyzer — Architecture

A full-stack invoice processing platform. Users upload invoices
(PDF / image / Word); the system extracts structured data **fully offline**
(rules/anchors + regex, with EasyOCR for scanned files — no external AI APIs),
detects duplicates, stores everything in Supabase, and answers natural-language
questions over the invoices with an offline keyword + aggregation search.

> **Design note — why no LLM?** The invoices in scope (restaurant tax invoices,
> Ola/Uber/Rapido cab receipts, Zepto/Swiggy bills) label every field in plain
> text, so deterministic anchor + regex extraction is accurate, free, private,
> and needs no API keys or GPU. Training a model from scratch was rejected: the
> sample set (~90 invoices, ~5 templates) is far too small to train one that
> generalises. New vendor templates are added by extending the anchor lists in
> `rules_extractor.py`.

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
│  routers/                        │        ┌──────────────────────────┐
│   ├ invoices  POST/GET/DELETE    │        │  Offline extraction       │
│   ├ search    POST (search)      │        │  (in-process, no network) │
│   └ dashboard GET stats          │        │  • rules_extractor: rules │
│                                  │        │    + regex → 7 fields     │
│  services/                       │        │  • local_ocr: EasyOCR     │
│   ├ ocr        text-layer extract│ ─────▶ │    (CPU) for scanned files│
│   ├ rules_extractor → fields     │        │  • rag: keyword + totals  │
│   ├ local_ocr  EasyOCR (scans)   │        └──────────────────────────┘
│   ├ duplicates scored detection  │
│   ├ rag        offline search    │        ┌──────────────────────────┐
│   └ storage    file upload+hash  │ ─────▶ │  Supabase Storage        │
│                                  │        │  bucket: invoices/<uid>/ │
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

### Extraction & search (fully offline — `services/`)
No external AI APIs, no API keys, no GPU. Everything runs in the FastAPI process.

- **`rules_extractor.py`** — deterministic field extraction into the 7 fields:
  - **Label anchors** — find a label (`Invoice No.:`, `Restaurant GSTIN:`,
    `Total Bill`, `Invoice Total`, …) and read the value after it (same line or
    next non-empty line). Anchors are tried most-specific-first across the whole
    document, with a left word-boundary check so `Total` doesn't fire inside
    `Subtotal`/`Total taxes`.
  - **Format regexes** — GSTIN (`\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]Z[0-9A-Z]`),
    money (₹/INR/decimal cues, so a quantity `1` is never read as a total),
    Indian date formats (`17/05/2026`, `05 May, 2026`, `May 23rd 2026`).
  - **Known-vendor + filename hints** — Ola, Uber, Rapido, Zomato, Swiggy,
    Zepto, etc., word-boundary matched.
  - **Restaurant tax breakdown** — Zomato prints `[subtotal, CGST, SGST, total]`
    as an unlabelled column under `Total Value`; a positional parser reads it and
    only trusts it when the parts sum to the total. Swiggy's labelled
    `Subtotal` / `Total taxes` / `Invoice Total` are read directly. GST is
    inferred as `total − subtotal` when not labelled.
- **`local_ocr.py`** — **EasyOCR** (PyTorch, CPU) for scanned PDFs and images,
  with **no external binaries** (no Tesseract/Poppler). PDF pages are rendered to
  images with PyMuPDF (≤ 5 pages); model weights download once then run offline.
  OCR text is normalised (e.g. re-joining spaced decimals `300 . 00` → `300.00`).
- **`rag.py`** — offline search: keyword-match the question against
  vendor / invoice-number / GSTIN / date, detect aggregate intent
  (`total` / `how many`) and compute sums/counts, else list the matches.
- **No training / fine-tuning, no network calls.**

---

## 3. The processing pipeline (`POST /invoices`)

```
1. Receive file (multipart) + verify JWT → user_id
2. storage.upload_file()      → Supabase Storage, returns path; compute SHA-256
3. ocr.extract_text()         → get text layer where one exists:
     • PDF text layer (pdfplumber)
     • DOCX         → python-docx
     • scanned PDF / image → "" (no text layer; OCR in step 4)
4. if text layer < 50 chars and PDF/image:
        local_ocr.ocr_file()  → EasyOCR (offline) → text
   rules_extractor.extract_fields(text, filename) → 7 fields  (offline)
5. duplicates.evaluate()      → compare vs user's existing invoices (scored)
6. insert into `invoices`     → metadata + duplicate verdict
7. return extracted data + duplicate verdict + text preview
```

### Text-extraction routing
| Input | Detection | Path |
|-------|-----------|------|
| PDF (digital) | text layer length ≥ 50 chars | `pdfplumber` → rules extractor |
| PDF (scanned) | text layer < 50 chars | PyMuPDF → page images → EasyOCR → rules extractor (≤ 5 pages) |
| JPG / PNG | mime / extension | EasyOCR → rules extractor |
| DOCX | mime / extension | `python-docx` → rules extractor |

### Duplicate detection (scored, threshold 70%)
| Signal | Confidence |
|--------|-----------|
| Identical file re-uploaded (hash match) | 100% |
| Same invoice # + same vendor (fuzzy) | 95% |
| Same amount + date + vendor | 90% |
| Similar vendor + identical amount | 75% |

Plus `fraud_flags()`: GST math check (`subtotal + gst ≈ total`).

### Search (`POST /search`) — offline
```
question → load the user's invoice rows from Postgres (RLS-scoped, capped at 1000)
        → keyword-match the question vs vendor / invoice-no / GSTIN / date
        → aggregate intent? ("total"/"how much" → sum; "how many" → count)
          else → list the matched invoices
        → { answer, matched_invoice_ids }
```
Deterministic and fully offline. Less flexible than an LLM for free-form
questions, but private, free, and predictable at MVP scale.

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
> / legacy** in the current offline keyword search and can be ignored or dropped.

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
Backend → (ocr) extract text layer (if any); else EasyOCR (offline)
Backend → (rules_extractor) extract structured fields — in-process, no network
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
| Extraction | Offline rules + regex (`rules_extractor`); offline keyword/aggregation search (`rag`) — no external APIs |
| OCR | EasyOCR (PyTorch, CPU) for scanned PDFs/images — no Tesseract/Poppler |
| Parsing | pdfplumber, python-docx, PyMuPDF (renders scanned PDF pages to images) |
| Database | Supabase Postgres |
| Storage / Auth | Supabase Storage, Supabase Auth (JWT), Row Level Security |
| Dedup | rapidfuzz (fuzzy vendor matching) + hashing |
| Testing | pytest — offline unit tests over the extractor |

---

## 8. Testing

Unit tests live in `backend/tests/` and run fully offline — **no API keys, no
PDF files, no EasyOCR/PyTorch needed** — so they're CI-friendly and fast (~0.2s).

```bash
cd backend && python -m pytest -q        # 21 tests
```

`tests/test_rules_extractor.py` feeds the **verbatim text layer** of each real
sample template into `rules_extractor.extract_fields` and asserts the structured
output, pinning the headline behaviours so anchor edits can't silently regress:

| Fixture | What it locks in |
|---------|------------------|
| Zomato tax invoice | unlabelled `Total Value` block → `229.00 / 11.44 / 240.45`; net subtotal preferred over gross `Item(s) Total` |
| Swiggy two-column | scrambled layout → vendor `Swiggy`, Order-ID as number, `287.94 / 14.38 / 302.32`, `Invoice Total` beats `Subtotal`/`Total taxes` |
| Ola cab receipt | `CRN…` number, GSTIN, total ₹59, GST **not** inferred (subtotal > total) |
| Rapido | `RD…` ride id, ordinal date `May 18th 2026`, `Selected Price` |
| Uber | `Total ₹67.69`, no GSTIN |
| Zepto | invoice no, vendor, GSTIN, total ₹399 |

Plus focused helper tests: date parsing (numeric/ISO/worded/ordinal, 2-digit
year, impossible-date → `None`), the GSTIN regex (valid vs. the 15-digit FSSAI
lookalike), and the money-cue rule (a bare quantity `1` is never read as a
total). Config: `backend/pytest.ini` (`pythonpath=.`, `testpaths=tests`).

> The scanned-PDF → EasyOCR path is intentionally **not** unit-tested (it needs
> PyTorch + model weights); validate it manually with `backend/test_extract.py`,
> a dev harness that runs the extractor over the local sample PDFs.

---

## 9. Deployment notes (future)
- **Frontend** → Vercel / Netlify (static build from `npm run build`).
- **Backend** → Render / Railway / Fly.io / a container; set env vars there.
- **Database/Storage/Auth** → already hosted by Supabase.
- Set production `CORS_ORIGINS` and the deployed `VITE_API_BASE_URL`.
- **EasyOCR** downloads model weights (~64 MB) on first scanned-file use and
  needs PyTorch installed; pre-warm by calling `local_ocr._get_reader()` at
  startup, or bake the weights into the image. CPU inference of scanned pages is
  the slow step.
- Consider a background worker/queue if invoice volume grows (OCR is the slow
  step); the pipeline is already isolated in `services/` to make that refactor
  easy.
- Adding a new vendor template = extend the anchor lists / known-vendor map in
  `rules_extractor.py` (no retraining, no API).
