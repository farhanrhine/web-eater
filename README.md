# Web Eater 👻

A specialized web search agent powered by LangGraph and LangChain that consumes fresh internet data and delivers accurate, current information.

## Features

- **Real-time Web Search**: Uses Tavily API to fetch current information from the web
- **LangGraph ReAct Agent**: Intelligent routing between thinking (chat_node), acting (tool_node), and control flow
- **LLM-Powered**: Runs on Groq's Qwen3-32B model for fast reasoning
- **Streamlit UI**: Simple, clean chat interface for user interaction
- **Conversation Memory**: Maintains conversation history per thread with checkpointing

## Project Structure

```
web-eater/
├── web_eater.py       # Core agent logic (LangGraph + LangChain)
├── app.py             # Streamlit chat UI
├── main.py            # Entry point
├── requirements.txt   # Python dependencies
├── pyproject.toml     # Project config
├── runtime.txt        # Python runtime version
└── .env               # Environment variables (add API keys here)
```

## Setup

### 1. Install Dependencies

```bash
uv add langchain==1.1.0 langchain-community==0.4.1 langchain-groq==1.1.0 langgraph==1.0.4 python-dotenv==1.2.1 streamlit==1.50.0 tavily-python==0.7.17
```

Or use existing requirements:
```bash
uv sync
```

### 2. Set Environment Variables

Create a `.env` file in the project root:
```
GROQ_API_KEY=your_groq_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

Get your keys from:
- [Groq Console](https://console.groq.com)
- [Tavily API](https://tavily.com)

## Usage

### Run the Streamlit App

```bash
streamlit run app.py
```

Then open your browser to `http://localhost:8501`

### Use Programmatically

```python
from web_eater import get_agent_response

response = get_agent_response("What's the current price of Bitcoin?")
print(response)
```

## Architecture & Workflow

### ReAct Loop (Reasoning + Acting)

Web Eater implements a **ReAct (Reasoning + Acting)** agent pattern using LangGraph:

![ReAct Workflow](workflow.png)

```
┌─────────────────────────────────────────────────────────────┐
│                      USER INPUT                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
         ┌───────────────────────────────────┐
         │      CHAT NODE (LLM Reasoning)    │
         │  - Analyzes user query            │
         │  - Decides if tools are needed    │
         │  - May request tool_calls         │
         └────────────┬──────────────────────┘
                      │
                      ▼
         ┌─────────────────────────────────┐
         │   ROUTER (Control Flow)         │
         │   Tool calls requested?         │
         └─┬───────────────────────────┬──┘
           │                           │
        YES│                           │NO
           │                           │
           ▼                           ▼
┌─────────────────────────┐  ┌──────────────────┐
│  TOOL NODE (Execution)  │  │  END - Return    │
│  - current_datetime()   │  │  Final Answer    │
│  - search_web()         │  └──────────────────┘
│  - Collect results      │
└──────────┬──────────────┘
           │
           ▼
      (Results returned as ToolMessages)
           │
           ▼
    ┌──────────────────┐
    │  CHAT NODE AGAIN │
    │  (Process results)
    └────────┬─────────┘
             │
      Loop back to ROUTER
```

### Components Breakdown

**1. MessagesState (Shared State)**
- Stores conversation history
- All nodes read from and write to this state
- Uses `operator.add` to append messages (ReAct pattern)

**2. Chat Node (🧠 Thinking)**
- Receives: Current conversation state
- Logic: Analyzes messages, decides next action
- Returns: LLM response (may include tool_calls)
- Purpose: Intelligent decision-making
- **Context Window Optimization**: Maintains the system message + keeps only the last 4 messages to manage token limits and prevent context bloat

**3. Tool Node (🔧 Acting)**
- Receives: Last message (contains tool_calls)
- Logic: Executes each requested tool
- Returns: ToolMessages with results
- Purpose: Execute web search & fetch current time

**4. Router (🚦 Control Flow)**
- Receives: Chat node output
- Logic: Checks if tool_calls exist
- Routes to: Tool Node OR END
- Purpose: Deterministic workflow control

**5. Tools**
- `current_datetime()`: Returns UTC timestamp
- `search_web(query)`: Calls Tavily API for web search

### Message Flow Example

```
User: "What's Bitcoin's current price?"
  ↓
Chat Node: "I need to search the web for current info"
  ↓ (tool_call: search_web("Bitcoin current price"))
Tool Node: Executes search_web, gets results
  ↓ (ToolMessage with search results)
Chat Node: Analyzes results, generates answer
  ↓
Router: No more tools needed → END
  ↓
Response: "According to search results, Bitcoin is..."
```

## How It Works

1. **User Input** → Streamlit captures the question
2. **Chat Node** → LLM reasons about whether web search is needed
3. **Router** → Decides if tools (web_search, current_datetime) are required
4. **Tool Node** → Executes tools and returns results
5. **Chat Node** → LLM processes tool results and generates final answer
6. **Response** → Displayed in Streamlit UI

## Key Components

- **web_eater.py**: Core agent with state management, tools, and graph execution
- **app.py**: Universal Streamlit chat interface with session memory
- **current_datetime()**: Tool that returns UTC time
- **search_web()**: Tool that searches the web via Tavily API

## Dependencies

- `langchain`: LLM framework
- `langchain-groq`: Groq integration
- `langgraph`: Graph-based agent orchestration
- `tavily-python`: Web search API
- `streamlit`: Web UI framework
- `python-dotenv`: Environment variable management

## Deployment

### Streamlit Cloud (Easiest)

1. **Push to GitHub**
   - Create a GitHub repo and push your code
   - Ensure `.env` is in `.gitignore` (don't commit secrets!)

2. **Deploy on Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Click "New app" and select your GitHub repo
   - Set the main file to `app.py`
   - Click "Deploy"

3. **Add Secrets**
   - Go to app settings (gear icon)
   - Click "Secrets" in the sidebar
   - Add your API keys:
     ```
     GROQ_API_KEY = "your_groq_api_key_here"
     TAVILY_API_KEY = "your_tavily_api_key_here"
     ```
   - The app will automatically reload with secrets

**Important Notes:**
- `requirements.txt` and `runtime.txt` are automatically detected by Streamlit Cloud
- Python 3.12 is supported on Streamlit Cloud
- Streamlit Cloud has a 1GB memory limit, which is sufficient for this agent

### Docker / Other Platforms

See standard deployment guides for Streamlit apps.

## License

MIT
