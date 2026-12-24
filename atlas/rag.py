
import re
import ollama

from atlas.tools.policy_retriever import search_multiple_policies
from atlas.tools.chunk_retriever import (
    get_chunk_collection,
    search_chunks,
    retrieve_parent_policies
)
from atlas.tools.chroma_retriever import get_collection
from atlas.observability import observe_operation
from atlas.model_cascade import run_policy_cascade

def ask_policy(question):
    policies = search_multiple_policies(question)

    if not policies:
        return "I could not find a relevant policy."

    policy = "\n\n".join(policies)

    
    prompt = f"""
            You are a healthcare payer policy assistant.

            RULES:
            1. Answer using ONLY the policies provided below.
            2. Review EVERY retrieved policy before answering.
            3. If multiple policies are relevant, explain each one.
            4. Do not invent information.
            5. If a policy does not provide an answer, say so.
            6. Include the policy ID for each answer.

            RETRIEVED POLICIES:
            {policy}

            USER QUESTION:
            {question}

            ANSWER:
            """


    response = ollama.chat(
        model="llama3.2",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response["message"]["content"]

def ask_policy_separately(question):
    policies = search_multiple_policies(question)

    if not policies:
        return "I could not find a relevant policy."

    answers = []

    for policy in policies:
        prompt = f"""
Answer the user's question using ONLY this policy.

State what the policy explicitly says.
Do not invent rules or relationships.
If the policy answers only part of the question,
answer only that part.

POLICY:
{policy}

QUESTION:
{question}
"""

        response = ollama.chat(
            model="llama3.2",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        
        answers.append(
            f"AI ANSWER:\n{response['message']['content']}\n\n"
            f"SOURCE POLICY:\n{policy}"
        )


    return "\n\n".join(answers)

def build_context(chunks):
    context_parts = []
    for chunk in chunks:
        policy_id = chunk["policy_id"]
        chunk_id = chunk["chunk_id"]
        source = chunk["source"]
        document = chunk["document"]

        # Format the evidence using an f-string
        formatted_evidence = f"Policy ID: {policy_id}\nChunk ID: {chunk_id}\nSource: {source}\nDocument: {document}\n"

        # Append formatted evidence to context_parts
        context_parts.append(formatted_evidence)
    # Join all context parts
    context = "\n".join(context_parts)

    # Return context
    return context


# def build_rag_prompt(question, context):

#     prompt = f"""
# You are a healthcare payer policy assistant.

# RULES:
# 1. Answer using ONLY the provided context.
# 2. Review all retrieved evidence before answering.
# 3. If multiple policies are relevant, explain each one.
# 4. Do not invent information.
# 5. Ignore irrelevant evidence.
# 6. If evidence is insufficient, state that clearly.
# 7. Cite the relevant policy IDs and chunk IDs.
# 8. Keep the answer concise.
# 9. For yes/no questions, begin with Yes or No based on
#    what the question explicitly asks.
# 10. Ensure the explanation is consistent with the
#     Yes or No answer.
# 11. Do not confuse policy IDs with chunk IDs.
# 12. Before answering, check that the answer does not
#     contradict the retrieved evidence.
# 13. If evidence is insufficient, do not guess Yes or No.

# RETRIEVED CONTEXT:
# {context}

# USER QUESTION:
# {question}

# ANSWER:
# """
#     return prompt

def build_rag_prompt(question, context):

    prompt = f"""
Answer the question using only the retrieved evidence.

For yes/no questions, ensure the answer matches
what the question asks.

EXAMPLES:

Evidence: A referral is not required for a service.
Question: Is a referral required for the service?
Answer: No. A referral is not required.

Evidence: Active coverage is required for a service.
Question: Is active coverage required for the service?
Answer: Yes. Active coverage is required.

END OF EXAMPLES.

Use the examples only to understand the answer format.
Do not use them as policy evidence.

RETRIEVED EVIDENCE:
{context}

QUESTION:
{question}

Provide a concise answer with the relevant policy ID
and chunk ID. If evidence is insufficient, say so.

ANSWER:
"""
    return prompt

def generate_rag_answer(prompt, model="llama3.2"):

    chat_args = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "options": {
            "temperature": 0
        }
    }

    if model.startswith("qwen3"):
        chat_args["think"] = False

    with observe_operation(
        name="llm-generation",
        as_type="generation",
        model=model,
        input=chat_args["messages"],
        model_parameters=chat_args["options"]
    ) as generation:

        response = ollama.chat(**chat_args)

        answer = response["message"]["content"]

        if generation is not None:

            input_tokens = response.get(
                "prompt_eval_count", 0
            ) or 0

            output_tokens = response.get(
                "eval_count", 0
            ) or 0

            generation.update(
                output=answer,
                usage_details={
                    "input": input_tokens,
                    "output": output_tokens,
                    "total": input_tokens + output_tokens
                }
            )

        return answer

def build_parent_context(parents):

    context_parts = []

    for parent in parents:

        formatted_evidence = (
            f"Policy ID: {parent['policy_id']}\n"
            f"Source: {parent['source']}\n"
            f"Document: {parent['document']}"
        )

        context_parts.append(formatted_evidence)

    return "\n\n".join(context_parts)

def ask_policy_semantic(
    question,
    model="gemma3:12b",
    top_k=3,
    use_cascade=False,
    return_details=False
):

    with observe_operation(
        name="atlas-semantic-rag",
        input=question,
        metadata={"model": model, "top_k": top_k}
    ) as root:

        collection = get_chunk_collection()
        parent_collection = get_collection()

        # Step 1: Chunk retrieval
        with observe_operation(
            name="chunk-retrieval",
            input=question
        ) as retrieval:

            chunks = search_chunks(
                question,
                collection,
                top_k=top_k
            )

            if retrieval is not None:
                retrieval.update(output=chunks)

        # Step 2: Parent policy retrieval
        with observe_operation(
            name="parent-policy-retrieval",
            input=[c["policy_id"] for c in chunks]
        ) as parent_span:

            parents = retrieve_parent_policies(
                chunks,
                parent_collection
            )

            if parent_span is not None:
                parent_span.update(output=parents)

        if not parents:
            answer = "Insufficient policy evidence."

            if root is not None:
                root.update(output=answer)

            if return_details:
                return {
                    "success": False,
                    "answer": answer,
                    "model": None,
                    "sources": [],
                    "escalated": False,
                    "total_attempts": 0
                }

            return answer

        # Step 3: Context construction
        with observe_operation(
            name="context-builder"
        ) as context_span:

            context = build_parent_context(parents)

            prompt = build_rag_prompt(
                question,
                context
            )

            prompt = prompt.replace(
                "and chunk ID", ""
            )

            if context_span is not None:
                context_span.update(output=prompt)

        success = False
        accepted_model = None
        escalated = False
        total_attempts = 0
        sources = []
        # Step 4: Answer generation
        if use_cascade:

            allowed_policy_ids = [
                parent["policy_id"] for parent in parents
            ]

            cascade_result = run_policy_cascade(
                prompt=prompt,
                allowed_policy_ids=allowed_policy_ids
            )

            answer = cascade_result.answer
            success = cascade_result.success
            accepted_model = cascade_result.model
            escalated = cascade_result.escalated
            total_attempts = cascade_result.total_attempts

            if success:
                cited_ids = re.findall(
                    r"\b[A-Z]+-\d{3}\b",
                    answer
                )

                sources = list(dict.fromkeys(
                    policy_id
                    for policy_id in cited_ids
                    if policy_id in allowed_policy_ids
                ))
            print("Accepted model:", cascade_result.model)
            print("Escalated:", cascade_result.escalated)
            print("Total attempts:", cascade_result.total_attempts)
            print(
                "Cascade latency:",
                round(cascade_result.elapsed_seconds, 2)
            )

        else:

            answer = generate_rag_answer(
                prompt,
                model=model
            )
            accepted_model = model
            total_attempts = 1
        if root is not None:
            root.update(output=answer)

        if return_details:
            return {
                "success": success,
                "answer": answer,
                "model": accepted_model,
                "sources": sources,
                "escalated": escalated,
                "total_attempts": total_attempts
            }

        return answer