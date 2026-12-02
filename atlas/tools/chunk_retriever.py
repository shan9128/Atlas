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