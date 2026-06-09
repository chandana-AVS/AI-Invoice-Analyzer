"""LLM client factory — supports Azure OpenAI and Google Gemini.

Both providers are driven through the OpenAI SDK: Azure via ``AzureOpenAI``, and
Gemini via its OpenAI-compatible endpoint. This keeps the chat-completions +
forced-tool-call extraction and the AI-search code identical across providers —
only the client and model name differ.

Select the provider with ``LLM_PROVIDER=azure|gemini`` in .env.
"""
from openai import AzureOpenAI, OpenAI

from app.config import get_settings

settings = get_settings()

# Google's OpenAI-compatible base URL (supports chat completions, function
# calling and vision via image_url, exactly like the Azure path).
_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def get_llm() -> tuple[OpenAI | AzureOpenAI, str]:
    """Return ``(client, model)`` for the configured provider."""
    if settings.llm_provider.lower() == "gemini":
        client = OpenAI(
            api_key=settings.gemini_api_key,
            base_url=_GEMINI_BASE_URL,
            max_retries=4,
        )
        return client, settings.gemini_model

    client = AzureOpenAI(
        api_key=settings.azure_openai_api_key,
        azure_endpoint=settings.azure_openai_endpoint,
        api_version=settings.azure_openai_api_version,
        max_retries=4,
    )
    return client, settings.azure_openai_deployment
