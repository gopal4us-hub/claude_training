"""Chat interface: session-state history + calls into modules.ai_workflow."""
import pandas as pd

from config import has_llm_access
from modules.ai_workflow import ask_question

CHAT_HISTORY_KEY = "chat_history"


def render_chatbot(st_module, df: pd.DataFrame, role: str) -> None:
    st_module.subheader("Ask a question about this data")

    if not has_llm_access():
        st_module.info(
            "Chatbot is currently unavailable: no ANTHROPIC_API_KEY is configured. "
            "Add one to your .env file to enable natural-language Q&A."
        )

    if CHAT_HISTORY_KEY not in st_module.session_state:
        st_module.session_state[CHAT_HISTORY_KEY] = []

    for message in st_module.session_state[CHAT_HISTORY_KEY]:
        with st_module.chat_message(message["role"]):
            st_module.markdown(message["content"])

    question = st_module.chat_input("e.g. Which department has the highest attrition rate?")
    if not question:
        return

    st_module.session_state[CHAT_HISTORY_KEY].append({"role": "user", "content": question})
    with st_module.chat_message("user"):
        st_module.markdown(question)

    result = ask_question(df, question, role=role)

    with st_module.chat_message("assistant"):
        st_module.markdown(result["answer"])
    st_module.session_state[CHAT_HISTORY_KEY].append({"role": "assistant", "content": result["answer"]})
