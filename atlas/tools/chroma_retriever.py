from pathlib import Path

import chromadb

from atlas.embeddings import generate_embedding
from atlas.tools.semantic_retriever import load_policies

BASE_DIR = Path(__file__).resolve().parents[2]

CHROMA_PATH = BASE_DIR / "database" / "chroma"

COLLECTION_NAME = "healthcare_policies"

def get_collection():
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}}
    )

    return collection

def extract_policy_id(policy):

    # Validate the policy header
    first_line = validate_policy_header(policy)

    # Extract the policy ID
    policy_id = first_line.split(":", 1)[0].split()[1]

    return policy_id

def extract_policy_category(policy):

    # Validate the policy header
    first_line = validate_policy_header(policy)

    # Extract the category
    category = first_line.split(":", 1)[1].strip()

    # Convert to lowercase
    category = category.lower()

    # Replace spaces with underscores
    category = category.replace(" ", "_")

    return category

def ingest_policies(collection, policies):

    ingested_count = 0

    for policy in policies:

        # Extract policy ID
        policy_id = extract_policy_id(policy)

        # Extract policy category
        category = extract_policy_category(policy)

        # Generate document embedding
        embedding = generate_embedding(
            policy,
            task="search_document"
        )
        # Prepare metadata dictionary
        metadata = {
            "policy_id": policy_id,
            "category": category,
            "source": "healthcare_policies.txt"
        }
        # Upsert into ChromaDB
        collection.upsert(
            ids=[policy_id],
            documents=[policy],
            embeddings=[embedding],
            metadatas=[metadata]
        )

        # Increment ingested_count
        ingested_count += 1
    return ingested_count

def search_policies(question, collection, top_k=2, where=None):

    # Validate top_k
    if top_k <= 0:
        raise ValueError("top_k must be a positive integer")
    # Return an empty list if the collection is empty
    record_count = collection.count()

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

    # Iterate through IDs, documents, metadata and distances
    for policy_id, document, metadata, distance in zip(
        chroma_results['ids'][0],
        chroma_results['documents'][0],
        chroma_results['metadatas'][0],
        chroma_results['distances'][0]
    ):
        # Calculate similarity
        similarity = 1 - distance

        # Create a result dictionary
        result = {
            "policy_id": policy_id,
            "document": document,
            "category": metadata["category"],
            "source": metadata["source"],
            "distance": distance,
            "similarity": similarity
        }

        # Append dictionary to results
        results.append(result)

    return results

def validate_policy_header(policy):

    # Validate that policy is not empty or whitespace
    if not policy or not policy.strip():
        raise ValueError("Policy is empty or whitespace")

    # Extract the first line
    first_line = policy.splitlines()[0]

    # Validate that the header contains a colon
    if ":" not in first_line:
        raise ValueError("Policy header is missing a colon")

    # Split the header into left and right parts
    left_part, right_part = first_line.split(":", 1)

    # Split the left part into individual words
    parts = left_part.split()

    # Validate POLICY keyword and policy ID
    if len(parts) != 2 or parts[0] != "POLICY":
        raise ValueError("Invalid policy header")

    # Validate that the category is not empty
    if not right_part.strip():
        raise ValueError("Policy category is empty")

    return first_line