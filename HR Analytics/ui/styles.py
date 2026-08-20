"""Light corporate theme CSS injected into the Streamlit app."""

LIGHT_CORPORATE_CSS = """
<style>
.stApp {
    background-color: #F5F7FA;
}
h1, h2, h3 {
    color: #1F4E79;
    font-family: 'Segoe UI', Helvetica, Arial, sans-serif;
}
.kpi-card {
    background-color: #FFFFFF;
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    box-shadow: 0 1px 4px rgba(31, 78, 121, 0.12);
    border: 1px solid #E3E8EF;
}
.kpi-label {
    color: #5A6B7B;
    font-size: 0.85rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    margin-bottom: 0.25rem;
}
.kpi-value {
    color: #1F4E79;
    font-size: 1.8rem;
    font-weight: 700;
}
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E3E8EF;
}
.stChatMessage {
    border-radius: 10px;
}
</style>
"""


def inject(st_module) -> None:
    st_module.markdown(LIGHT_CORPORATE_CSS, unsafe_allow_html=True)
