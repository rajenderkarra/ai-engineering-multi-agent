"""Factory for Strands OpenAI-compatible models."""

from strands.models.openai import OpenAIModel

from multi_agent.config.settings import Settings


def create_model(settings: Settings | None = None) -> OpenAIModel:
    """Create the configured Groq or OpenAI model."""
    settings = settings or Settings.from_env()
    params = {"extra_body": {"include_reasoning": False}} if settings.llm_provider == "groq" else {}
    return OpenAIModel(
        client_args={
            "api_key": settings.require_llm_api_key(),
            "base_url": settings.base_url,
            "max_retries": 5,
        },
        model_id=settings.model_id,
        params=params,
    )
