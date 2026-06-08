# AI Invoice Analyzer — Frontend (React + Vite + TS)

Single-page app for uploading invoices, viewing extracted data, browsing the
invoice list, the analytics dashboard, and the AI search chat.

## Stack
- **React 18 + TypeScript + Vite**
- **Material UI (MUI)** — components + theming
- **Recharts** — dashboard charts
- **React Router** — client-side routing
- **@supabase/supabase-js** — auth (login/signup) + session/JWT

## How auth works
1. User signs in via Supabase (anon key, in the browser).
2. Supabase returns a session containing a JWT.
3. Every call to the FastAPI backend sends `Authorization: Bearer <jwt>`.
4. The backend verifies the JWT and scopes all data to that user.

The anon key is safe in the browser **only because Row Level Security (RLS) is
enabled** on the database (see `backend/schema.sql`).

## Setup
Environment lives in a **single shared `.env` at the project root** (`../.env`).
Vite loads it via `envDir: ".."` in `vite.config.ts`, so there is no per-folder
env file here.
```powershell
cd "D:\Invoice reader"
copy .env.example .env          # fill in values (one time, shared with backend)
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

### Frontend variables (in the root `.env`)
| Var | Description |
|-----|-------------|
| `VITE_SUPABASE_URL` | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Supabase anon / publishable key (browser-safe with RLS) |
| `VITE_API_BASE_URL` | FastAPI base URL, e.g. `http://localhost:8000` |

> Vite only exposes vars prefixed with `VITE_` (the backend secrets in the same
> file are ignored by the build). Restart `npm run dev` after editing `.env`.

## Scripts
| Command | What it does |
|---------|--------------|
| `npm run dev` | start dev server with HMR |
| `npm run build` | type-check (`tsc -b`) + production build to `dist/` |
| `npm run preview` | preview the production build |

## Structure
```
src/
├── main.tsx              # entry: theme, router, auth provider
├── App.tsx              # routes + protected-route guard
├── lib/
│   ├── supabase.ts      # supabase client (anon key)
│   ├── api.ts           # fetch wrapper, attaches JWT
│   └── types.ts         # shared TS types (mirror backend schemas)
├── context/
│   └── AuthContext.tsx  # session state, sign in/up/out
├── components/
│   └── Layout.tsx       # app bar + side nav shell
└── pages/
    ├── Login.tsx        # sign in / sign up
    ├── Dashboard.tsx    # stat cards + charts
    ├── Upload.tsx       # upload + extracted result + duplicate alert
    ├── Invoices.tsx     # table + delete
    └── Search.tsx       # AI search chat
```

## Prerequisite
The backend must be running (`uvicorn app.main:app --reload`) and CORS must
allow `http://localhost:5173` (it does by default — see backend `.env`).
