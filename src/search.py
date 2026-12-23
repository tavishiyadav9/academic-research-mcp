"""
Search module — queries the Semantic Scholar API for academic papers.

This powers the MCP tool that lets Claude search for new papers.
Includes deduplication against the local library.

References:
- Semantic Scholar API docs: https://api.semanticscholar.org/api-docs/graph
- httpx async client: https://www.python-httpx.org/
"""

import logging
import httpx

logger = logging.getLogger(__name__)

# Semantic Scholar API endpoint for paper search
# Reference: https://api.semanticscholar.org/api-docs/graph#tag/Paper-Data/operation/get_graph_paper_relevance_search
S2_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

# Fields we want back from the API
S2_FIELDS = "paperId,title,authors,year,abstract,externalIds,url,venue"

# Request timeout in seconds
REQUEST_TIMEOUT = 15


async def search_semantic_scholar(
    query: str,
    api_key: str | None = None,
    year_min: int | None = None,
    limit: int = 5,
) -> list[dict]:
    """
    Search Semantic Scholar for papers matching a query.

    Args:
        query: Search terms (should already be sanitized)
        api_key: Optional S2 API key for higher rate limits
        year_min: Only return papers from this year or later
        limit: Number of results to return (max 10)

    Returns:
        List of paper dictionaries with standardized fields
    """
    params = {
        "query": query,
        "limit": limit,
        "fields": S2_FIELDS,
    }

    # Semantic Scholar uses "year" param with format "2020-" for min year
    if year_min:
        params["year"] = f"{year_min}-"

    headers = {"Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.get(
            S2_SEARCH_URL,
            params=params,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

    papers = []
    for item in data.get("data", []):
        paper = _normalize_paper(item)
        if paper:
            papers.append(paper)

    logger.info(f"Search for '{query}' returned {len(papers)} results.")
    return papers


def _normalize_paper(raw: dict) -> dict | None:
    """
    Normalize a Semantic Scholar API response into our standard format.

    Returns None if essential data (title) is missing.
    """
    title = raw.get("title")
    if not title:
        return None

    authors = []
    for author in raw.get("authors", []):
        name = author.get("name")
        if name:
            authors.append(name)

    external_ids = raw.get("externalIds") or {}
    doi = external_ids.get("DOI")

    url = raw.get("url", "")
    if not url and raw.get("paperId"):
        url = f"https://www.semanticscholar.org/paper/{raw['paperId']}"

    return {
        "title": title,
        "authors": authors,
        "year": raw.get("year"),
        "doi": doi,
        "abstract": raw.get("abstract") or "No abstract available.",
        "url": url,
        "venue": raw.get("venue") or "Unknown venue",
        "semantic_scholar_id": raw.get("paperId"),
    }


def dedupe_against_library(search_results: list[dict], library) -> list[dict]:
    """
    Flag papers that already exist in the local library.

    Checks by DOI match. Adds an 'already_in_library' boolean field.
    """
    for paper in search_results:
        doi = paper.get("doi")
        paper["already_in_library"] = library.has_doi(doi) if doi else False
    return search_results