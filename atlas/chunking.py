from atlas.tools.chroma_retriever import (
    extract_policy_id,
    extract_policy_category
)
def chunk_text(text, chunk_size=50, overlap=0):

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0:
        raise ValueError("overlap must be a non-negative integer.")

    if overlap >= chunk_size:
        raise ValueError("overlap must be less than chunk_size.")

    chunks = []
    words = text.split()

    step = chunk_size - overlap

    for i in range(0, len(words), step):

        chunk = words[i:i + chunk_size]

        chunk_string = " ".join(chunk)

        chunks.append(chunk_string)

        if i + chunk_size >= len(words):
            break

    return chunks

def build_policy_chunks(policy, chunk_size=50, overlap=0):

    # Extract policy ID
    policy_id = extract_policy_id(policy)
    # Extract policy category
    category = extract_policy_category(policy)

    # Call chunk_text() to generate chunks
    chunks = chunk_text(policy, chunk_size=chunk_size, overlap=overlap)

    results = []

    # Iterate through chunks using enumerate()
    for i, chunk in enumerate(chunks):
        # Generate unique chunk ID
        chunk_id = f"{policy_id}_{i}"

        # Create a dictionary containing:
        # chunk_id, policy_id, category, source, chunk_index, document
        chunk_dict = {
            "chunk_id": chunk_id,
            "policy_id": policy_id,
            "category": category,
            "source": "healthcare_policies.txt",
            "chunk_index": i,
            "document": chunk
        }

        # Append dictionary to results
        results.append(chunk_dict)
    return results