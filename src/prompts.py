"""
Prompts module — defines reusable prompt templates for the MCP server.

Prompts in MCP are like saved workflows that Claude can follow.
They tell Claude how to combine resources and tools to produce output.

Reference:
- MCP Prompts spec: https://modelcontextprotocol.io/docs/concepts/prompts
"""

LITERATURE_REVIEW_TEMPLATE = """You are an academic research assistant. Generate a structured \
literature review on the topic: "{topic}".

Follow these steps:

1. **Check the Research Library**: First, read the research_library resource to see what papers \
are already saved on this topic.

2. **Search for New Papers**: Use the search_papers tool to find recent relevant papers. \
Use year_min={year_min} to focus on recent work if appropriate.

3. **Synthesize**: Combine papers from the library and the search into a literature review \
with the following structure:

   ## Overview
   A 2-3 sentence summary of the research landscape for this topic.

   ## Key Themes
   Identify 2-4 major themes across the papers. For each theme:
   - Describe the theme
   - Cite the relevant papers
   - Highlight key findings

   ## Research Gaps
   Identify 2-3 gaps or limitations in the current research.

   ## Future Directions
   Propose 2-3 concrete directions for future research.

   ## References
   List all papers cited, formatted as:
   Author(s) (Year). Title. Venue/Source. DOI/URL

Important guidelines:
- Clearly distinguish between papers from your library (already saved) and newly found papers.
- Be specific — cite actual paper titles and authors.
- If the library has no relevant papers, note this and rely on search results.
- Keep the review concise but thorough (aim for 500-800 words).
"""


def build_literature_review_prompt(topic: str, year_min: int = 2020) -> str:
    """
    Build the literature review prompt with the given topic.

    Args:
        topic: Research topic to review
        year_min: Minimum year for paper search (default 2020)

    Returns:
        Formatted prompt string
    """
    return LITERATURE_REVIEW_TEMPLATE.format(topic=topic, year_min=year_min)