"""Streamlit interface for the read-only SQL analyst agent."""

import os

import pandas as pd
import streamlit as st

from core.agent import ask
from core.audit import get_recent, get_stats, init_audit
from core.conversation import Conversation
from core.digest import run_digest
from core.export import result_to_csv
from core.saved import delete_saved, init_saved, list_saved, save_question


st.set_page_config(page_title="Data Analyst Agent", layout="wide")


@st.cache_resource
def _initialize_audit():
    init_audit()


_initialize_audit()


@st.cache_resource
def _initialize_saved():
    init_saved()
    if not list_saved():
        for starter in (
            "Which 5 artists have the most albums?",
            "What is the total invoice revenue for each year?",
            "Which 5 countries have the most customers?",
        ):
            save_question(starter)


_initialize_saved()

EXAMPLES = [
    "Which 5 artists have the most albums?",
    "What are the total sales by country?",
    "Which genres have the most tracks?",
    "How many customers are in each country?",
    "What was the revenue by year?",
]

if "conversation" not in st.session_state:
    st.session_state.conversation = Conversation()
if "results" not in st.session_state:
    st.session_state.results = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


def render_answer(result, index):
    if not result.get("ok"):
        message = result.get("error") or "I couldn't complete that query. Please try rephrasing it."
        lowered = message.lower()
        if "blocked" in lowered or "only select" in lowered or "read-only" in lowered:
            message = "This query was blocked because only read-only SELECT queries are allowed."
        st.error(message)
        if result.get("sql"):
            with st.expander("SQL used", key=f"sql_{index}"):
                st.code(result["sql"], language="sql")
        st.caption(f"{result.get('row_count', 0)} rows · {result.get('elapsed_ms', 0)} ms")
        return

    st.write(result.get("explanation") or "Query completed.")
    frame = pd.DataFrame(result.get("rows", []), columns=result.get("columns", []))
    st.dataframe(frame, use_container_width=True, hide_index=True, key=f"table_{index}")
    if result.get("figure") is not None:
        st.plotly_chart(result["figure"], use_container_width=True, key=f"chart_{index}")
    with st.expander("SQL used", key=f"sql_{index}"):
        st.code(result.get("sql", ""), language="sql")
    st.caption(f"{result.get('row_count', len(frame))} rows · {result.get('elapsed_ms', 0)} ms")
    if result.get("rows"):
        st.download_button(
            "Download CSV",
            data=result_to_csv(result.get("columns", []), result.get("rows", [])),
            file_name=f"results_{index}.csv",
            mime="text/csv",
            key=f"csv_{index}",
        )
    if st.button("Save question", key=f"save_{index}"):
        save_question(result.get("question", ""))
        st.success("Question saved.")
    if result.get("truncated"):
        st.warning("Only the first 500 rows are shown.")


def submit_question(question):
    question = (question or "").strip()
    if question:
        st.session_state.pending_question = question


with st.sidebar:
    st.header("How it works")
    st.caption("Queries are read-only, limited to 500 rows, and have a 5 second timeout.")
    st.subheader("Example questions")
    for index, example in enumerate(EXAMPLES):
        if st.button(example, key=f"example_{index}", use_container_width=True):
            submit_question(example)
    if st.button("New conversation", use_container_width=True):
        st.session_state.conversation.clear()
        st.session_state.results.clear()
        st.session_state.pending_question = None
        st.rerun()

ask_tab, audit_tab, saved_tab = st.tabs(["Ask", "Audit log", "Saved & digest"])

with ask_tab:
    for index, turn in enumerate(st.session_state.results):
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            render_answer(turn["result"], index)

    typed_question = st.chat_input("Ask a question about your data")
    if typed_question is not None:
        submit_question(typed_question)
    question = st.session_state.pending_question
    if question:
        st.session_state.pending_question = None
        answer_index = len(st.session_state.results)
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = ask(question, st.session_state.conversation)
            st.session_state.results.append({"question": question, "result": result})
            render_answer(result, answer_index)

with audit_tab:
    if st.button("Refresh", key="refresh_audit"):
        st.rerun()
    stats = get_stats()
    metric_columns = st.columns(4)
    for column, label, key in zip(
        metric_columns,
        ("Total", "Allowed", "Blocked", "Errors"),
        ("total", "allowed", "blocked", "errors"),
    ):
        column.metric(label, stats.get(key, 0))

    audit_rows = get_recent(100)
    audit_columns = ["timestamp", "status", "question", "sql", "reason", "row_count", "elapsed_ms"]
    audit_frame = pd.DataFrame(audit_rows).reindex(columns=audit_columns)
    if not audit_frame.empty:
        audit_frame["status"] = audit_frame["status"].fillna("").str.upper()

        def highlight_blocked(row):
            color = "background-color: #ffe1e1; color: #8b0000; font-weight: bold" if row["status"] == "BLOCKED" else ""
            return [color] * len(row)

        st.dataframe(audit_frame.style.apply(highlight_blocked, axis=1), use_container_width=True, hide_index=True)
    else:
        st.dataframe(audit_frame, use_container_width=True, hide_index=True)

with saved_tab:
    saved_questions = list_saved()
    for saved in saved_questions:
        saved_id = saved["id"]
        question_column, run_column, delete_column = st.columns([6, 1, 1])
        question_column.write(saved["question"])
        if run_column.button("Run", key=f"saved_run_{saved_id}"):
            st.session_state.pending_question = saved["question"]
            st.rerun()
        if delete_column.button("Delete", key=f"saved_delete_{saved_id}"):
            delete_saved(saved_id)
            st.rerun()

    st.caption("Scheduled daily at 09:00 (simulated)")
    if st.button("Run digest now", key="run_digest"):
        with st.spinner("Running saved questions..."):
            st.session_state.digest_path = run_digest()
    if st.session_state.get("digest_path"):
        digest_path = st.session_state.digest_path
        st.write(f"Digest: {digest_path}")
        with open(digest_path, encoding="utf-8") as digest_file:
            digest_text = digest_file.read()
        st.markdown(digest_text)
        st.download_button(
            "Download digest",
            data=digest_text.encode("utf-8"),
            file_name=os.path.basename(digest_path),
            mime="text/markdown",
            key="download_digest",
        )
