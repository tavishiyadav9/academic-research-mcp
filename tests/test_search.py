"""Quick test for the search module — makes a real API call."""
import sys
import asyncio
sys.path.insert(0, "src")
from search import search_semantic_scholar, dedupe_against_library
from library import ResearchLibrary


async def main():
    # Search Semantic Scholar
    print("Searching for 'transformer attention mechanism'...")
    results = await search_semantic_scholar(
        query="transformer attention mechanism",
        year_min=2020,
        limit=3,
    )

    print(f"Got {len(results)} results:\n")
    for p in results:
        print(f"  [{p['year']}] {p['title']}")
        print(f"         Authors: {', '.join(p['authors'][:3])}")
        print(f"         DOI: {p['doi']}")
        print()

    # Test deduplication against library
    print("Testing deduplication...")
    lib = ResearchLibrary()
    results = dedupe_against_library(results, lib)
    for p in results:
        print(f"  {p['title'][:50]}... | in_library: {p['already_in_library']}")


asyncio.run(main())