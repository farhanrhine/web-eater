"""
Universal Streamlit Chat UI
Reusable Streamlit interface for any LangGraph agent
"""

import streamlit as st
import uuid
from typing import Callable, Optional

def create_chat_app(
    agent_func: Callable,
    title: str = "Chat Agent",
    icon: str = "🤖",
    description: str = "Ask me anything!",
    about: str = "This is a chat agent.",
    spinner_text: str = "Processing...",
    session_key: str = "default"
):
    """
    Create a universal Streamlit chat interface for any agent.
    
    Args:
        agent_func: Function that takes (user_input, thread_id) and returns response
        title: Page title
        icon: Page icon
        description: Header description
        about: Sidebar about text
        spinner_text: Text shown while processing
        session_key: Key for session state separation (for multiple agents)
    """
    
    # Page config
    st.set_page_config(
        page_title=title,
        page_icon=icon,
        layout="wide"
    )

    # Title
    st.title(f"{icon} {title}")
    st.markdown(description)

    # Initialize session state
    if f"thread_id_{session_key}" not in st.session_state:
        st.session_state[f"thread_id_{session_key}"] = f"chat::{uuid.uuid4()}"

    if f"messages_{session_key}" not in st.session_state:
        st.session_state[f"messages_{session_key}"] = []

    # Display chat history
    st.subheader("Conversation")
    chat_container = st.container()

    with chat_container:
        for message in st.session_state[f"messages_{session_key}"]:
            if message["role"] == "user":
                st.chat_message("user").write(message["content"])
            else:
                st.chat_message("assistant").write(message["content"])

    # Chat input
    user_input = st.chat_input("Type your message here...")

    if user_input:
        # Add user message to history
        st.session_state[f"messages_{session_key}"].append({"role": "user", "content": user_input})
        st.chat_message("user").write(user_input)
        
        # Get response from agent
        with st.spinner(spinner_text):
            response = agent_func(user_input, st.session_state[f"thread_id_{session_key}"])
        
        # Add assistant message to history
        st.session_state[f"messages_{session_key}"].append({"role": "assistant", "content": response})
        st.chat_message("assistant").write(response)

    # Sidebar
    st.sidebar.markdown("---")
    st.sidebar.markdown("### About")
    st.sidebar.info(about)

    if st.sidebar.button("🔄 New Conversation"):
        st.session_state[f"thread_id_{session_key}"] = f"chat::{uuid.uuid4()}"
        st.session_state[f"messages_{session_key}"] = []
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Thread ID: `{st.session_state[f'thread_id_{session_key}']}`")


# Main - Example usage
if __name__ == "__main__":
    from web_eater import get_agent_response
    
    create_chat_app(
        agent_func=get_agent_response,
        title="Web Eater Agent",
        icon="👻",
        description="Ask me anything! I'll search the web for fresh, accurate information.",
        about="Web Eater is a specialized web search agent that consumes fresh internet data and serves it clearly, accurately, and honestly.",
        spinner_text="🔍 Searching the web..."
    )
