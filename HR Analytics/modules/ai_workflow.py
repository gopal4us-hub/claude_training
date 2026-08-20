"""AI/LLM layer: a small LangGraph workflow that grounds Claude's answers in
precomputed analytics rather than letting it invent numbers.

Graph: guardrail_input -> (blocked -> log) | (build_context -> generate_answer -> log)

The guardrail node rejects empty/off-topic questions and requests for
individual-identifiable data *before* any LLM call is made, so those cases
work deterministically even without an API key configured.
"""
import re
from typing import Any, Optional, TypedDict

import pandas as pd
from langgraph.graph import END, StateGraph

from config import LLM_MODEL, has_llm_access
from modules import governance
from modules.analytics import (
    ATTRITION_COL_CANDIDATES,
    DEPARTMENT_COL_CANDIDATES,
    attrition_by_dimension,
    attrition_drivers,
    compute_kpis,
    first_present_column,
)

HR_KEYWORDS = (
    "attrition", "turnover", "leave", "left", "quit", "resign", "churn",
    "department", "salary", "income", "pay", "compensation", "tenure",
    "years", "satisfaction", "morale", "overtime", "performance", "training",
    "promotion", "headcount", "employee", "hr", "workforce", "recommend",
    "gender", "age", "balance", "hello", "hi", "help",
)

SENSITIVE_PATTERNS = (
    re.compile(r"\bE\d{3,}\b"),                       # employee-ID-like token
    re.compile(r"\b[A-Z][a-z]+\s[A-Z][a-z]+'s\b"),     # "John Doe's ..."
    re.compile(r"\bssn\b|social security", re.IGNORECASE),
    re.compile(r"\baadhaar\b|passport|bank account", re.IGNORECASE),
    re.compile(r"\bhome address\b|\bphone number\b|\bpersonal (email|contact)\b", re.IGNORECASE),
    re.compile(r"\bspecific employee\b|\bnamed employee\b|\bwho is\b", re.IGNORECASE),
)

NO_INFO_MESSAGE = (
    "I don't have enough information in the current dataset to answer that. "
    "Try asking about attrition, departments, tenure, satisfaction, or compensation trends."
)
SENSITIVE_BLOCK_MESSAGE = (
    "I can't share information about a specific, identifiable employee. "
    "I can only answer with aggregated, anonymized HR analytics. "
    "Try asking about attrition rate by department, average tenure, or satisfaction trends instead."
)
NO_LLM_MESSAGE = (
    "The AI chatbot is unavailable because no ANTHROPIC_API_KEY is configured. "
    "Set it in your .env file to enable natural-language questions."
)

SYSTEM_PROMPT = """You are an HR analytics assistant embedded in a dashboard.
You must answer ONLY using the JSON context provided below -- it contains
precomputed, aggregated statistics from the company's real HR dataset.
Rules:
- Never invent numbers. If the context does not contain the answer, say so plainly.
- Never speculate about or refer to any single identifiable employee.
- Keep answers concise (2-4 sentences) and cite the specific figures you used.
- All data is already aggregated/anonymized; do not ask for or expose row-level identifiers.
"""


class ChatState(TypedDict, total=False):
    question: str
    role: str
    dataframe: Any
    blocked: bool
    block_reason: str
    context: dict
    answer: str


def _is_off_topic(question: str) -> bool:
    lowered = question.lower()
    return not any(keyword in lowered for keyword in HR_KEYWORDS)


def _is_sensitive_request(question: str) -> bool:
    return any(pattern.search(question) for pattern in SENSITIVE_PATTERNS)


def guardrail_node(state: ChatState) -> ChatState:
    question = (state.get("question") or "").strip()
    if not question:
        return {**state, "blocked": True, "block_reason": "empty_question", "answer": "Please enter a question about the HR data."}
    if _is_sensitive_request(question):
        return {**state, "blocked": True, "block_reason": "sensitive_request", "answer": SENSITIVE_BLOCK_MESSAGE}
    if _is_off_topic(question):
        return {**state, "blocked": True, "block_reason": "off_topic", "answer": NO_INFO_MESSAGE}
    return {**state, "blocked": False, "block_reason": ""}


def build_context_node(state: ChatState) -> ChatState:
    df: pd.DataFrame = state["dataframe"]
    question = state["question"].lower()
    context: dict[str, Any] = {"kpis": compute_kpis(df)}

    dept_col = first_present_column(df, DEPARTMENT_COL_CANDIDATES)
    if dept_col and any(k in question for k in ("department", "team", "org")):
        context["attrition_by_department"] = attrition_by_dimension(df, dept_col).to_dict(orient="records")

    if any(k in question for k in ("why", "driver", "cause", "reason", "attrition", "turnover", "leave")):
        context["attrition_drivers"] = attrition_drivers(df)

    for keyword, column in (("gender", "Gender"), ("overtime", "OverTime"), ("marital", "MaritalStatus")):
        if keyword in question and column in df.columns:
            context[f"attrition_by_{column.lower()}"] = attrition_by_dimension(df, column).to_dict(orient="records")

    return {**state, "context": context}


def _call_llm(system_prompt: str, user_prompt: str) -> str:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import HumanMessage, SystemMessage

    model = ChatAnthropic(model=LLM_MODEL, temperature=0)
    response = model.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
    return response.content if isinstance(response.content, str) else str(response.content)


def generate_answer_node(state: ChatState) -> ChatState:
    if not has_llm_access():
        return {**state, "answer": NO_LLM_MESSAGE}

    import json

    user_prompt = f"Context (JSON):\n{json.dumps(state['context'], default=str)}\n\nQuestion: {state['question']}"
    try:
        answer = _call_llm(SYSTEM_PROMPT, user_prompt)
    except Exception as exc:  # network/API errors -- never crash the app
        answer = f"The AI service returned an error and could not answer this question ({exc})."
    return {**state, "answer": answer}


def log_node(state: ChatState) -> ChatState:
    detail = f"question_len={len(state.get('question', ''))} blocked={state.get('blocked', False)} reason={state.get('block_reason', '')}"
    governance.audit_log("chat_question", state.get("role", "Viewer"), detail)
    return state


def _route_after_guardrail(state: ChatState) -> str:
    return "blocked" if state.get("blocked") else "allowed"


def _build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("guardrail", guardrail_node)
    graph.add_node("build_context", build_context_node)
    graph.add_node("generate_answer", generate_answer_node)
    graph.add_node("log", log_node)

    graph.set_entry_point("guardrail")
    graph.add_conditional_edges("guardrail", _route_after_guardrail, {"blocked": "log", "allowed": "build_context"})
    graph.add_edge("build_context", "generate_answer")
    graph.add_edge("generate_answer", "log")
    graph.add_edge("log", END)
    return graph.compile()


_CHAT_GRAPH = _build_graph()


def ask_question(df: pd.DataFrame, question: str, role: str = "Viewer") -> dict:
    """Run a user question through the guardrail -> grounding -> LLM workflow."""
    result = _CHAT_GRAPH.invoke({"question": question, "role": role, "dataframe": df})
    return {
        "answer": result.get("answer", ""),
        "blocked": result.get("blocked", False),
        "block_reason": result.get("block_reason", ""),
        "context": result.get("context", {}),
    }


def generate_recommendations(df: pd.DataFrame, role: str = "HR Manager") -> str:
    """Produce grounded, actionable HR recommendations from computed analytics."""
    if not has_llm_access():
        return NO_LLM_MESSAGE

    import json

    context = {"kpis": compute_kpis(df), "attrition_drivers": attrition_drivers(df)}
    prompt = (
        "Using ONLY the JSON context below, write 3-5 concise, actionable HR "
        "recommendations to reduce attrition and improve satisfaction. Reference "
        "specific figures from the context.\n\nContext (JSON):\n"
        f"{json.dumps(context, default=str)}"
    )
    try:
        recommendations = _call_llm(SYSTEM_PROMPT, prompt)
    except Exception as exc:
        recommendations = f"The AI service returned an error and could not generate recommendations ({exc})."
    governance.audit_log("recommendations_generated", role, f"context_keys={list(context.keys())}")
    return recommendations
