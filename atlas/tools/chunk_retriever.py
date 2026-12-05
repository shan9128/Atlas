import chromadb

from atlas.tools.chroma_retriever import CHROMA_PATH
from atlas.tools.semantic_retriever import load_policies
from atlas.chunking import build_policy_chunks
from atlas.embeddings import generate_embedding


COLLECTION_NAME = "healthcare_policy_chunks"


def get_chunk_collection():

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}}
    )

    return collection

def ingest_policy_chunks(
    collection,
    policies,
    chunk_size=50,
    overlap=0
):

    ingested_count = 0

    # Iterate through policies
    for policy in policies:
        # Call build_policy_chunks()
        policy_chunks = build_policy_chunks(
            policy=policy,
            chunk_size=chunk_size,
            overlap=overlap
        )

        # Iterate through individual chunks
        for chunk in policy_chunks:
            # Generate embedding for the document
            embedding = generate_embedding(chunk["document"], task="search_document")
            # Prepare metadata
            metadata = {
                "chunk_id": chunk["chunk_id"],
                "policy_id": chunk["policy_id"],
                "category": chunk["category"],
                "source": chunk["source"],
                "chunk_index": chunk["chunk_index"]
            }
            # Upsert into ChromaDB
            collection.upsert(
                ids=[chunk["chunk_id"]],
                embeddings=[embedding],
                metadatas=[metadata],
                documents=[chunk["document"]]
            )
            # Increment ingested_count
            ingested_count += 1
    return ingested_count

def search_chunks(question, collection, top_k=3, where=None):

    # Validate that top_k is greater than zero
    if top_k <= 0:
        raise ValueError("top_k must be a positive integer")
    # Get collection record count
    record_count = collection.count()
    # Return an empty list if collection is empty
    if record_count == 0:
        return []

    # Generate query embedding
    query_embedding = generate_embedding(
        question,
        task="search_query"
    )
    # Query ChromaDB
    chroma_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, record_count),
        where=where,
        include=["documents", "metadatas", "distances"]
    )
    results = []

    # Iterate through query results using zip()
    for chunk_id, document, metadata, distance in zip(
        chroma_results["ids"][0],
        chroma_results["documents"][0],
        chroma_results["metadatas"][0],
        chroma_results["distances"][0]
    ):
        # Calculate similarity
        similarity = 1 - distance

        # Create result dictionary
        result = {
            "chunk_id": chunk_id,
            "policy_id": metadata["policy_id"],
            "category": metadata["category"],
            "source": metadata["source"],
            "chunk_index": metadata["chunk_index"],
            "document": document,
            "distance": distance,
            "similarity": similarity
        }

        # Append dictionary to results
        results.append(result)
    return results

def retrieve_parent_policies(chunks, parent_collection):

    seen = set()

    parents = []

    for chunk in chunks:

        policy_id = chunk["policy_id"]

        if policy_id in seen:
            continue

        seen.add(policy_id)

        result = parent_collection.get(
            ids=[policy_id],
            include=["documents", "metadatas"]
        )

        if not result["ids"]:
            continue

        metadata = result["metadatas"][0]

        parent = {
            "policy_id": policy_id,
            "document": result["documents"][0],
            "category": metadata["category"],
            "source": metadata["source"]
        }

        parents.append(parent)

    return parents