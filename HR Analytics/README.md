# HR Analytics AI Application

Analyzes employee data, surfaces attrition patterns, generates AI recommendations,
and lets users ask questions about the data via a grounded chatbot.

## Architecture

User → Frontend (Streamlit) → Data Validation → Analytics Engine (pandas) →
AI/LLM Layer (LangGraph + Claude) → Dashboard + Chatbot

## Local deployment

1. **Install dependencies** (Python 3.10+):
   ```bash
   pip install -r requirements.txt
   ```
2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # then edit .env and set ANTHROPIC_API_KEY=sk-ant-...
   ```
   The dashboard works without a key; only the AI chatbot/recommendations panel
   requires one.
3. **(Optional) regenerate the sample dataset**:
   ```bash
   python data/generate_sample_data.py
   ```
4. **Run tests**:
   ```bash
   pytest -q
   ```
5. **Start the application**:
   ```bash
   streamlit run app.py
   ```
   Streamlit will print a local URL, typically **http://localhost:8501** —
   open that in your browser.

## Using the app

- Upload a CSV/Excel HR dataset in the sidebar, or leave it empty to explore
  the bundled synthetic sample dataset.
- Choose an access role (Viewer / HR Manager / Admin) — this gates raw-table
  visibility and identifier masking per data-minimization principles.
- Use sidebar filters to slice the data; KPI cards and charts update live.
- Expand "AI-generated recommendations" for LLM-generated, data-grounded
  suggestions (requires `ANTHROPIC_API_KEY`).
- Ask free-form questions in the chat box at the bottom of the page.

## Governance

- Direct identifiers (EmployeeID, name, email) are masked unless the active
  role is Admin.
- The chatbot refuses requests for individual-identifiable information and
  only answers from precomputed, aggregated statistics — never invented numbers.
- Every file upload and chat question is recorded to `logs/audit.log`
  (timestamp, role, event, non-PII detail) for audit purposes.
- No secrets are hard-coded; the Anthropic API key is read from the
  environment only.
