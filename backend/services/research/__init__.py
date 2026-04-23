from backend.services.research.base import ResearchProvider, SourceRecord
from backend.services.research.mock_provider import MockResearchProvider


def get_research_provider(provider_name: str | None = None) -> ResearchProvider:
    """Factory: return the configured research provider."""
    import os

    name = provider_name or os.environ.get("RESEARCH_PROVIDER", "mock")
    if name == "mock":
        return MockResearchProvider()
    raise ValueError(
        f"Unknown research provider: {name!r}. "
        "Valid options: 'mock'. (Future: 'brave', 'tavily', 'bedrock_kb')"
    )


__all__ = ["ResearchProvider", "SourceRecord", "MockResearchProvider", "get_research_provider"]
