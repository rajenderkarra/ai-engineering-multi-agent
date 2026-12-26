"""Application exceptions."""


class ConfigurationError(ValueError):
    """Raised when application configuration is missing or invalid."""


class MultiAgentError(RuntimeError):
    """Base exception for multi-agent examples."""


class DecisionMarkerError(MultiAgentError):
    """Raised when a graph decision agent returns an invalid marker."""
