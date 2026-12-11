"""Module 5: chunk documents, embed them, index in FAISS, and query.

Install inside the active virtual environment:
pip install -U langchain-core langchain-community langchain-text-splitters langchain-huggingface langchain-openai sentence-transformers faiss-cpu python-dotenv
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from common import get_llm


# 1. Sample documents
docs = [
    Document(
        page_content=(
            "Report any security incident to the SOC within 1 hour "
            "using the #sec-incident channel or extension 4400. "
            "Passwords must be at least 14 characters and MFA is mandatory."
        ),
        metadata={"source": "security_policy"},
    ),
    Document(
        page_content=(
            "Hotel stays are capped at 180 USD per night, or 260 USD "
            "in high-cost cities such as London, Singapore and Tokyo. "
            "Submit expense claims within 30 days of the trip."
        ),
        metadata={"source": "travel_policy"},
    ),
    Document(
        page_content=(
            "If logs show ERR-5003 (database connection pool exhausted), "
            "restart the tracking-api pods one at a time. "
            "For ERR-4012, enable the cached-tracking fallback flag."
        ),
        metadata={"source": "incident_runbook"},
    ),
]

print("Original documents:", len(docs))


# 2. Split documents into chunks
splitter = RecursiveCharacterTextSplitter(
    chunk_size=120,
    chunk_overlap=20,
)
chunks = splitter.split_documents(docs)

print("Created chunks:", len(chunks))

for number, chunk in enumerate(chunks, start=1):
    print(f"\nChunk {number}")
    print("Source:", chunk.metadata["source"])
    print("Text:", chunk.page_content)


# 3. Create open-source embeddings
# The model downloads the first time it runs.
embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)

print("\nEmbedding model loaded.")


# 4. Create FAISS vector index
db = FAISS.from_documents(chunks, embeddings)
db.save_local("faiss_index")

print("\nFAISS index saved.")
print("Vectors:", db.index.ntotal)
print("Vector dimensions:", db.index.d)


# 5. Load the saved FAISS index
# Only load an index you created and trust.
db = FAISS.load_local(
    "faiss_index",
    embeddings,
    allow_dangerous_deserialization=True,
)
print("\nFAISS index loaded.")


# 6. Retrieve relevant chunks
query = "What is the hotel limit in Tokyo?"
results = db.similarity_search_with_score(query, k=2)

print("\nQuestion:", query)
print("\nRetrieved chunks:")

for doc, score in results:
    print(f"\nDistance: {score:.4f}")
    print("Source:", doc.metadata["source"])
    print("Text:", doc.page_content)


# 7. Ask Azure AI Foundry using retrieved context
# Reuse the retrieved chunks; do not perform a second search.
context = "\n\n".join(doc.page_content for doc, score in results)

prompt = f"""
Answer using only the context below.
If the answer is not present, say you could not find it in the documents.

Context:
{context}

Question:
{query}
"""

llm = get_llm()
answer = llm.invoke(prompt)

print("\n========== FINAL ANSWER ==========")
print(answer.content)
