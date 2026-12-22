"""Chat UI for the maintenance copilot. Run with: streamlit run app.py"""
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.types import Command

from agent import build_graph, text_of
from tools import query

st.set_page_config(page_title="Line 1 Maintenance Copilot", layout="wide")
st.title("Line 1 maintenance copilot")
st.caption("Answers from live machine data and the maintenance manuals. Work orders need your approval.")

if "app" not in st.session_state:
    st.session_state.app = build_graph()
    st.session_state.thread = str(uuid.uuid4())   # one conversation = one thread
    st.session_state.chat = []                    # (role, text, tools used) shown on screen
    st.session_state.pending = None               # draft work order waiting for approval

config = {"configurable": {"thread_id": st.session_state.thread}}


def tools_used(messages):
    """Names of the tools called since the technician's last message."""
    names = []
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            break
        if isinstance(m, ToolMessage):
            names.append(m.name)
    return list(reversed(names))


def run(payload):
    with st.spinner("Checking the machines..."):
        result = st.session_state.app.invoke(payload, config)
    if "__interrupt__" in result:
        st.session_state.pending = result["__interrupt__"][0].value
    else:
        st.session_state.pending = None
        st.session_state.chat.append(
            ("assistant", text_of(result["messages"][-1]), tools_used(result["messages"])))


# Sidebar: the latest work orders, so you can see approved ones appear
with st.sidebar:
    st.subheader("Recent work orders")
    for wo_id, machine, issue, priority, status, by in query(
            "SELECT id, machine, issue, priority, status, created_by FROM work_orders "
            "ORDER BY created_at DESC LIMIT 6"):
        st.markdown(f"**WO-{wo_id}** {machine} [{priority}, {status}]  \n{issue}  \n_by {by}_")

for role, text, tools in st.session_state.chat:
    with st.chat_message(role):
        st.markdown(text)
        if tools:
            st.caption("Checked: " + ", ".join(tools))

wo = st.session_state.pending
if wo:
    with st.container(border=True):
        st.markdown(f"**Draft work order for {wo['machine']}** ({wo['priority']} priority)")
        st.markdown(f"**Issue:** {wo['issue']}  \n**Action:** {wo['recommended_action']}")
        approve, reject = st.columns(2)
        if approve.button("Approve", type="primary", use_container_width=True):
            run(Command(resume={"approved": True}))
            st.rerun()
        if reject.button("Reject", use_container_width=True):
            run(Command(resume={"approved": False}))
            st.rerun()

if question := st.chat_input("Ask about a machine, e.g. why did cnc2 stop?", disabled=wo is not None):
    st.session_state.chat.append(("user", question, []))
    run({"messages": [("user", question)]})
    st.rerun()
