import json
import sys
from pathlib import Path

from math import sqrt
import ollama


EMBED_MODEL = "nomic-embed-text"
THEORY_FILE = Path("theory.txt")
INDEX_FILE = Path("rag_index.json")


def chunk_text(text: str, chunk_size: int = 180, overlap: int = 40):
    words = text.split()
    chunks = []

    step = chunk_size - overlap

    for start in range(0, len(words), step):
        end = start + chunk_size
        chunk = " ".join(words[start:end]).strip()

        if len(chunk) > 100:
            chunks.append(chunk)

    return chunks


def embed_text(text: str):
    response = ollama.embed(
        model=EMBED_MODEL,
        input=text
    )

    return response["embeddings"][0]

def deduplicate_chunks(chunks):
    seen = set()
    unique_chunks = []

    for chunk in chunks:
        normalized = " ".join(chunk.lower().split())

        if normalized not in seen:
            seen.add(normalized)
            unique_chunks.append(chunk)

    return unique_chunks


def build_index():
    if not THEORY_FILE.exists():
        print("theory.txt not found. Run build_theory_text.py first.")
        return

    text = THEORY_FILE.read_text(encoding="utf-8")
    chunks = chunk_text(text)
    chunks = deduplicate_chunks(chunks)

    if not chunks:
        print("No useful chunks found in theory.txt.")
        return

    print(f"Found {len(chunks)} chunks.")

    index = []

    for i, chunk in enumerate(chunks, start=1):
        print(f"Embedding chunk {i}/{len(chunks)}...")

        embedding = embed_text(chunk)

        index.append({
            "id": i,
            "text": chunk,
            "embedding": embedding
        })

    INDEX_FILE.write_text(
        json.dumps(index, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Saved RAG index to {INDEX_FILE}")


def cosine_similarity(a, b):
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0

    for x, y in zip(a, b):
        dot += x * y
        norm_a += x * x
        norm_b += y * y

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (sqrt(norm_a) * sqrt(norm_b))


def retrieve_context(query: str, top_k: int = 3) -> str:
    if not INDEX_FILE.exists():
        return ""

    index = json.loads(INDEX_FILE.read_text(encoding="utf-8"))

    if not index:
        return ""

    query_embedding = embed_text(query)

    scored = []

    for item in index:
        score = cosine_similarity(query_embedding, item["embedding"])
        scored.append((score, item["text"]))

    scored.sort(reverse=True, key=lambda x: x[0])

    top_chunks = scored[:top_k]

    context_parts = []

    for score, text in top_chunks:
        context_parts.append(
            f"[similarity={score:.3f}]\n{text}"
        )

    return "\n\n---\n\n".join(context_parts)


def test_retrieval(query: str):
    context = retrieve_context(query, top_k=3)

    if not context:
        print("No context found.")
    else:
        print(context)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "build":
        build_index()

    elif len(sys.argv) >= 3 and sys.argv[1] == "test":
        query = " ".join(sys.argv[2:])
        test_retrieval(query)

    else:
        print("Usage:")
        print("  python rag.py build")
        print("  python rag.py test \"What is DPO\"")