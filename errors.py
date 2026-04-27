class SearchError(Exception):
    """Base search error."""


class SerpApiError(SearchError):
    """Errors contacting SerpAPI."""


class RateLimitError(SearchError):
    """SerpAPI rate-limit reached."""


class EmptyResultsError(SearchError):
    """SerpAPI returned nothing."""
