import streamlit as st
import httpx
import os


# 1. Application configuration

st.set_page_config(
    page_title="Atlas AI",
    page_icon="🧠",
    layout="wide"
)


API_URL = os.getenv(
    "ATLAS_API_URL",
    "http://127.0.0.1:8002"
)


# 2. Backend communication

def ask_atlas(question: str, token: str):

    response = httpx.post(
        f"{API_URL}/agent",
        json={"question": question},
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=180.0
    )

    return (
        response.status_code,
        response.json(),
        response.headers.get("X-Request-ID")
    )


# 3. Sidebar configuration

with st.sidebar:

    st.header("Atlas Configuration")

    role = st.selectbox(
        "Demo user role",
        [
            "Claims Analyst",
            "Member Analyst",
            "Administrator"
        ]
    )

    token = st.text_input(
        "Access token",
        type="password"
    )

    st.caption(
        "The role selector is for demonstration only. "
        "Actual permissions are determined by the backend token."
    )

    st.divider()

    st.subheader("Backend status")

    try:

        health = httpx.get(
            f"{API_URL}/health",
            timeout=5.0
        )

        if (
            health.status_code == 200
            and health.json().get("status") == "healthy"
        ):
            st.success("API connected")

        else:
            st.error("API unavailable")

    except (httpx.HTTPError, ValueError):

        st.error("Unable to connect to Atlas API")

    st.caption(f"Backend: {API_URL}")

    st.divider()

    st.info(
        "Local demonstration using synthetic data. "
        "Do not enter real patient information."
    )


# 4. Main application header

st.title("🧠 Atlas AI")

st.subheader("Healthcare Intelligence Assistant")

st.caption(
    "Secure claims investigation, member lookup, "
    "policy retrieval and AI assistance."
)


# 5. Example questions

examples = {
    "Custom question": "",
    "Claim amount": (
        "What is the claim amount for claim 10001?"
    ),
    "Member status": (
        "Is member M1001 active?"
    ),
    "Emergency MRI policy": (
        "Does emergency MRI require prior authorization?"
    ),
    "General question": (
        "What is 2 + 2?"
    )
}


selected_example = st.selectbox(
    "Choose an example",
    list(examples.keys())
)


# 6. User input

question = st.text_area(
    "Ask Atlas",
    value=examples[selected_example],
    height=120,
    max_chars=2000,
    key=f"question_{selected_example}"
)


# 7. Execute request

if st.button(
    "Ask Atlas",
    type="primary"
):

    if not token.strip():

        st.warning("Enter an access token.")

    elif not question.strip():

        st.warning("Enter a question.")

    else:

        try:

            with st.spinner("Atlas is processing your request..."):

                status, result, request_id = ask_atlas(
                    question=question,
                    token=token
                )

            st.divider()

            st.subheader("Atlas Response")

            # 8. Display answer

            if result.get("success") is True:

                st.success(
                    result.get("answer", "")
                )

            else:

                st.error(
                    result.get("error")
                    or "Request could not be completed."
                )

            # 9. Execution metrics

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "HTTP Status",
                status
            )

            col2.metric(
                "Strategy",
                result.get("strategy", "Unknown")
            )

            col3.metric(
                "Model",
                result.get("model") or "Not used"
            )

            latency = result.get(
                "elapsed_seconds", 0.0
            )

            col4.metric(
                "Latency",
                f"{latency:.3f}s"
            )

            # 10. Source citations

            sources = result.get("sources", [])

            if sources:

                st.subheader("Policy Sources")

                for source in sources:

                    st.text(source)

            # 11. Technical metadata

            with st.expander("Technical details"):

                st.write(
                    "Request ID:",
                    request_id
                )

                st.json(result)

        except httpx.TimeoutException:

            st.error(
                "Atlas request timed out."
            )

        except httpx.RequestError:

            st.error(
                "Unable to connect to Atlas API."
            )

        except ValueError:

            st.error(
                "Atlas returned an invalid response."
            )