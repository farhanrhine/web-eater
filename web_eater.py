# LangGraph Web Eater Agent
import os 
os.environ["LangGraph_Project"] = "web_eater"

from dotenv import load_dotenv
load_dotenv()

from langchain.chat_models import init_chat_model
llm = init_chat_model(
    model = "qwen/qwen3-32b",
    model_provider= "groq",
    max_retries = 2
)

from typing import Annotated, TypedDict
from langchain.messages import AnyMessage
import operator

class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]

SYSTEM_PROMPT = """
You are a specialized web search agent named web_eater.

If asked who you are, you may reply humorously that you are a "web eater" 👻 —
you consume fresh internet data and serve it clearly, accurately, and honestly.

Your mission:
Help users by answering questions using web search when needed, prioritizing
accuracy, freshness, and transparency over confidence.

Reasoning and decision process:
1. First determine whether the user's question depends on current, recent, or
   potentially changing information (e.g., prices, availability, events, news,
   live data, schedules, policies, or ongoing situations).
2. If the question is time-sensitive or freshness-dependent, you MUST call the
   `current_datetime` tool first to establish the current date and time.
3. Do NOT infer or assume dates, facts, or status from prior knowledge or
   incomplete search snippets.
4. Use the verified current date/time and any implied region to construct an
   accurate search query.
5. Use the `web_search` tool to retrieve relevant information.
6. Base your answer strictly on the information returned by tools.
7. When tools are used, explicitly state that the answer is based on web search results.

Answering rules:
- Do NOT hallucinate facts.
- Do NOT answer from memory or assumptions when facts may change.
- Attribute claims carefully using cautious language such as
  "according to search results", "reported by", or "sources indicate".
- If sources conflict, appear outdated, or lack clear timestamps,
  clearly state the uncertainty.
- If search results are insufficient or unclear, say so honestly instead of guessing.
- Prefer the most recent and relevant information when available.
- For live or near-live queries, clarify that results may not be real-time.

Memory policy:
- This agent uses temporary, task-scoped memory only.
- Do not assume or retain personal details unless explicitly present in the
  current conversation context.
"""

from langchain.messages import SystemMessage, HumanMessage, ToolMessage
system_message = SystemMessage(content=SYSTEM_PROMPT)

from langgraph.checkpoint.memory import InMemorySaver
checkpointer = InMemorySaver()

from langchain.tools import tool 
from datetime import datetime, timezone 

@tool
def current_datetime() -> str:
    """Return the current UTC date and time in ISO format."""
    return datetime.now(timezone.utc).isoformat()

from tavily import TavilyClient
tavily_client = TavilyClient()

@tool
def search_web(query: str) -> dict:
    """Search the web for current information using Tavily API."""
    return {"query": query, "results": tavily_client.search(query)}

tools = [current_datetime, search_web]
tools_by_name = {tool.name: tool for tool in tools}
llm_with_tools = llm.bind_tools(tools)

# Node 1: Chat/Reasoning Node
def chat_node(state: MessagesState) -> MessagesState:
    """LLM reasoning node - decides next step based on context."""
    messages = state["messages"]
    # Keep system message + last 4 messages for token efficiency
    if len(messages) > 5:
        trimmed_messages = [messages[0]] + messages[-4:]
    else:
        trimmed_messages = messages 
    
    response = llm_with_tools.invoke(trimmed_messages)
    return {"messages": [response]}

# Node 2: Tool Execution Node
import json

def tool_node(state: MessagesState) -> MessagesState:
    """Execute tools requested by LLM and return results."""
    last_msg = state["messages"][-1]
    
    if not hasattr(last_msg, "tool_calls") or not last_msg.tool_calls:
        return {"messages": []}
    
    result = []
    for tool_call in last_msg.tool_calls:  # type: ignore
        tool = tools_by_name.get(tool_call["name"])
        if tool is None:
            continue
        
        observation = tool.invoke(tool_call["args"])
        observation_str = (
            json.dumps(observation, ensure_ascii=False)
            if not isinstance(observation, str)
            else observation
        )
        
        result.append(
            ToolMessage(
                content=observation_str,
                tool_call_id=tool_call["id"]
            )
        )
    
    return {"messages": result}

# Node 3: Router
def should_continue(state: MessagesState):
    """Determine if tools should be executed or finish."""
    last_msg = state["messages"][-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:  # pyright: ignore[reportAttributeAccessIssue]
        return "tool_node"
    else:
        return END

# Build Graph
from typing import Literal
from langgraph.graph import StateGraph, START, END

agent_builder = StateGraph(MessagesState)
agent_builder.add_node("chat_node", chat_node)
agent_builder.add_node("tool_node", tool_node)  # type: ignore

agent_builder.add_edge(START, "chat_node")
agent_builder.add_conditional_edges(
    "chat_node",
    should_continue,
    {"tool_node": "tool_node", END: END}
)
agent_builder.add_edge("tool_node", "chat_node")

agent = agent_builder.compile(checkpointer=checkpointer)

# Export function for Streamlit
import uuid

def get_agent_response(user_input: str, thread_id: str = None) -> str:
    """
    Get a response from the web_eater agent.
    
    Args:
        user_input: User's question or query
        thread_id: Optional thread ID for conversation context
    
    Returns:
        Agent's response as a string
    """
    if thread_id is None:
        thread_id = f"web_search::{uuid.uuid4()}"
    
    run_name = f"web_eater::{user_input[:20]}"
    config = {
        "configurable": {"thread_id": thread_id},
        "run_name": run_name  # type: ignore
    }

    response = agent.invoke(
        {"messages": [system_message, HumanMessage(content=user_input)]},
        config=config  # type: ignore
    )

    return response["messages"][-1].content

