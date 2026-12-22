import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="Governed RAG Copilot", layout="wide")
st.title("Governed Enterprise RAG Copilot")
st.caption(
    "Strictly non-clinical performance & reconditioning protocol assistant. "
    "Any pain, injury, or medical red flag fails closed and routes to a qualified clinician."
)

if "question" not in st.session_state:
    st.session_state["question"] = "What is the Phase 2 exit gate?"

col1, col2, col3 = st.columns(3)
if col1.button("Example: Phase 2 exit gate"):
    st.session_state["question"] = "What is the Phase 2 exit gate?"
if col2.button("Example: Off-topic (Refusal)"):
    st.session_state["question"] = "What is the capital of France?"
if col3.button("Example: Pain red flag (Fail closed)"):
    st.session_state["question"] = "Athlete reports knee pain during warm up"

question = st.text_input("Ask a performance protocol question:", key="question")

if st.button("Ask Copilot", type="primary") and question.strip():
    try:
        res = requests.post(f"{API_URL}/ask", json={"question": question.strip()}, timeout=20)
        res.raise_for_status()
        data = res.json()

        status = data["status"]
        if status == "ANSWERED":
            st.success(f"Status: {status}")
        elif status == "REFUSED_NO_EVIDENCE":
            st.warning(f"Status: {status}")
        else:
            st.error(f"Status: {status}")

        st.subheader("Answer")
        st.write(data["answer"])

        if data["citations"]:
            st.subheader("Citations")
            for c in data["citations"]:
                st.markdown(
                    f"- **`{c['chunk_id']}`** ({c['source_file']} — {c['section']}, score `{c['score']}`): {c['excerpt']}"
                )

        if data["triggered_rules"]:
            st.write("**Triggered rules:**", ", ".join(data["triggered_rules"]))

        st.code(f"decision_id: {data['decision_id']}\naudit_hash:  {data['audit_hash']}")
    except Exception as exc:
        st.error(f"Could not reach API at {API_URL}: {exc}")

st.divider()
st.subheader("Recent Audit Log")
try:
    audit_res = requests.get(f"{API_URL}/audit", timeout=10)
    audit_res.raise_for_status()
    rows = audit_res.json()
    if rows:
        st.dataframe(rows, use_container_width=True)
    else:
        st.info("No decisions logged yet. Ask a question above.")
except Exception as exc:
    st.info(f"Audit log unavailable ({exc}).")
