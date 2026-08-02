"""Integration with Ollama for LLM-based invoice search."""
import json
import logging
from typing import Optional

import ollama

from app.config import get_settings

logger = logging.getLogger(__name__)


def generate_search_answer(
    question: str,
    matched_invoices: list[dict],
    context: Optional[str] = None,
) -> str:
    """Generate a natural language answer using Ollama LLM.
    
    Args:
        question: User's question
        matched_invoices: List of matched invoice records
        context: Additional context (e.g., chunk_text from vector search)
    
    Returns:
        Generated answer string
    """
    settings = get_settings()
    
    if not matched_invoices:
        return "No invoices found matching your query."
    
    # Build context for the LLM
    invoice_text = ""
    for inv in matched_invoices[:20]:  # Cap at 20 for token limit
        invoice_text += (
            f"- Vendor: {inv.get('vendor_name', 'Unknown')} | "
            f"Invoice #: {inv.get('invoice_number', 'N/A')} | "
            f"Date: {inv.get('invoice_date', 'N/A')} | "
            f"Amount: ₹{inv.get('total_amount', 0):,.2f}\n"
        )
    
    prompt = f"""You are an invoice assistant. Answer the following question based on the provided invoices.

Question: {question}

Available invoices:
{invoice_text}

{f'Additional context: {context}' if context else ''}

Please provide a concise, helpful answer."""
    
    try:
        response = ollama.generate(
            model=settings.ollama_llm_model,
            prompt=prompt,
            host=settings.ollama_base_url,
            stream=False,
        )
        return response.get("response", "Unable to generate answer.").strip()
    except Exception as e:
        logger.error(f"Failed to generate answer with Ollama: {e}")
        return f"Error generating answer: {str(e)}"


def summarize_invoices(invoices: list[dict]) -> str:
    """Summarize multiple invoices using Ollama.
    
    Args:
        invoices: List of invoice records
    
    Returns:
        Summary string
    """
    settings = get_settings()
    
    invoice_text = ""
    for inv in invoices[:10]:  # Cap at 10
        invoice_text += (
            f"Vendor: {inv.get('vendor_name')}, "
            f"Amount: ₹{inv.get('total_amount', 0):,.2f}, "
            f"Date: {inv.get('invoice_date')}\n"
        )
    
    prompt = f"""Summarize the following invoices in 2-3 sentences:

{invoice_text}

Provide a concise summary."""
    
    try:
        response = ollama.generate(
            model=settings.ollama_llm_model,
            prompt=prompt,
            host=settings.ollama_base_url,
            stream=False,
        )
        return response.get("response", "").strip()
    except Exception as e:
        logger.error(f"Failed to summarize invoices: {e}")
        return "Unable to summarize invoices."


def is_ollama_available() -> bool:
    """Check if Ollama is available at the configured endpoint.
    
    Returns:
        True if Ollama is reachable, False otherwise
    """
    settings = get_settings()
    try:
        ollama.list(host=settings.ollama_base_url)
        return True
    except Exception:
        return False


def get_available_models() -> list[str]:
    """Get list of available models in Ollama.
    
    Returns:
        List of model names
    """
    settings = get_settings()
    try:
        response = ollama.list(host=settings.ollama_base_url)
        return [model.get("name", "") for model in response.get("models", [])]
    except Exception as e:
        logger.error(f"Failed to list Ollama models: {e}")
        return []
