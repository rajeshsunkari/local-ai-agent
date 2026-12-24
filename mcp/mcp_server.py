"""
Standalone MCP Server for Local AI RAG Project

Exposes restaurant review retrieval and statistics
through the Model Context Protocol (MCP).
"""

import os
from pathlib import Path
from statistics import mean
from collections import Counter

from mcp.server.fastmcp import FastMCP
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings


# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Existing ChromaDB directory
DB_PATH = BASE_DIR / "chrome_langchain_db"

COLLECTION_NAME = "restaurant_reviews"

EMBEDDING_MODEL = "nomic-embed-text"


# --------------------------------------------------
# 2. Initialize MCP Server
# --------------------------------------------------

mcp = FastMCP("Restaurant Review MCP Server")


# --------------------------------------------------
# 3. Connect to Existing ChromaDB
# --------------------------------------------------

def get_vector_store():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "ChromaDB database not found. "
            "Run vector.py first."
        )

    embeddings = OllamaEmbeddings(
        model=EMBEDDING_MODEL
    )

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=str(DB_PATH),
        embedding_function=embeddings,
        create_collection_if_not_exists=False
    )

    return vector_store


# --------------------------------------------------
# 4. MCP Tool: Search Restaurant Reviews
# --------------------------------------------------

@mcp.tool()
def search_restaurant_reviews(
    query: str,
    limit: int = 5
) -> dict:

    """
    Search restaurant reviews using semantic similarity.

    Args:
        query: Natural language search question.
        limit: Maximum number of reviews to retrieve.

    Returns:
        Relevant reviews and their metadata.
    """

    if not query.strip():
        return {"error": "Search query cannot be empty"}

    if not 1 <= limit <= 10:
        return {"error": "Limit must be between 1 and 10"}

    vector_store = get_vector_store()

    documents = vector_store.similarity_search(
        query,
        k=limit
    )

    results = []

    for index, document in enumerate(documents, start=1):

        results.append({
            "source_number": index,
            "review": document.page_content,
            "rating": document.metadata.get(
                "rating",
                document.metadata.get("Rating")
            ),
            "date": document.metadata.get(
                "date",
                document.metadata.get("Date")
            )
        })

    return {
        "query": query,
        "total_results": len(results),
        "reviews": results
    }


# --------------------------------------------------
# 5. MCP Tool: Get Review Statistics
# --------------------------------------------------

@mcp.tool()
def get_review_statistics() -> dict:

    """
    Calculate statistics from indexed restaurant reviews.

    Returns:
        Total reviews, average rating,
        and rating distribution.
    """

    vector_store = get_vector_store()

    records = vector_store.get(
        include=["metadatas"]
    )

    metadata_list = records.get("metadatas") or []

    ratings = []

    for metadata in metadata_list:

        if not metadata:
            continue

        rating = metadata.get(
            "rating",
            metadata.get("Rating")
        )

        if rating is not None:
            try:
                ratings.append(float(rating))
            except (ValueError, TypeError):
                continue

    return {
        "total_reviews": len(records.get("ids") or []),
        "reviews_with_rating": len(ratings),
        "average_rating": (
            round(mean(ratings), 2)
            if ratings else None
        ),
        "rating_distribution": dict(
            Counter(str(rating) for rating in ratings)
        )
    }


# --------------------------------------------------
# 6. Start MCP Server
# --------------------------------------------------

if __name__ == "__main__":

    mcp.run(transport="stdio")