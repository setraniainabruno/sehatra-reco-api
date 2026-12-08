"""Exceptions for the popularity engine."""

class RecommenderError(Exception):
    """Base class for every business error of the recommender."""


class InvalidConfiguration(RecommenderError, ValueError):
    """Raised when the configuration is invalid."""


class NotEnoughDataError(RecommenderError):
    """Raised when there is not enough data for popularity calculation."""