"""Exception hierarchy for the sizing model."""

__all__ = ["ConvergenceError", "ModelInputError", "RotorcraftError", "SizingError"]


class RotorcraftError(Exception):
    """Base class for every error raised by this package."""


class ModelInputError(RotorcraftError, ValueError):
    """An input parameter is outside its physical or modelled range."""


class ConvergenceError(RotorcraftError, RuntimeError):
    """A trim, root or fixed-point solve did not converge."""


class SizingError(RotorcraftError, RuntimeError):
    """A mission or mass closure has no admissible solution."""
