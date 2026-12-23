# Academic Research MCP Server

An MCP server for academic research that lets Claude Desktop browse saved papers, search for new ones via Semantic Scholar, and generate structured literature reviews.

**What it offers:** 2 tools, 1 prompt and 2 resources, with input sanitization and rate limiting

## What it does

- **browse_library** - shows papers saved in a local SQLite database, with optional tag/keyword filtering
- **search_papers** - searches Semantic Scholar for new papers and flags duplicates already in your library
- **literature_review** - prompt template that walks Claude through creating a lit review from saved + searched papers

## Security: 
- **input sanitization** - blocks SQL injection, XSS, oversized inputs
- **rate limiting** - 10 req/min sliding window.

## Prerequisites

- Python 3.11+
- uv - install from https://docs.astral.sh/uv/
- Claude Desktop - download from https://claude.ai/download

## File structure

    src/
      server.py       - main MCP server, registers tools/prompts/resources
      library.py      - SQLite database for saved papers
      search.py       - Semantic Scholar API integration
      prompts.py      - literature review prompt template
      security.py     - input sanitization + rate limiting
    tests/
      test_sanitization.py  - exploit demos for input sanitization
      test_rate_limit.py    - exploit demos for rate limiting
    claude_desktop_config.json - MCP configuration for Claude Desktop
    .env.example             - template for environment variables
    requirements.txt         - Python dependencies

## Setup Instructions

### 1. Clone and set up environment
```bash
git clone <repo-url>
cd academic-research-mcp
uv venv
# macOS/Linux:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

uv pip install -r requirements.txt
```

### 2. Configure environment variables
```bash
cp .env.example .env
# Edit .env and add your Semantic Scholar API key (optional)
```

The server uses `python-dotenv` with `pathlib.Path` to load secrets (see `src/server.py`).

### 3. Run exploit tests
```bash
python tests/test_sanitization.py
python tests/test_rate_limit.py
```

### 4. Test with MCP Inspector
```bash
uv run mcp dev src/server.py
```

### 5. Install in Claude Desktop

Open Claude Desktop → Settings → Developer → Edit Config. Add:
```json
{
  "mcpServers": {
    "academic-research": {
      "command": "C:\\path\\to\\academic-research-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\academic-research-mcp\\src\\server.py"]
    }
  }
}
```

Update the paths, save, and restart Claude Desktop.

## Best Practices

### 1. Input Sanitization (`src/security.py`)
- Strips dangerous characters (`;`, `'`, `"`, `<`, `>`, etc.)
- Blocks SQL injection patterns (`DROP`, `UNION SELECT`, `1=1`)
- Enforces max query length (200 chars)
- Validates year and limit parameters
- Database queries also use parameterized queries (defense in depth)

### 2. Rate Limiting (`src/security.py`)
- Sliding window algorithm: 10 requests per 60 seconds
- Returns remaining request count in responses
- Helpful error messages with wait time when exceeded

## Code Citations

All citations are included as comments in source files. Key references:
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
- FastMCP quickstart: https://modelcontextprotocol.io/docs/develop/build-server
- Semantic Scholar API: https://api.semanticscholar.org/api-docs/graph
- OWASP Input Validation: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- Sliding window rate limiting: https://blog.cloudflare.com/counting-things-a-lot-of-different-things/
- SQLite parameterized queries: https://bobby-tables.com/python
