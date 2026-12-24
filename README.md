# Local Restaurant Review RAG Assistant

A **local, proof-of-concept Retrieval-Augmented Generation (RAG) application** that answers questions about a pizza restaurant using customer reviews. It combines a locally served Ollama language model with semantic retrieval from ChromaDB and a Streamlit chat interface that displays the retrieved reviews behind its answers.

> **Status:** Learning PoC, not a production-ready or autonomous AI agent. The current implementation uses a retrieval-and-generation pipeline; tool calling, MCP, multi-agent orchestration, and human approval are future ideas, not implemented features.

## Features

- Ask natural-language questions about restaurant reviews.
- Retrieve semantically similar reviews from a local ChromaDB collection.
- Generate answers with a locally hosted `llama3.2:1b` model through Ollama.
- Display numbered inline citation instructions and an expandable list of retrieved review sources, including rating and date metadata when available.
- Adjust the number of retrieved reviews (1–10) and the chat model in the Streamlit sidebar.
- Use either the Streamlit interface or a simpler terminal-based question-answering loop.
- Inspect stored ChromaDB documents, metadata, and embedding dimensions using a utility script.

**Important:** Source references are generated and shown, but the code does not automatically verify that every model claim is supported by its cited review. Reviews are opinions, not verified restaurant facts.

## Architecture

```text
realistic_restaurant_reviews.csv
       |
       v
vector.py: CSV -> LangChain Documents -> Ollama embeddings (nomic-embed-text)
       |
       v
ChromaDB: ./chrome_langchain_db  [restaurant_reviews collection]
       ^
       | similarity search / retriever
       |
Question -> Streamlit UI or CLI -> Retrieved reviews -> Prompt -> Ollama LLM
                       |                                |
                       +---- source list and answer <--+
```

All model inference and embeddings are configured for a local Ollama server. No hosted LLM API is required by the provided code.

## Technology stack

| Component | Technology | Purpose |
| --- | --- | --- |
| Language | Python | Application and ingestion scripts |
| LLM serving | Ollama | Local model inference |
| Chat model | `llama3.2:1b` (default) | Answer generation |
| Embedding model | `nomic-embed-text` | Semantic representation of reviews |
| RAG orchestration | LangChain | Prompts, documents, retrieval and model integration |
| Vector store | ChromaDB / `langchain-chroma` | Persistent similarity search |
| Web UI | Streamlit | Chat, retrieval settings, source display |
| Data handling | pandas | Read restaurant reviews from CSV |

## Repository files

The supplied source files were named `main 1.py`, `vector 1.py`, and `view_chroma 1.py` when shared. **Rename them before running** so imports and commands match:

```text
.
├── main.py                  # Terminal Q&A interface
├── streamlit_app.py         # Streamlit chat UI with retrieved-review citations
├── vector.py                # CSV ingestion, embeddings and ChromaDB retriever
├── view_chroma.py           # Inspect local ChromaDB records
├── realistic_restaurant_reviews.csv  # Required input dataset; not included here
└── README.md
```

The `chrome_langchain_db/` directory is created locally after ingestion and should normally be excluded from Git.

## Prerequisites

- Python 3.10+ (recommended; package compatibility may vary)
- Ollama installed and running locally at `http://127.0.0.1:11434`
- Enough local disk space and memory for the Ollama models
- A CSV named `realistic_restaurant_reviews.csv` in the project directory with columns **`Title`, `Review`, `Rating`, `Date`**

Example **illustrative** CSV row (not actual project data):

```csv
Title,Review,Rating,Date
Friendly service,"The pizza was tasty and staff were helpful.",5,2026-01-01
```

## Setup

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install streamlit pandas langchain-core langchain-ollama langchain-chroma chromadb
```

For reproducibility, pin tested dependency versions in a `requirements.txt` after validating the application in your environment.

### 3. Start Ollama and pull the models

Install Ollama using its official instructions, then ensure the local service is running. On installations where it is not already running:

```bash
ollama serve
```

In a second terminal:

```bash
ollama pull llama3.2:1b
ollama pull nomic-embed-text
```

### 4. Build the vector store

Place the CSV in the repository root, then run:

```bash
python vector.py
```

This script concatenates each row's `Title` and `Review`, stores `Rating` and `Date` as metadata, generates embeddings, and persists them in `./chrome_langchain_db` under the `restaurant_reviews` collection.

**Note:** The current ingestion script only adds records when the database directory does not exist. Changing the CSV will not automatically re-index existing data. For a fresh demo, stop the app, back up or remove the generated `chrome_langchain_db` directory, and run `python vector.py` again. Do not remove the directory if it contains data you need.

### 5. Launch the Streamlit app

```bash
streamlit run streamlit_app.py
```

Use the local URL shown by Streamlit (typically `http://localhost:8501`). Ask a question such as:

> What do reviewers say about the pizza and service?

Expand **Sources: retrieved customer reviews** to inspect the supporting passages. The sidebar lets you change the chat model and the number of reviews retrieved.

### Optional: terminal version

```bash
python main.py
```

Enter questions and type `q` to quit. This version uses the retriever from `vector.py` and prints answers without the Streamlit source panel.

### Optional: inspect ChromaDB

```bash
python view_chroma.py
```

This lists collections, counts records, and displays up to 10 stored documents with metadata and embedding information.

## How retrieval and citations work

1. The question is embedded using `nomic-embed-text`.
2. ChromaDB returns the most similar review documents (five by default in the terminal; configurable from one to ten in Streamlit).
3. Streamlit numbers the retrieved reviews (`[1]`, `[2]`, etc.) and includes their text and metadata in the LLM prompt.
4. The prompt instructs the model to answer using only those reviews and include inline numbered citations.
5. Streamlit displays the answer and the corresponding retrieved reviews in an expandable source panel.

Citation numbering is **per question**, not a stable global document ID. The model can still produce unsupported claims or invalid citations; manual review or automated groundedness evaluation is needed before relying on results.

## Known limitations

- Built for a single restaurant-review CSV, not enterprise document ingestion.
- No autonomous tool calling, agent state machine, MCP server, multi-agent collaboration, or human-in-the-loop approval.
- No authentication, role-based authorization, or per-user document access controls.
- No automated test suite, evaluation metrics, CI/CD pipeline, or distributed tracing in the supplied files.
- The app uses local filesystem persistence; it is not configured for multi-user or cloud deployment.
- The current `vector.py` ingestion approach does not update an existing index when source data changes.
- The Streamlit app displays exceptions for debugging; avoid exposing raw errors to untrusted users.

## Suggested evaluation approach

Create a small set of questions with expected supporting reviews and check:

- Whether relevant reviews appear in the retrieved top-k results.
- Whether each answer is grounded in those reviews.
- Whether every inline citation points to the correct retrieved review.
- Whether the system says evidence is insufficient when appropriate.
- Response latency and failure behavior when Ollama is unavailable.

Do not report accuracy percentages until you have measured them.

## Git hygiene and data handling

Recommended `.gitignore` entries:

```gitignore
.venv/
__pycache__/
.pytest_cache/
.env
.env.*
!.env.example
chrome_langchain_db/
*.log
```

Review the CSV before committing it. Only publish data you have permission to redistribute. Do not commit secrets, confidential documents, or locally generated vector databases.

## Acknowledgements & Credits

This project was initially developed as a hands-on learning exercise
following tutorials from the Tech With Tim YouTube channel.

The tutorials provided foundational guidance for implementing a
local Retrieval-Augmented Generation (RAG) application using
Python, Ollama, LangChain, and ChromaDB.

Building on this foundation, I independently developed additional
capabilities, including:

- **Streamlit Chat Interface:** An interactive interface for querying
  restaurant reviews using natural language.
- **ChromaDB Inspection Utility (`view_chroma.py`):** Developed a
  utility to inspect stored documents, metadata, embeddings, and
  collection statistics, supporting debugging and a deeper
  understanding of vector database operations.

The project continues to evolve through independent experimentation, with a long-term vision of exploring Agentic AI capabilities.

**Reference:** [Tech With Tim](https://www.youtube.com/@TechWithTim)

---

## Development Update: MCP Server and Client (24 December 2026)

> **Status update:** The standalone MCP server and Python MCP client are now **implemented and locally tested**.  

### Implemented components

The existing `local-ai-agent` project now includes:

```text
local-ai-agent/
├── main.py
├── streamlit_app.py
├── vector.py
├── view_chroma.py
├── mcp/
│   ├── mcp_server.py
│   └── mcp_client.py
├── requirements.txt
└── README.md
```

- **`mcp/mcp_server.py`** exposes the existing `restaurant_reviews` ChromaDB collection through MCP tools.
- **`mcp/mcp_client.py`** starts the server as a subprocess, initializes an MCP session, discovers tools, invokes a selected tool, and prints the returned data.
- **`requirements.txt`** includes the MCP Python SDK. The implementation uses the **v1 `FastMCP` API** (`from mcp.server.fastmcp import FastMCP`), so the dependency should be pinned to a tested v1 version or constrained to `<2`.

### MCP tools

| Tool | Input | Result |
| --- | --- | --- |
| `search_restaurant_reviews` | `query` (text), `limit` (1–10) | Semantically similar review passages with available rating and date metadata. |
| `get_review_statistics` | None | Total indexed reviews, number with ratings, average rating, and rating distribution. |

The search tool uses the existing ChromaDB index and Ollama `nomic-embed-text` embeddings. The statistics tool calculates results deterministically in Python, without using an LLM.

### MCP execution flow

1. The MCP client launches the Python server using **stdio**.
2. The client initializes a session and discovers the available tools.
3. The client explicitly invokes a selected tool.
4. The server queries ChromaDB or calculates statistics from its metadata.
5. The server returns structured results to the client.

**This is tool invocation through MCP, not autonomous agent behavior.** The local LLM does not yet decide which MCP tool to call.

### How to test

Run these commands from the project root, using the project's virtual environment:

```cmd
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

**Option A: MCP Inspector** (requires Node.js/npm, `npx`, and `uv` in the development environment):

```cmd
mcp dev mcp/mcp_server.py
```

**Option B: Standalone Python MCP client** (does not require MCP Inspector or Claude Desktop):

```cmd
python mcp\mcp_client.py --query "Do they sell biryani?" --limit 5
python mcp\mcp_client.py --statistics
```

The Python client starts the server automatically. Do not start a separate interactive `stdio` server for these commands.

### Verified local results

Both MCP tools were successfully discovered and invoked through MCP Inspector and the standalone Python client. The statistics test returned:

| Metric | Observed result |
| --- | ---: |
| Indexed reviews | 123 |
| Reviews with ratings | 123 |
| Average rating | 3.59 / 5 |
| 5-star reviews | 56 |
| 4-star reviews | 7 |
| 3-star reviews | 20 |
| 2-star reviews | 34 |
| 1-star reviews | 6 |

These values describe the **local test dataset**, not production performance. The test query about biryani retrieved related reviews but did not confirm whether biryani is sold. Semantic similarity alone does not establish that a question is answerable.

### Next milestone

Integrate an Ollama model capable of tool calling with the MCP client, allowing natural-language requests to select tools and generate evidence-grounded responses. LangGraph orchestration, automated evaluations, access controls, and human approval are later enhancements.

### Development acknowledgement

The MCP server and client were developed with assistance from **Microsoft Copilot**. The implementation uses standard patterns from the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).  
