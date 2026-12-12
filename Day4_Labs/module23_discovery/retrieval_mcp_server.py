"""Module 22: the retrieval tool from earlier labs (rag_tool.py), wrapped as an MCP server.

Primitives it exposes:
  tool      search_documents(query, k)   retrieval only (FAISS + bge-small): chunks with ids to cite
  resource  docs://index, docs://{source}  read-only documents, for the client to read directly
  prompt    cited_answer(question, chunks) the answer template from Module 6
The server never calls an LLM and holds no Azure key: the client's model writes the answer.

Scoping: the server only exposes the documents it is allowed to.
  stdio:  MCP_ALLOWED_SOURCES=travel_policy,security_policy   (default: all)
  HTTP:   each bearer token carries scopes such as docs:travel_policy

Run:  python retrieval_mcp_server.py           # stdio (a client starts it)
      python retrieval_mcp_server.py --http    # http://127.0.0.1:8000/mcp with token checks
Needs rag_tool.py and common.py from the earlier labs.
"""
import os
import sys

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from rag_tool import DOCUMENTS, get_vector_db          # the existing retrieval tool

ALL_SOURCES = sorted({d.metadata["source"] for d in DOCUMENTS})
HTTP = "--http" in sys.argv


# ---------- authentication + scoping ----------
class StaticTokens:
    """Demo token check. In production: an OAuth server / identity provider issues the tokens."""
    TOKENS = {
        "analyst-token": ["docs:read", "docs:travel_policy", "docs:security_policy", "docs:incident_runbook"],
        "travel-desk-token": ["docs:read", "docs:travel_policy"],
    }

    async def verify_token(self, token: str) -> AccessToken | None:
        scopes = self.TOKENS.get(token)
        return AccessToken(token=token, client_id=token, scopes=scopes) if scopes else None


def allowed_sources():
    """Which documents this caller may see."""
    if HTTP:
        token = get_access_token()
        scopes = token.scopes if token else []
        return [s for s in ALL_SOURCES if f"docs:{s}" in scopes]
    env = os.getenv("MCP_ALLOWED_SOURCES")
    return [s for s in ALL_SOURCES if not env or s in env.split(",")]


if HTTP:
    mcp = FastMCP("company-docs", log_level="WARNING", token_verifier=StaticTokens(),
                  auth=AuthSettings(issuer_url="https://auth.example.com",          # who issues the tokens
                                    resource_server_url="http://127.0.0.1:8000/mcp",
                                    required_scopes=["docs:read"]))                 # no docs:read -> 401/403
else:
    mcp = FastMCP("company-docs", log_level="WARNING")

get_vector_db()                         # warm-up: load the model and index once, at start-up


# ---------- tool: an action with arguments ----------
class Chunk(BaseModel):
    chunk_id: str
    source: str
    text: str
    distance: float


@mcp.tool()
def search_documents(query: str, k: int = 3) -> list[Chunk]:
    """Search company documents (security policy, travel and expense policy, incident runbook).
    Returns the most relevant text chunks with ids, to cite like [travel_policy#1].

    Args:
        query: A clear, self-contained question.
        k: How many chunks to return (1-5).
    """
    sources = allowed_sources()
    hits = get_vector_db().similarity_search_with_score(query, k=10)   # search, then keep allowed ones
    chunks = [Chunk(chunk_id=d.metadata["chunk_id"], source=d.metadata["source"],
                    text=d.page_content, distance=round(float(s), 3))
              for d, s in hits if d.metadata["source"] in sources]
    return chunks[:max(1, min(k, 5))]


# ---------- resources: read-only data, addressed by URI ----------
@mcp.resource("docs://index")
def document_index() -> str:
    """The documents this caller may read."""
    return "\n".join(allowed_sources())


@mcp.resource("docs://{source}")
def read_document(source: str) -> str:
    """The full text of one document."""
    if source not in allowed_sources():
        raise ValueError(f"document '{source}' is not available to this caller")
    return "\n".join(d.page_content for d in DOCUMENTS if d.metadata["source"] == source)


# ---------- prompt: a reusable template the client fills in ----------
@mcp.prompt()
def cited_answer(question: str, chunks: str) -> str:
    """Answer a question only from retrieved chunks, citing their ids."""
    return ("Answer using only the context below. After every fact, cite the chunk id in square "
            "brackets, e.g. [travel_policy#1]. If the context does not contain the answer, reply: "
            f"I could not find this in the documents.\n\nContext:\n{chunks}\n\nQuestion: {question}")


if __name__ == "__main__":
    mcp.run(transport="streamable-http" if HTTP else "stdio")
