@echo off
REM Setup script for Ollama integration
REM Run this script AFTER installing Ollama from https://ollama.ai/download

echo ========================================
echo  Ollama Setup Script
echo ========================================
echo.

REM Check if Ollama is installed
ollama --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama is not installed or not in PATH
    echo.
    echo Please install Ollama from https://ollama.ai/download
    echo.
    pause
    exit /b 1
)

echo Ollama is installed!
echo.

REM Check if Ollama service is running
echo Checking if Ollama service is running...
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo WARNING: Ollama service doesn't appear to be running
    echo.
    echo To start Ollama, run in a separate terminal:
    echo   ollama serve
    echo.
    pause
    exit /b 1
)

echo Ollama service is running!
echo.

REM Pull models
echo ========================================
echo Downloading models (this may take a few minutes)...
echo ========================================
echo.

echo [1/2] Pulling embedding model: nomic-embed-text (274MB)...
call ollama pull nomic-embed-text
if errorlevel 1 (
    echo ERROR: Failed to pull nomic-embed-text
    pause
    exit /b 1
)

echo.
echo [2/2] Pulling LLM model: llama2 (3.8GB)...
call ollama pull llama2
if errorlevel 1 (
    echo ERROR: Failed to pull llama2
    pause
    exit /b 1
)

echo.
echo ========================================
echo Setup complete!
echo ========================================
echo.
echo Available models:
ollama list
echo.
echo Next steps:
echo 1. Update your .env file with Ollama configuration
echo 2. Install Python dependencies: pip install -r backend\requirements.txt
echo 3. Run backend: python -m uvicorn app.main:app --reload --port 8000
echo 4. Test Ollama health: curl http://localhost:8000/health/ollama
echo.
echo To use different models, edit your .env file:
echo   - OLLAMA_EMBEDDING_MODEL (default: nomic-embed-text)
echo   - OLLAMA_LLM_MODEL (default: llama2)
echo.
echo Optional faster alternatives:
echo   ollama pull all-minilm         (smaller embeddings)
echo   ollama pull neural-chat        (faster LLM)
echo   ollama pull mistral            (better quality LLM)
echo.
pause
