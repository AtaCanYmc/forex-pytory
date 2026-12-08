class ScraperError(Exception):
    """Base exception for all forex-pytory scraper failures."""


class SourceUnavailableError(ScraperError):
    """Raised when a remote calendar portal is unreachable or returns HTTP 5xx/429."""


class ParserError(ScraperError):
    """Raised when HTML structure or expected calendar containers are missing/broken."""


class DataValidationError(ScraperError):
    """Raised when parsed event data fails schema or health validation."""
