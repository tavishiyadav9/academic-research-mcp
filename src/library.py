"""
Research library module — manages a local SQLite database of saved papers.

This powers the MCP resource that lets Claude browse saved papers.

References:
- SQLite Python docs: https://docs.python.org/3/library/sqlite3.html
- Parameterized queries for safety: https://bobby-tables.com/python
"""

import json
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Default database location — lives in the project's data/ folder
DEFAULT_DB_PATH = Path(__file__).parent.parent / "data" / "papers.db"


class ResearchLibrary:
    """
    Local SQLite-backed library of academic papers.

    Provides CRUD operations and filtered queries over saved papers.
    Uses parameterized queries throughout to prevent SQL injection
    (defense in depth — input sanitization is the first line).
    """

    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection with row factory enabled."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Create the papers table if it doesn't exist."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    authors TEXT NOT NULL,
                    year INTEGER,
                    doi TEXT,
                    abstract TEXT,
                    tags TEXT,
                    url TEXT,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_papers_tags ON papers(tags)
            """)
            conn.commit()

    def _row_to_dict(self, row: sqlite3.Row) -> dict:
        """
        Convert a database row to a clean dictionary.

        Tags and authors are stored as JSON strings in the DB
        and parsed back into lists here.
        """
        paper = dict(row)
        try:
            paper["authors"] = json.loads(paper["authors"])
        except (json.JSONDecodeError, TypeError):
            paper["authors"] = [paper["authors"]]
        try:
            paper["tags"] = json.loads(paper["tags"])
        except (json.JSONDecodeError, TypeError):
            paper["tags"] = []
        return paper

    def list_papers(
        self,
        tag: str | None = None,
        year_min: int | None = None,
        keyword: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        """
        List papers with optional filters.

        All filters use parameterized queries to prevent SQL injection.
        """
        query = "SELECT * FROM papers WHERE 1=1"
        params: list = []

        if tag:
            query += " AND LOWER(tags) LIKE ?"
            params.append(f"%{tag.lower()}%")

        if year_min:
            query += " AND year >= ?"
            params.append(year_min)

        if keyword:
            query += " AND (LOWER(title) LIKE ? OR LOWER(abstract) LIKE ?)"
            kw = f"%{keyword.lower()}%"
            params.append(kw)
            params.append(kw)

        query += " ORDER BY year DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            rows = conn.execute(query, params).fetchall()

        return [self._row_to_dict(row) for row in rows]

    def get_paper(self, paper_id: int) -> dict | None:
        """Get a single paper by ID."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM papers WHERE id = ?", (paper_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def add_paper(
        self,
        title: str,
        authors: list[str],
        year: int | None = None,
        doi: str | None = None,
        abstract: str | None = None,
        tags: list[str] | None = None,
        url: str | None = None,
    ) -> int:
        """Add a paper to the library. Returns the new paper's ID."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO papers (title, authors, year, doi, abstract, tags, url)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    json.dumps(authors),
                    year,
                    doi,
                    abstract,
                    json.dumps(tags or []),
                    url,
                ),
            )
            conn.commit()
            paper_id = cursor.lastrowid
            logger.info(f"Added paper '{title}' with ID {paper_id}")
            return paper_id

    def has_doi(self, doi: str) -> bool:
        """Check if a paper with this DOI already exists (for deduplication)."""
        if not doi:
            return False
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM papers WHERE doi = ?", (doi,)
            ).fetchone()
        return row is not None

    def count(self) -> int:
        """Return total number of papers in the library."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) as cnt FROM papers").fetchone()
        return row["cnt"]


def seed_sample_data(library: ResearchLibrary) -> None:
    """
    Seed the library with sample papers for demo purposes.
    Only adds papers if the library is empty.
    """
    if library.count() > 0:
        logger.info("Library already has data, skipping seed.")
        return

    sample_papers = [
        {
            "title": "Attention Is All You Need",
            "authors": ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar",
                        "Jakob Uszkoreit", "Llion Jones", "Aidan N. Gomez",
                        "Lukasz Kaiser", "Illia Polosukhin"],
            "year": 2017,
            "doi": "10.48550/arXiv.1706.03762",
            "abstract": (
                "The dominant sequence transduction models are based on complex "
                "recurrent or convolutional neural networks that include an encoder "
                "and a decoder. We propose a new simple network architecture, the "
                "Transformer, based solely on attention mechanisms."
            ),
            "tags": ["transformers", "NLP", "attention", "deep-learning"],
            "url": "https://arxiv.org/abs/1706.03762",
        },
        {
            "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
            "authors": ["Jacob Devlin", "Ming-Wei Chang", "Kenton Lee",
                        "Kristina Toutanova"],
            "year": 2019,
            "doi": "10.48550/arXiv.1810.04805",
            "abstract": (
                "We introduce a new language representation model called BERT, "
                "which stands for Bidirectional Encoder Representations from "
                "Transformers. BERT is designed to pre-train deep bidirectional "
                "representations from unlabeled text."
            ),
            "tags": ["NLP", "transformers", "pre-training", "language-models"],
            "url": "https://arxiv.org/abs/1810.04805",
        },
        {
            "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
            "authors": ["Patrick Lewis", "Ethan Perez", "Aleksandra Piktus",
                        "Fabio Petroni", "Vladimir Karpukhin", "Naman Goyal",
                        "Heinrich Küttler", "Mike Lewis", "Wen-tau Yih",
                        "Tim Rocktäschel", "Sebastian Riedel", "Douwe Kiela"],
            "year": 2020,
            "doi": "10.48550/arXiv.2005.11401",
            "abstract": (
                "Large pre-trained language models have been shown to store factual "
                "knowledge in their parameters. We explore a general-purpose "
                "fine-tuning recipe for retrieval-augmented generation (RAG)."
            ),
            "tags": ["RAG", "NLP", "retrieval", "knowledge-intensive"],
            "url": "https://arxiv.org/abs/2005.11401",
        },
        {
            "title": "ReAct: Synergizing Reasoning and Acting in Language Models",
            "authors": ["Shunyu Yao", "Jeffrey Zhao", "Dian Yu",
                        "Nan Du", "Izhak Shafran", "Karthik Narasimhan",
                        "Yuan Cao"],
            "year": 2023,
            "doi": "10.48550/arXiv.2210.03629",
            "abstract": (
                "While large language models have demonstrated impressive capabilities "
                "across tasks in language understanding and interactive decision making, "
                "their abilities for reasoning and acting are studied separately. We "
                "propose ReAct, a general paradigm that synergizes reasoning and acting."
            ),
            "tags": ["LLM-agents", "reasoning", "tool-use", "prompting"],
            "url": "https://arxiv.org/abs/2210.03629",
        },
        {
            "title": "Toolformer: Language Models Can Teach Themselves to Use Tools",
            "authors": ["Timo Schick", "Jane Dwivedi-Yu", "Roberto Dessì",
                        "Roberta Raileanu", "Maria Lomeli", "Luke Zettlemoyer",
                        "Nicola Cancedda", "Thomas Scialom"],
            "year": 2023,
            "doi": "10.48550/arXiv.2302.04761",
            "abstract": (
                "Language models exhibit remarkable abilities to solve new tasks "
                "from just a few examples or textual instructions. We show that "
                "LMs can teach themselves to use external tools via simple APIs."
            ),
            "tags": ["LLM-agents", "tool-use", "API", "self-supervised"],
            "url": "https://arxiv.org/abs/2302.04761",
        },
    ]

    for paper in sample_papers:
        library.add_paper(**paper)

    logger.info(f"Seeded library with {len(sample_papers)} sample papers.")