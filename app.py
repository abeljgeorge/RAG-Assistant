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


def show_workflow(trace):
    """Show how one answer was made: the steps answer_query ran, with timings and results."""
    if not trace:
        return
    steps = {t["step"]: t for t in trace}
    total = sum(t["seconds"] for t in trace)
    with st.expander(f"How this answer was found ({total:.1f}s)"):
        if "embed" in steps:
            e = steps["embed"]
            st.markdown(f"**1. Embed the question**: `{e['model']}`, {e['dimensions']} numbers, {e['seconds']}s")
        if "retrieve" in steps:
            r = steps["retrieve"]
            st.markdown(
                f"**2. Search the index**: the {r['top_k']} closest of {r['index_size']} chunks, {r['seconds']}s "
                "(lower distance = closer match)"
            )
            for n, hit in enumerate(r["hits"], 1):
                st.markdown(f"{n}. *{hit['source']}*, distance {hit['distance']}")
                st.text(hit["text"])
        if "generate" in steps:
            g = steps["generate"]
            note = " (fallback: the main model's daily quota is used up)" if g["fallback"] else ""
            st.markdown(f"**3. Write the answer from those chunks**: `{g['model']}`{note}, {g['seconds']}s")


if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        show_workflow(message.get("trace"))

if prompt := st.chat_input("Ask a question about BAKA's policies"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        trace = []
        with st.spinner("Searching the policies..."):
            try:
                answer, _, _ = answer_query(collection, prompt, trace=trace)
            except Exception as e:
                logging.exception("answer_query failed")
                if is_daily_quota_error(e):
                    answer = "The assistant has reached its daily question limit. Please try again tomorrow."
                else:
                    answer = "Sorry, something went wrong while answering. Please try again in a moment."
        st.markdown(answer)
        show_workflow(trace)
    st.session_state.messages.append({"role": "assistant", "content": answer, "trace": trace})
