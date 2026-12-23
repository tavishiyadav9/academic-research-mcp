"""
Security module implementing two best practices:
1. Input Sanitization - prevents injection attacks
2. Rate Limiting - prevents API abuse

References:
- Rate limiting pattern (token bucket): https://en.wikipedia.org/wiki/Token_bucket
- Input sanitization best practices: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
"""

import re
import time
import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 1. INPUT SANITIZATION
# ---------------------------------------------------------------------------

# Maximum allowed length for search queries
MAX_QUERY_LENGTH = 200

# Patterns that indicate SQL injection attempts
# Reference: https://owasp.org/www-community/attacks/SQL_Injection
SQL_INJECTION_PATTERNS = [
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|EXEC|UNION)\b)",
    r"(--|;|/\*|\*/)",           # SQL comment syntax
    r"('(\s)*(OR|AND)(\s)*')",   # Classic ' OR ' injection
    r"(1\s*=\s*1)",              # Tautology attacks like 1=1
]

# Characters that should be stripped from search queries
DANGEROUS_CHARS = re.compile(r"[;'\"\\`\|\{\}\[\]<>]")


def sanitize_query(query: str) -> str:
    """
    Sanitize a search query string by:
    1. Stripping leading/trailing whitespace
    2. Enforcing maximum length
    3. Removing dangerous characters
    4. Checking for SQL injection patterns

    Args:
        query: Raw user input string

    Returns:
        Cleaned query string safe for use in API calls and database queries

    Raises:
        ValueError: If the query is empty, too long, or contains injection patterns
    """
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    # Strip whitespace
    cleaned = query.strip()

    # Enforce max length
    if len(cleaned) > MAX_QUERY_LENGTH:
        raise ValueError(
            f"Query too long ({len(cleaned)} chars). "
            f"Maximum allowed is {MAX_QUERY_LENGTH} characters."
        )

    # Remove dangerous characters
    cleaned = DANGEROUS_CHARS.sub("", cleaned)

    # Check for SQL injection patterns (case-insensitive)
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, cleaned, re.IGNORECASE):
            logger.warning(f"SQL injection attempt blocked: {cleaned[:50]}...")
            raise ValueError(
                "Query contains potentially dangerous patterns. "
                "Please use only plain search terms."
            )

    # Final check: ensure we still have meaningful content after cleaning
    if not cleaned.strip():
        raise ValueError("Query is empty after sanitization.")

    return cleaned


def validate_year(year: int | None) -> int | None:
    """
    Validate a year parameter.

    Raises:
        ValueError: If year is not a reasonable value
    """
    if year is None:
        return None

    if not isinstance(year, int):
        raise ValueError(f"Year must be an integer, got {type(year).__name__}.")

    current_year = time.localtime().tm_year
    if year < 1900 or year > current_year + 1:
        raise ValueError(
            f"Year must be between 1900 and {current_year + 1}, got {year}."
        )

    return year


def validate_limit(limit: int) -> int:
    """
    Validate and cap the limit parameter.

    Raises:
        ValueError: If limit is not a positive integer
    """
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    # Cap at 10 to prevent abuse
    return min(limit, 10)


# ---------------------------------------------------------------------------
# 2. RATE LIMITING (Sliding Window)
# ---------------------------------------------------------------------------

class RateLimiter:
    """
    Sliding window rate limiter.

    Tracks timestamps of recent requests and rejects new ones
    if the count within the window exceeds the maximum.

    Reference: Sliding window counter pattern
    https://blog.cloudflare.com/counting-things-a-lot-of-different-things/
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: list[float] = []

    def _clean_old_timestamps(self) -> None:
        """Remove timestamps that are outside the current window."""
        cutoff = time.time() - self.window_seconds
        self._timestamps = [t for t in self._timestamps if t > cutoff]

    def check(self) -> None:
        """
        Check if a new request is allowed.

        Raises:
            RuntimeError: If rate limit is exceeded, includes wait time
        """
        self._clean_old_timestamps()

        if len(self._timestamps) >= self.max_requests:
            oldest = self._timestamps[0]
            wait_time = round(oldest + self.window_seconds - time.time(), 1)
            raise RuntimeError(
                f"Rate limit exceeded: {self.max_requests} requests per "
                f"{self.window_seconds} seconds. Try again in {wait_time}s."
            )

        # Record this request
        self._timestamps.append(time.time())

    @property
    def remaining(self) -> int:
        """Number of requests remaining in the current window."""
        self._clean_old_timestamps()
        return max(0, self.max_requests - len(self._timestamps))

    def reset(self) -> None:
        """Reset the rate limiter (useful for testing)."""
        self._timestamps.clear()


# Module-level rate limiter instance shared across the server
# 10 requests per 60 seconds for Semantic Scholar API calls
search_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)