# Ollama Integration Guide

This guide explains how to set up and use Ollama with the Invoice AI Analyzer for LLM-based search.

## What is Ollama?

[Ollama](https://ollama.ai) is a tool to run large language models locally on your machine, completely offline, without any cloud dependencies or API costs.

## Installation

### 1. Install Ollama

- **Windows**: Download from [ollama.ai/download](https://ollama.ai/download)
- **macOS**: `brew install ollama`
- **Linux**: `curl https://ollama.ai/install.sh | sh`

### 2. Start Ollama Server

```bash
ollama serve
```

This starts an HTTP API on `http://localhost:11434` by default.

### 3. Pull Required Models

Run these commands in a separate terminal to download the models (one-time):

```bash
# Embedding model (384-dimensional, fast and accurate)
ollama pull nomic-embed-text

# LLM for generating answers (7B parameters, good quality/speed trade-off)
ollama pull llama2

# Optional: faster alternatives
ollama pull all-minilm          # Smaller, faster embeddings
ollama pull neural-chat          # Faster LLM
ollama pull mistral              # Better quality LLM (larger)
```

### 4. Verify Installation

Test the API:

```bash
curl http://localhost:11434/api/tags
```

You should see your downloaded models listed.

## Configuration

### Environment Variables

Update your `.env` file with Ollama settings:

```env
# Ollama server endpoint
OLLAMA_BASE_URL=http://localhost:11434

# Which embedding model to use for vector search
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Which LLM to use for generating answers
OLLAMA_LLM_MODEL=llama2
```

### Model Selection

Choose models based on your hardware:

| Model                 | Size | Speed  | Quality  | Memory | Embedding Dim |
| --------------------- | ---- | ------ | -------- | ------ | ------------- |
| **all-minilm**        | 33M  | ⚡⚡⚡ | ⭐⭐     | 100MB  | 384           |
| **nomic-embed-text**  | 274M | ⚡⚡   | ⭐⭐⭐   | 500MB  | 384           |
| **mxbai-embed-large** | 335M | ⚡     | ⭐⭐⭐⭐ | 600MB  | 1024          |
| **llama2**            | 7B   | ⚡     | ⭐⭐⭐   | 4GB    | -             |
| **neural-chat**       | 7B   | ⚡⚡   | ⭐⭐     | 4GB    | -             |
| **mistral**           | 7B   | ⚡⚡   | ⭐⭐⭐⭐ | 4GB    | -             |

## Setup Backend

### 1. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Run Tests

```bash
pytest
```

### 3. Start Backend

```bash
python -m uvicorn app.main:app --reload --port 8000
```

### 4. Verify Ollama Health

```bash
curl http://localhost:8000/health/ollama
```

Response:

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

## How It Works

### Upload Flow

1. User uploads an invoice (PDF/image/docx)
2. Backend extracts text using rules + EasyOCR
3. Text is chunked (500 char chunks with overlap)
4. **Ollama generates embeddings** for each chunk
5. Embeddings stored in FAISS vector index
6. Invoice metadata stored in Supabase

### Search Flow

1. User asks a question (natural language)
2. **Ollama generates embedding** for the question
3. FAISS finds similar invoice chunks (vector search)
4. Matched invoices retrieved from Supabase
5. **Ollama LLM generates** natural language answer
6. Answer returned to frontend

## Troubleshooting

### Ollama Not Available

**Error**: `ConnectionError` or `503 Service Unavailable`

**Solution**:

```bash
# Check if Ollama is running
ollama serve

# Test the API
curl http://localhost:11434/api/tags

# Check the .env file
# OLLAMA_BASE_URL should match where Ollama is running
```

### Model Not Found

**Error**: `Error: unkown model 'nomic-embed-text'`

**Solution**:

```bash
# List available models
ollama list

# Pull missing models
ollama pull nomic-embed-text
ollama pull llama2
```

### Out of Memory

**Error**: `VRAM allocation failed` or slow responses

**Solution**:

- Use smaller models: `all-minilm` instead of `mxbai-embed-large`
- Use faster LLM: `neural-chat` instead of `mistral`
- Reduce `chunk_size` in `embeddings.py`
- Add swap memory or upgrade hardware

### Slow Embeddings

**Performance**: First request takes 10-30 seconds

**Reason**: Models are loaded into memory on first use

**Solution**: This is normal. Subsequent requests are faster (~100ms).

## API Endpoints

### Health Check

```bash
GET /health/ollama
```

Returns Ollama status and available models.

### Vector Store Stats

```bash
GET /health/vector-store
```

Returns vector index statistics.

### Search with LLM

```bash
POST /search
Content-Type: application/json

{
  "question": "What was my total spending at restaurants?"
}
```

Returns LLM-generated answer + matched invoice IDs.

## Development

### Add New Embedding Model

In `app/config.py`:

```python
ollama_embedding_model: str = "your-new-model"
```

Then pull the model:

```bash
ollama pull your-new-model
```

### Use Different LLM

In `.env`:

```env
OLLAMA_LLM_MODEL=mistral
```

Then pull:

```bash
ollama pull mistral
```

### Custom Search Logic

Edit `app/services/rag.py`:

```python
def search(user_id: str, question: str) -> tuple[str, list[str]]:
    # Your custom logic here
```

## Performance Tips

1. **Batch embeddings**: Process multiple chunks together
2. **Cache embeddings**: Store generated embeddings in Supabase
3. **Use smaller models** if latency is critical
4. **GPU support**: Install `ollama-gpu` for CUDA acceleration
5. **Index strategy**: Rebuild index during off-peak hours

## Further Reading

- [Ollama GitHub](https://github.com/ollama/ollama)
- [Ollama Models Library](https://ollama.ai/library)
- [FAISS Documentation](https://faiss.ai/)
- [Embedding Models Comparison](https://huggingface.co/spaces/mteb/leaderboard)
