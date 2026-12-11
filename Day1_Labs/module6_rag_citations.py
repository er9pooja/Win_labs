"""Module 6: an end-to-end RAG chain with citations over the sample documents.

retrieve -> assemble context -> generate -> cite

Install inside the active virtual environment:
pip install -U langchain-core langchain-community langchain-text-splitters langchain-huggingface langchain-openai sentence-transformers faiss-cpu python-dotenv
"""

import re

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from common import get_llm


# 1. Sample documents (same as Module 5)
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


# 2. Chunk, embed and index (as in Module 5)
splitter = RecursiveCharacterTextSplitter(chunk_size=120, chunk_overlap=20)
chunks = splitter.split_documents(docs)

# Give each chunk an id so answers can cite it, e.g. travel_policy#1
counts = {}
for chunk in chunks:
    source = chunk.metadata["source"]
    counts[source] = counts.get(source, 0) + 1
    chunk.metadata["chunk_id"] = f"{source}#{counts[source]}"

embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)
db = FAISS.from_documents(chunks, embeddings)
print("Indexed chunks:", db.index.ntotal)


# 3. Retrieve: keep only chunks close enough to the question
MAX_DISTANCE = 1.2          # L2 distance; lower = stricter. Tune it on your own questions
MAX_CONTEXT_CHARS = 1500    # token-budget basics: ~4 characters per token


def retrieve(question, k=3):
    results = db.similarity_search_with_score(question, k=k)
    return [doc for doc, distance in results if distance <= MAX_DISTANCE]


# 4. Assemble: number each chunk so the model can cite [1], [2], ...
def build_context(sources):
    parts, used = [], 0
    for number, doc in enumerate(sources, start=1):
        block = f"[{number}] ({doc.metadata['chunk_id']}) {doc.page_content}"
        if used + len(block) > MAX_CONTEXT_CHARS:
            break               # stop before the context gets too long
        parts.append(block)
        used += len(block)
    return "\n\n".join(parts)


# 5. Generate: the prompt forces grounded, cited answers
prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You answer questions using only the numbered context below.\n"
     "After every fact, cite its source number in square brackets, e.g. [1].\n"
     "If the context does not contain the answer, reply exactly: "
     "I could not find this in the documents.\n\n"
     "Context:\n{context}"),
    ("human", "{question}"),
])

chain = prompt | get_llm() | StrOutputParser()


# 6. The full RAG function: retrieve -> assemble -> generate -> cite
def ask(question):
    sources = retrieve(question)

    # No good match: answer gracefully without calling the model
    if not sources:
        return "I could not find this in the documents.", []

    answer = chain.invoke({"context": build_context(sources), "question": question})

    # Keep only the sources the answer actually cited
    cited_numbers = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})
    cited = [sources[n - 1] for n in cited_numbers if 0 < n <= len(sources)]
    return answer, cited


# 7. Try it: two answerable questions and one that is not in the documents
questions = [
    "What is the hotel limit in Tokyo?",
    "What should I do if I see ERR-5003, and how fast must incidents be reported?",
    "What is the company's parental leave policy?",
]

for question in questions:
    answer, cited = ask(question)
    print("\n" + "=" * 60)
    print("Question:", question)
    print("\nAnswer:", answer)
    print("\nSources:")
    if not cited:
        print("  (none)")
    for doc in cited:
        print(f"  - {doc.metadata['chunk_id']}: {doc.page_content}")
