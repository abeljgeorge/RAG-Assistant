# Must run before anything imports sqlite3 (ChromaDB does). Linux hosts such as
# Streamlit Community Cloud ship an SQLite too old for ChromaDB; pysqlite3-binary
# bundles a newer one. It has no Windows build, so locally the system sqlite3 is used.
try:
    __import__("pysqlite3")
    import sys

    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

import logging
import os

import streamlit as st

from rag_system import answer_query, get_client, is_daily_quota_error, load_collection

st.set_page_config(page_title="BAKA Policy Assistant", page_icon="💬")


def resolve_api_key():
    """Use GEMINI_API_KEY from the environment (.env locally), else from Streamlit secrets."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        try:
            key = st.secrets["GEMINI_API_KEY"]
        except Exception:  # no secrets file, or the key isn't in it
            key = None
    if key:
        os.environ["GEMINI_API_KEY"] = key
    return key


@st.cache_resource(show_spinner="Loading the document index...")
def load_resources():
    """Open the pre-built ChromaDB index and the Gemini client once per server process.

    Never ingests from Google Drive: the index must already exist in ./chroma_db.
    """
    collection = load_collection()
    get_client()
    return collection


st.title("BAKA Policy Assistant")
st.caption("Ask about BAKA's terms & conditions, refunds & cancellations, or privacy policy.")

if not resolve_api_key():
    st.error("GEMINI_API_KEY is not set. Add it to .env locally, or to the app's Secrets on Streamlit Cloud.")
    st.stop()

try:
    collection = load_resources()
except Exception:
    logging.exception("Failed to load the index")
    st.error("Couldn't open the document index. Build it locally with `python rag_system.py` and commit the chroma_db folder.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask a question about BAKA's policies"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching the policies..."):
            try:
                answer, _, _ = answer_query(collection, prompt)
            except Exception as e:
                logging.exception("answer_query failed")
                if is_daily_quota_error(e):
                    answer = "The assistant has reached its daily question limit. Please try again tomorrow."
                else:
                    answer = "Sorry, something went wrong while answering. Please try again in a moment."
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
