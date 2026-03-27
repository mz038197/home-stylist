"""Generation service package."""

from .base import GeneratedHotspot, GeneratedVariant, GenerationAdapter
from .stub_adapter import StubGenerationAdapter

__all__ = [
    "GeneratedHotspot",
    "GeneratedVariant",
    "GenerationAdapter",
    "StubGenerationAdapter",
]
