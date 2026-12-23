"""
Academic Research MCP Server
============================

An MCP server for academic research that exposes:
- Resource: research_library — browse saved papers from a local SQLite database
- Tool: search_papers — search Semantic Scholar for new papers
- Prompt: literature_review — synthesize papers into a structured lit review

References:
- MCP Python SDK quickstart: https://modelcontextprotocol.io/docs/develop/build-server
- FastMCP server pattern: https://github.com/modelcontextprotocol/python-sdk#quickstart
- Semantic Scholar API: https://api.semanticscholar.org/api-docs/graph

Usage:
    # Development mode (with MCP Inspector)
    uv run mcp dev src/server.py

    # Run directly
    uv run python src/server.py
"""

import json
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Import our modules
from library import ResearchLibrary, seed_sample_data
from search import search_semantic_scholar, dedupe_against_library
from prompts import build_literature_review_prompt
from security import (
    sanitize_query,
    validate_year,
    validate_limit,
    search_rate_limiter,
)

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

# Load environment variables from .env file
# Using pathlib.Path
# Reference: https://pypi.org/project/python-dotenv/
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Semantic Scholar API key (optional — increases rate limits)
S2_API_KEY = os.getenv("S2_API_KEY")

# Configure logging to stderr (CRITICAL: stdout is reserved for MCP JSON-RPC)
# Reference: https://modelcontextprotocol.io/docs/develop/build-server
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("academic-research-server")

# ---------------------------------------------------------------------------
# INITIALIZE COMPONENTS
# ---------------------------------------------------------------------------

# Initialize FastMCP server
# Reference: https://github.com/modelcontextprotocol/python-sdk#quickstart
mcp = FastMCP("Academic Research")

# Initialize the research library (SQLite database)
db_path = Path(__file__).parent.parent / "data" / "papers.db"
library = ResearchLibrary(db_path=db_path)

# Seed sample data for demo purposes
seed_sample_data(library)

# ---------------------------------------------------------------------------
# RESOURCE: research_library
# ---------------------------------------------------------------------------

@mcp.resource("research://library")
def research_library() -> str:
    """
    Browse the saved research paper library.

    Returns all papers currently saved in the local database as JSON.
    Claude reads this resource to know what papers are already available
    before searching for new ones.
    """
    papers = library.list_papers()
    summary = {
        "total_papers": len(papers),
        "papers": papers,
    }
    return json.dumps(summary, indent=2, default=str)


@mcp.resource("research://library/filter/{tag}")
def research_library_by_tag(tag: str) -> str:
    """
    Browse saved papers filtered by a specific tag.

    Args:
        tag: Tag to filter papers by (e.g., 'NLP', 'transformers', 'LLM-agents')
    """
    papers = library.list_papers(tag=tag)
    summary = {
        "filter": {"tag": tag},
        "total_papers": len(papers),
        "papers": papers,
    }
    return json.dumps(summary, indent=2, default=str)

# ---------------------------------------------------------------------------
# TOOL: browse_library (makes the resource data accessible as a tool)
# ---------------------------------------------------------------------------

@mcp.tool()
def browse_library(
    tag: str | None = None,
    keyword: str | None = None,
) -> str:
    """
    Browse the saved research paper library.

    Returns papers currently saved in the local database. Optionally filter
    by tag or keyword. Use this to see what papers are already available
    before searching for new ones.

    Args:
        tag: Optional tag to filter by (e.g., "NLP", "transformers", "LLM-agents")
        keyword: Optional keyword to search in titles and abstracts
    """
    papers = library.list_papers(tag=tag, keyword=keyword)
    summary = {
        "total_papers": len(papers),
        "filters_applied": {"tag": tag, "keyword": keyword},
        "papers": papers,
    }
    return json.dumps(summary, indent=2, default=str)

# ---------------------------------------------------------------------------
# TOOL: search_papers
# ---------------------------------------------------------------------------

@mcp.tool()
async def search_papers(
    query: str,
    year_min: int | None = None,
    limit: int = 5,
) -> str:
    """
    Search Semantic Scholar for academic papers matching a query.

    Searches the Semantic Scholar academic database and returns matching papers
    with titles, authors, abstracts, and other metadata. Results are automatically
    checked against the local library to flag papers you already have saved.

    Args:
        query: Search keywords (e.g., "LLM agents for software engineering")
        year_min: Optional minimum publication year to filter results (e.g., 2023)
        limit: Number of results to return, between 1 and 10 (default: 5)
    """
    try:
        # --- SECURITY: Input Sanitization ---
        clean_query = sanitize_query(query)
        validated_year = validate_year(year_min)
        validated_limit = validate_limit(limit)

        # --- SECURITY: Rate Limiting ---
        search_rate_limiter.check()

        # --- SEARCH: Call Semantic Scholar API ---
        results = await search_semantic_scholar(
            query=clean_query,
            api_key=S2_API_KEY,
            year_min=validated_year,
            limit=validated_limit,
        )

        # --- DEDUPE: Flag papers already in library ---
        results = dedupe_against_library(results, library)

        response = {
            "query": clean_query,
            "results_count": len(results),
            "rate_limit_remaining": search_rate_limiter.remaining,
            "papers": results,
        }

        return json.dumps(response, indent=2, default=str)

    except ValueError as e:
        # Input validation errors — no sensitive info leaked
        return json.dumps({"error": "Input validation failed", "detail": str(e)})

    except RuntimeError as e:
        # Rate limiting errors
        return json.dumps({"error": "Rate limit exceeded", "detail": str(e)})

    except Exception as e:
        # Catch-all: log full error but return safe message only
        logger.error(f"Search failed: {type(e).__name__}: {e}", exc_info=True)
        return json.dumps({
            "error": "Search failed",
            "detail": "An internal error occurred. Please try again later.",
        })


# ---------------------------------------------------------------------------
# PROMPT: literature_review
# ---------------------------------------------------------------------------

@mcp.prompt()
def literature_review(topic: str, year_min: int = 2020) -> str:
    """
    Generate a structured literature review on a research topic.

    This prompt instructs Claude to:
    1. Check the research_library resource for existing papers
    2. Search for new papers using the search_papers tool
    3. Synthesize everything into a themed literature review

    Args:
        topic: The research topic to review (e.g., "LLM agents for code generation")
        year_min: Minimum year for searching recent papers (default: 2020)
    """
    return build_literature_review_prompt(topic=topic, year_min=year_min)


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Starting Academic Research MCP Server...")
    logger.info(f"Database: {db_path}")
    logger.info(f"Papers in library: {library.count()}")
    logger.info(f"S2 API key: {'configured' if S2_API_KEY else 'not set (using free tier)'}")
    mcp.run()