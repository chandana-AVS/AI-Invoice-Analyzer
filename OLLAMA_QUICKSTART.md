# Ollama Integration - Quick Start Guide

Your Invoice AI project is now configured to use **Ollama** for LLM-based search! This guide will get you up and running in minutes.

## TL;DR - Get Started in 5 Minutes

### 1. Install Ollama

- Download from [ollama.ai/download](https://ollama.ai/download)
- Windows: Run the installer
- macOS: `brew install ollama`
- Linux: `curl https://ollama.ai/install.sh | sh`

### 2. Start Ollama Server

```bash
ollama serve
```

Keep this running in a terminal window.

### 3. Download Models

**Option A (Windows):** Double-click `setup_ollama.bat` in the project root

**Option B (Manual):**

```bash
ollama pull nomic-embed-text
ollama pull llama2
```

### 4. Test Installation

```bash
curl http://localhost:11434/api/tags
```

Should list your downloaded models.

### 5. Update .env

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_LLM_MODEL=llama2
```

### 6. Start Backend

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### 7. Verify Ollama is Connected

```bash
curl http://localhost:8000/health/ollama
```

**Done!** Now your search uses LLM-based embeddings + vector similarity instead of keyword matching.

---

## What Changed in Your Project

### New Files

- `backend/services/embeddings.py` — Generate embeddings with Ollama
- `backend/services/vector_store.py` — Store and search vectors (FAISS)
- `backend/services/index_utils.py` — Utilities for indexing invoices
- `backend/app/services/ollama_integration.py` — LLM-based answer generation
- `OLLAMA_SETUP.md` — Detailed Ollama documentation
- `setup_ollama.bat` — Windows setup script

### Updated Files

- `backend/requirements.txt` — Added `ollama` and `faiss-cpu`
- `backend/app/config.py` — Added Ollama configuration
- `backend/app/main.py` — Added health check endpoints
- `backend/app/services/rag.py` — Replaced keyword search with LLM-based vector search
- `.env.example` — Added Ollama configuration template

### How Search Works Now

**Before (Keyword-based):**

```
Question → Keyword extraction → Pattern matching → Invoice listing
```

**After (LLM-based with embeddings):**

```
Question → Ollama embedding → Vector similarity search → Matched invoices → Ollama LLM → Natural language answer
```

---

## Model Choices

### For Speed (Limited Hardware)

```env
OLLAMA_EMBEDDING_MODEL=all-minilm
OLLAMA_LLM_MODEL=neural-chat
```

**Memory**: ~2GB | **Speed**: Fast (100-500ms)

### For Quality (Recommended)

```env
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_LLM_MODEL=llama2
```

**Memory**: ~8GB | **Speed**: Medium (500-2000ms) | **Quality**: Best

### For Maximum Quality

```env
OLLAMA_EMBEDDING_MODEL=mxbai-embed-large
OLLAMA_LLM_MODEL=mistral
```

**Memory**: ~10GB+ | **Speed**: Slower | **Quality**: Excellent

---

## Troubleshooting

### "Connection refused" Error

```bash
# Make sure Ollama is running
ollama serve
```

### Model Not Found Error

```bash
# Check installed models
ollama list

# Pull missing models
ollama pull nomic-embed-text
ollama pull llama2
```

### Slow First Request

This is normal! Models are loaded into memory on first use.

- Subsequent requests are fast (~100ms)
- First embedding generation: 10-30 seconds

### Out of Memory

Use smaller models:

```bash
ollama pull all-minilm
ollama pull neural-chat
```

Then update `.env` with these model names.

---

## API Endpoints

### Search with LLM

```bash
POST http://localhost:8000/search
Content-Type: application/json

{
  "question": "What was my total spending at restaurants last month?"
}
```

Returns:

```json
{
  "answer": "Based on your invoices, you spent ₹5,420.50 at restaurants last month across 8 invoices.",
  "matched_invoice_ids": ["uuid1", "uuid2", "uuid3", ...]
}
```

### Check Ollama Health

```bash
GET http://localhost:8000/health/ollama
```

Returns:

```json
{
  "ollama_available": true,
  "ollama_base_url": "http://localhost:11434",
  "embedding_model": "nomic-embed-text",
  "llm_model": "llama2",
  "available_models": ["nomic-embed-text", "llama2"],
  "models_found": 2
}
```

### Check Vector Store

```bash
GET http://localhost:8000/health/vector-store
```

---

## Next Steps

1. **Read OLLAMA_SETUP.md** for detailed documentation
2. **Customize models** based on your hardware in `.env`
3. **Test search** by uploading invoices and asking questions
4. **Monitor performance** using the health endpoints
5. **Deploy to production** (consider persistent vector DB like Qdrant)

---

## Important Notes

⚠️ **Vector Index is In-Memory**

- The FAISS vector index lives in RAM
- It resets when the backend restarts
- For production, use a persistent vector DB (Qdrant, Milvus, Weaviate)

✅ **Fully Offline**

- No cloud APIs, no API keys needed
- Ollama runs locally on your machine
- All processing is private and secure

🚀 **Performance Tuning**

- First request: 10-30 seconds (model loading)
- Subsequent requests: 100-500ms (depending on model)
- Use smaller models for better latency
- Use GPU version of Ollama for faster inference

---

## Questions?

- **Ollama Help**: See `OLLAMA_SETUP.md`
- **Backend API**: Check `backend/README.md`
- **Search Logic**: Edit `backend/app/services/rag.py`

Enjoy your LLM-powered invoice search! 🚀
