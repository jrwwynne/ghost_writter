"""Abstract base class defining the research provider contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SourceRecord:
    """
    A single source record returned by a research provider.

    Matches the research pack format required by the Research Agent.
    """

    claim_id: str
    claim_text: str
    source_title: str
    source_url: str
    evidence_summary: str
    confidence_score: float  # 0.0 – 1.0
    ambiguity_notes: str | None = None


class ResearchProvider(ABC):
    """
    Interface for all research source providers.

    Implementations must return a list of SourceRecord objects given a topic
    and an optional list of claims to investigate. The MVP ships with a mock
    provider; future providers can integrate Brave Search, Tavily, or
    Bedrock Knowledge Bases without changing agent code.
    """

    @abstractmethod
    def search(self, topic: str, claims: list[str] | None = None) -> list[SourceRecord]:
        """
        Search for sources relevant to `topic` and optionally specific `claims`.

        Args:
            topic:  The blog topic (free text).
            claims: Optional list of claim strings to find evidence for.

        Returns:
            List of SourceRecord objects, sorted by confidence_score descending.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable provider name for logging."""
        ...
