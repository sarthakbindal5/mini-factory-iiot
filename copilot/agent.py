"""The copilot: a LangGraph agent that loops between Claude and the tools."""
import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tools import TOOLS

load_dotenv()   # reads ANTHROPIC_API_KEY from the .env file in the project root

MODEL = os.getenv("COPILOT_MODEL", "claude-haiku-5-5")

SYSTEM_PROMPT = """You are a maintenance copilot for Line 1, a line of CNC milling machines (cnc1, cnc2, cnc3, ...).
You help technicians diagnose problems and plan fixes.

Rules:
- Always check live data with tools before diagnosing. Never guess a machine's state.
- For a temperature question, or when no alarm explains a problem, call get_temperature_trend.
- Before recommending a fix, call search_manuals, and check search_past_work_orders for similar fixes.
- Name the manual you used, e.g. (spindle_jam.md).
- Only call create_work_order when the technician asks for one or agrees to one.
- Never say a work order was saved unless the tool returned a WO number.
- Be brief: what is happening, likely cause, next steps. Use C for temperature and rpm for speed."""


def build_graph(llm=None, checkpointer=None):
    llm = (llm or ChatAnthropic(model=MODEL, max_tokens=1024)).bind_tools(TOOLS)

    def call_model(state: MessagesState):
        reply = llm.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"])
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)   # tool calls -> tools, else end
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def text_of(message):
    """Claude can return a list of content blocks; keep only the text."""
    if isinstance(message.content, str):
        return message.content
    return "".join(b.get("text", "") for b in message.content if isinstance(b, dict))


if __name__ == "__main__":
    # Terminal chat for testing before the web app
    from langgraph.types import Command

    app = build_graph()
    config = {"configurable": {"thread_id": "cli"}}
    print("Maintenance copilot. Type 'quit' to exit.")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"quit", "exit"}:
            break
        result = app.invoke({"messages": [("user", question)]}, config)
        while "__interrupt__" in result:                  # agent wants to file a work order
            wo = result["__interrupt__"][0].value
            print(f"\nDraft work order: {wo['machine']} [{wo['priority']}] {wo['issue']}\n  Action: {wo['recommended_action']}")
            ok = input("Approve? (y/n): ").strip().lower() == "y"
            result = app.invoke(Command(resume={"approved": ok}), config)
        print("\nCopilot:", text_of(result["messages"][-1]))
