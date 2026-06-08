"""FastAPI application entry point."""
import anthropic
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import dashboard, invoices, search

settings = get_settings()

app = FastAPI(
    title="AI Invoice Analyzer",
    description="Extract, store, de-duplicate and query invoices with Claude.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(invoices.router)
app.include_router(search.router)
app.include_router(dashboard.router)


# --- Friendly Claude error handling (instead of raw 500 stack traces) ---
@app.exception_handler(anthropic.RateLimitError)
async def rate_limited(_: Request, exc: anthropic.RateLimitError):
    return JSONResponse(
        status_code=429,
        content={
            "detail": (
                "Claude rate limit / quota exceeded. Check your Anthropic plan "
                "and credit balance, or try again shortly."
            )
        },
    )


@app.exception_handler(anthropic.AuthenticationError)
async def bad_key(_: Request, exc: anthropic.AuthenticationError):
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid Anthropic API key (ANTHROPIC_API_KEY)."},
    )


@app.exception_handler(anthropic.APIStatusError)
async def claude_error(_: Request, exc: anthropic.APIStatusError):
    return JSONResponse(
        status_code=502,
        content={"detail": f"Claude API error: {getattr(exc, 'message', str(exc))}"},
    )


# APITimeoutError is a subclass of APIConnectionError, so this covers both.
@app.exception_handler(anthropic.APIConnectionError)
async def claude_unreachable(_: Request, exc: anthropic.APIConnectionError):
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Couldn't reach Claude (network/connection error). This is usually "
                "a VPN, firewall, or antivirus TLS-inspection issue on your network "
                "interrupting the upload. Disable those or switch networks, then retry."
            )
        },
    )


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
