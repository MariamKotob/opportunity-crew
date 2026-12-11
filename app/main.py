"""Streamlit entry point. Start it with `uv run opportunity-crew ui` (this computer only)."""

from pathlib import Path

import streamlit as st

from opportunity_crew.ui import pages, theme

LOGO = Path(__file__).parent / "assets" / "logo.svg"

st.set_page_config(page_title="Opportunity Crew", page_icon=str(LOGO), layout="wide")
st.logo(str(LOGO), size="large")
theme.style()
pages.sidebar(pages.ui_paths())
st.navigation(
    [
        st.Page(
            pages.opportunities_page, title="Opportunities", icon=":material/work:", default=True
        ),
        st.Page(
            pages.recruiters_page,
            title="Recruiters",
            url_path="recruiters",
            icon=":material/groups:",
        ),
        st.Page(
            pages.documents_page,
            title="Documents",
            url_path="documents",
            icon=":material/description:",
        ),
        st.Page(pages.run_page, title="Run", url_path="run", icon=":material/radar:"),
        st.Page(pages.run_log_page, title="Run log", url_path="run-log", icon=":material/history:"),
        st.Page(
            pages.spreadsheet_page,
            title="Spreadsheet",
            url_path="spreadsheet",
            icon=":material/table_view:",
        ),
        st.Page(pages.setup_page, title="Setup", url_path="setup", icon=":material/tune:"),
    ]
).run()
