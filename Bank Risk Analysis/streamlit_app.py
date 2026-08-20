import pathlib
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Banking Fraud Risk Dashboard Analytics", layout="wide")

st.markdown(
    """
    <style>
    .block-container{padding:0 !important;max-width:100% !important;}
    header[data-testid="stHeader"]{background:transparent;}
    </style>
    """,
    unsafe_allow_html=True,
)

html_path = pathlib.Path(__file__).parent / "Banking_Fraud_Risk_Dashboard.html"
html = html_path.read_text(encoding="utf-8")

components.html(html, height=1600, scrolling=True)
