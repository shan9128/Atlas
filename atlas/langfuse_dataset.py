import json

from pathlib import Path
from atlas.observability import get_langfuse_client


BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "data" / "langfuse_evaluation.json"
)

DATASET_NAME = "atlas-rag-evaluation-v1"


def load_evaluation_dataset():

    return json.loads(DATASET_PATH.read_text())


def upload_dataset():

    client = get_langfuse_client()

    if not client.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    items = load_evaluation_dataset()

    client.create_dataset(
        name=DATASET_NAME,
        description="Atlas healthcare RAG evaluation dataset",
        metadata={
            "version": "1.0",
            "application": "Atlas",
            "data_type": "synthetic"
        }
    )

    for item in items:

        client.create_dataset_item(
            dataset_name=DATASET_NAME,

            id=f"atlas-v1-{item['id']}",

            input={
                "question": item["question"]
            },

            expected_output={
                "answer": item["expected_answer"],
                "policy_id": item["expected_policy"],
                "decision": item["expected_decision"]
            },

            metadata={
                "test_id": item["id"],
                "category": item["category"]
            }
        )

        print("Uploaded:", item["id"])

    print("Dataset:", DATASET_NAME)
    print("Processed items:", len(items))


if __name__ == "__main__":
    upload_dataset()