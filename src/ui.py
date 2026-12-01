import streamlit as st
import requests
import time
import os
import base64
import hashlib

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="HR Policy Assistant",
    layout="centered"
)

# Background Image
image = base64.b64encode(open("assets/office.jpg", "rb").read()).decode()

st.markdown(f"""
<style>
.stApp {{
    background-image:
        linear-gradient(rgba(245,245,245,0.35),
                        rgba(245,245,245,0.35)),
        url("data:image/jpeg;base64,{image}");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}}

.block-container {{
    background: rgba(255,255,255,0.94);
    border-radius: 16px;
    padding: 2rem;
    margin-top: 2rem;
    max-width: 900px;
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

h1, h2, h3 {{
    color: #243B53;
}}
</style>
""", unsafe_allow_html=True)

# Header
st.title("HR Policy Assistant")
st.caption("Your intelligent workplace policy assistant")

# Wait until the FastAPI backend is ready
with st.spinner("Initializing AI models... Please wait."):
    while True:
        try:
            response = requests.get(API_URL, timeout=2)
            if response.status_code == 200:
                break
        except requests.RequestException:
            pass

        time.sleep(2)

# Session state
st.session_state.setdefault("question", "")
st.session_state.setdefault("answer", "")
st.session_state.setdefault("uploaded", "")
st.session_state.setdefault("file_hash", "")
st.session_state.setdefault("status", "Upload a document")

# Document and Status
left, right = st.columns([2, 1])

with right:
    with st.container(border=True):
        st.subheader("Status")
        status = st.empty()
        status.info(st.session_state.status)

with left:
    with st.container(border=True):
        st.subheader("Policy Document")

        pdf = st.file_uploader("Upload PDF", type="pdf")

        if pdf is not None:
            file_hash = hashlib.sha256(pdf.getvalue()).hexdigest()

            # Automatically process new documents
            if file_hash != st.session_state.file_hash:

                st.session_state.uploaded = ""
                st.session_state.question = ""
                st.session_state.answer = ""

                status.info("Processing document...")

                with st.spinner("Processing document..."):
                    try:
                        response = requests.post(
                            f"{API_URL}/ingest",
                            files={"file": (pdf.name, pdf.getvalue())},
                            timeout=180
                        )

                        response.raise_for_status()

                        st.session_state.uploaded = pdf.name
                        st.session_state.file_hash = file_hash
                        st.session_state.status = "Document ready"

                        status.success("Document ready")

                    except requests.RequestException:
                        st.session_state.status = "Upload failed"
                        status.error("Upload failed")

            if st.session_state.uploaded:
                st.success(st.session_state.uploaded)

        else:
            st.session_state.uploaded = ""
            st.session_state.file_hash = ""
            st.session_state.question = ""
            st.session_state.answer = ""
            st.session_state.status = "Upload a document"
            status.info(st.session_state.status)

# Streaming effect
def stream_answer(answer):
    for word in answer.split(" "):
        yield word + " "
        time.sleep(0.025)

# Search bar
query = st.chat_input(
    "Ask a question about HR policies...",
    disabled=not st.session_state.uploaded
)

if query:
    st.session_state.question = query
    st.session_state.answer = ""

# Display question only when asked
if st.session_state.question:
    with st.container(border=True):
        st.subheader("Your Question")
        st.write(st.session_state.question)

    with st.container(border=True):
        st.subheader("Answer")

        if query:
            status.info("Searching HR policies...")

            try:
                response = requests.post(
                    f"{API_URL}/retrieve",
                    params={"user_query": query},
                    timeout=180
                )

                response.raise_for_status()

                answer = response.json()
                st.write_stream(stream_answer(answer))

                st.session_state.answer = answer
                st.session_state.status = "Answer generated"
                status.success(st.session_state.status)

            except requests.RequestException:
                st.session_state.status = "Retrieval failed"
                status.error("Retrieval failed")

        else:
            st.markdown(st.session_state.answer)