"""Failures, split by the only question that matters to the caller: is it worth trying again?"""


class ProviderError(Exception):
    retryable = True

    def __init__(self, message: str = "", retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class Unavailable(ProviderError):
    """HTTP 500 to 503, or a dropped connection."""


class RateLimited(ProviderError):
    """HTTP 429. Often says how long to wait."""


class BadRequest(ProviderError):
    """HTTP 400. The same request will fail again."""

    retryable = False


class CircuitOpen(ProviderError):
    """We did not call, because the provider has been failing."""


class AllFailed(Exception):
    """Every provider was tried. `causes` holds the last error of each one."""

    def __init__(self, causes: dict[str, BaseException]) -> None:
        super().__init__(", ".join(f"{n}: {type(e).__name__}" for n, e in causes.items()))
        self.causes = causes
