from atlas.tools.bm25_retriever import search_bm25
from atlas.tools.chunk_retriever import search_chunks


def reciprocal_rank_fusion(ranked_lists, k=60):
    if k <= 0:
        raise ValueError("k must be greater than zero")

    # Initialize an empty dictionary
    rrf_scores = {}

    # Loop through each retrieval system
    for ranked_list in ranked_lists:
        # Loop through each chunk using enumerate()
        for rank, chunk in enumerate(ranked_list, start=1):
            # Calculate rank contribution
            rank_contribution = 1 / (k + rank)
            # Accumulate the score using dictionary.get()
            rrf_scores[chunk] = rrf_scores.get(chunk, 0) + rank_contribution
    # Sort dictionary items by score in descending order
    sorted_results = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    # Return ranked results
    return sorted_results

def hybrid_search(
    question,
    collection,
    bm25_index,
    chunk_data,
    top_k=3,
    candidate_k=5,
    k=60
):
    if top_k <= 0 or candidate_k < top_k:
        raise ValueError("Invalid retrieval limits")
    if not question.strip():
        return []
    # Step 1: BM25 retrieval
    bm25_results = search_bm25(
        question,
        bm25_index,
        chunk_data,
        top_k=candidate_k
    )
    # Step 2: Semantic retrieval
    semantic_results = search_chunks(
        question,
        collection,
        top_k=candidate_k
    )
    # Step 3: Extract ranked chunk IDs
    bm25_ranked = [
        item["chunk_id"] for item in bm25_results
    ]
    semantic_ranked = [
        item["chunk_id"] for item in semantic_results
    ]
    # Step 4: Apply RRF
    fused_results = reciprocal_rank_fusion(
        [bm25_ranked, semantic_ranked],
        k=k
    )
    # Step 5: Restore document information
    chunk_lookup = {}
    for item in bm25_results + semantic_results:
        chunk_id = item["chunk_id"]
        chunk_lookup.setdefault(chunk_id, {}).update(item)

    results = []
    for chunk_id, score in fused_results[:top_k]:
        result = chunk_lookup[chunk_id].copy()
        result["rrf_score"] = score
        results.append(result)
    return results


def filter_relevant_chunks(results, min_similarity=0.65):
    if not 0 <= min_similarity <= 1:
        raise ValueError(
            "min_similarity must be between 0 and 1"
        )
    filtered_results = []
    for result in results:
        bm25_score = result.get("bm25_score") or 0
        similarity = result.get("similarity") or 0
        # Retain if BM25 score is positive OR similarity >= min_similarity
        if bm25_score > 0 or similarity >= min_similarity:
            filtered_results.append(result)

    return filtered_results