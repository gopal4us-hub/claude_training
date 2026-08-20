from modules.ai_workflow import ask_question


def test_empty_question_is_blocked_without_calling_llm(sample_df):
    result = ask_question(sample_df, "   ", role="Viewer")
    assert result["blocked"]
    assert result["block_reason"] == "empty_question"


def test_sensitive_employee_id_request_is_blocked(sample_df):
    result = ask_question(sample_df, "What is the salary of employee E1002?", role="Admin")
    assert result["blocked"]
    assert result["block_reason"] == "sensitive_request"


def test_sensitive_named_individual_request_is_blocked(sample_df):
    result = ask_question(sample_df, "What is John Doe's monthly income?", role="Admin")
    assert result["blocked"]
    assert result["block_reason"] == "sensitive_request"


def test_off_topic_question_is_blocked(sample_df):
    result = ask_question(sample_df, "What's the weather like today?", role="Viewer")
    assert result["blocked"]
    assert result["block_reason"] == "off_topic"


def test_valid_question_without_api_key_returns_unavailable_message(sample_df, monkeypatch):
    import modules.ai_workflow as ai_workflow

    monkeypatch.setattr(ai_workflow, "has_llm_access", lambda: False)
    result = ask_question(sample_df, "Which department has the highest attrition rate?", role="Viewer")
    assert not result["blocked"]
    assert "unavailable" in result["answer"].lower()


def test_valid_question_builds_grounded_context(sample_df, monkeypatch):
    import modules.ai_workflow as ai_workflow

    monkeypatch.setattr(ai_workflow, "has_llm_access", lambda: True)
    monkeypatch.setattr(ai_workflow, "_call_llm", lambda system_prompt, user_prompt: "Sales has the highest attrition.")

    result = ask_question(sample_df, "Which department has the highest attrition rate?", role="Viewer")
    assert not result["blocked"]
    assert result["answer"] == "Sales has the highest attrition."
    assert "attrition_by_department" in result["context"]
