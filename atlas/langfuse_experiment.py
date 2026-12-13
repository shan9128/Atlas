import argparse

from langfuse import Evaluation

from atlas.observability import (
    get_langfuse_client,
    flush_traces
)

from atlas.rag import ask_policy_semantic

from atlas.langfuse_evaluators import (
    score_exact_match,
    score_decision,
    score_citation,
    score_abstention,
    score_business_rule
)

DATASET_NAME = "atlas-rag-evaluation-v1"

def create_task(model):

    def atlas_task(*, item, **kwargs):

        question = item.input["question"]

        answer = ask_policy_semantic(
            question,
            model=model
        )

        print(f"\nModel: {model}")
        print(f"Question: {question}")
        print(f"Answer: {answer}")

        return answer

    return atlas_task

def atlas_evaluator(
    *,
    input,
    output,
    expected_output,
    metadata=None,
    **kwargs
):

    scores = {
        "exact_match": score_exact_match(
            output,
            expected_output["answer"]
        ),

        "decision_accuracy": score_decision(
            output,
            expected_output["decision"]
        ),

        "citation_hit": score_citation(
            output,
            expected_output["policy_id"]
        ),

        "abstention": score_abstention(
            output,
            expected_output["decision"]
        ),

        "business_rule_match": score_business_rule(
            output,
            expected_output["policy_id"]
        )
    }

    evaluations = []

    for name, value in scores.items():

        if value is not None:

            evaluations.append(
                Evaluation(
                    name=name,
                    value=value,
                    data_type="NUMERIC"
                )
            )

    print("Scores:", scores)

    return evaluations

def run_experiment(model):

    client = get_langfuse_client()

    if not client.auth_check():
        raise RuntimeError(
            "Langfuse authentication failed"
        )

    dataset = client.get_dataset(DATASET_NAME)

    print("Dataset:", DATASET_NAME)
    print("Total items:", len(dataset.items))
    print("Model:", model)

    try:

        result = dataset.run_experiment(
            name="atlas-rag-model-comparison",
            run_name=model,
            description="Atlas semantic RAG evaluation",
            task=create_task(model),
            evaluators=[atlas_evaluator],
            max_concurrency=1,
            metadata={
                "model": model,
                "retrieval": "semantic-parent",
                "dataset_version": "1.0"
            }
        )

        return result

    finally:
        flush_traces()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--model",
        required=True,
        choices=[
            "gemma3:12b",
            "qwen3:8b"
        ]
    )

    args = parser.parse_args()

    result = run_experiment(args.model)

    if hasattr(result, "format"):
        print(result.format())
    else:
        print(result)