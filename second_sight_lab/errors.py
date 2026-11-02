"""Scoring failures stop the experiment instead of producing numbers."""


class ScoringError(Exception):
    """Inputs violate a scoring precondition; no metric may be reported."""


class SplitViolation(Exception):
    """An operation would tune on, or silently read, holdout data."""


class ManifestError(Exception):
    """A run's manifest or outputs are missing, altered or inconsistent."""
