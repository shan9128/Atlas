import re

from rank_bm25 import BM25Okapi


def tokenize(text):

    # Reuse your existing tokenizer

    return re.findall(
        r"[a-z0-9]+(?:-[a-z0-9]+)*",
        text.lower()
    )


def build_bm25_index(collection):
    # Retrieve documents and metadata from ChromaDB
    chunk_data = collection.get(
        include=["documents", "metadatas"]
    )
    # Handle empty collection
    if not chunk_data["ids"]:
        return None, chunk_data
    
    tokenized_chunks = []

    for doc in chunk_data["documents"]:
        tokenized_doc = tokenize(doc)
        tokenized_chunks.append(tokenized_doc)

    bm25_index = BM25Okapi(tokenized_chunks)
    return bm25_index, chunk_data

def search_bm25(question, bm25_index, chunk_data, top_k=3):

    if top_k <= 0:
        raise ValueError("top_k must be a positive integer")
    if bm25_index is None:
        return []
    query_tokens = tokenize(question)

    if not query_tokens:
        return []
    
    scores = bm25_index.get_scores(query_tokens)
    results = []

    for chunk_id, document, metadata, score in zip(
        chunk_data["ids"],
        chunk_data["documents"],
        chunk_data["metadatas"],
        scores
        ):
        if score <= 0:
            continue

        result = {
            "chunk_id": chunk_id,
            "policy_id": metadata["policy_id"],
            "document": document,
            "category": metadata["category"],
            "source": metadata["source"],
            "chunk_index": metadata["chunk_index"],
            "bm25_score": float(score)
        }

        results.append(result)

    # Sort results by bm25_score in descending order
    results.sort(key=lambda x: x["bm25_score"], reverse=True)
    return results[:top_k]