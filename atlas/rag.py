
import ollama

from atlas.tools.policy_retriever import search_multiple_policies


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

def generate_rag_answer(prompt):

    response = ollama.chat(
        model="llama3.2",
        messages=[
            {"role": "user", "content": prompt}
        ],
        options={
            "temperature": 0
        }
    )

    return response["message"]["content"]