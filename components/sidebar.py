"""Deep teal navigation sidebar with Lucide SVG icons and CONGESTRA brand logo."""

from __future__ import annotations

import streamlit as st


NAV_ITEMS = [
    ("Overview", "Overview"),
    ("Traffic Map", "Traffic Map"),
    ("Forecast Lab", "Forecast Lab"),
    ("Trend Analysis", "Trend Analysis"),
]

_SIDEBAR_ICON_CSS = """<style>
section[data-testid="stSidebar"] div.stButton > button {
display: flex;
align-items: center;
}
section[data-testid="stSidebar"] div.stButton > button::before {
content: "";
display: inline-block;
width: 16px;
height: 16px;
margin-right: 10px;
flex-shrink: 0;
background-size: 16px 16px;
background-repeat: no-repeat;
background-position: center;
opacity: 0.92;
}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:nth-of-type(3) button::before {
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23E2F1F3' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z'/%3E%3Cpolyline points='9 22 9 12 15 12 15 22'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:nth-of-type(4) button::before {
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23E2F1F3' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6'/%3E%3Cline x1='8' y1='2' x2='8' y2='18'/%3E%3Cline x1='16' y1='6' x2='16' y2='22'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:nth-of-type(5) button::before {
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23E2F1F3' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 3v18h18'/%3E%3Cpath d='m19 9-5 5-4-4-3 3'/%3E%3C/svg%3E");
}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:nth-of-type(6) button::before {
background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23E2F1F3' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='23 6 13.5 15.5 8.5 10.5 1 18'/%3E%3Cpolyline points='17 6 23 6 23 12'/%3E%3C/svg%3E");
}
</style>"""

_BRAND_HTML = (
    '<div style="display:flex;align-items:center;gap:10px;padding:4px 4px 16px 4px;'
    'border-bottom:1px solid rgba(255,255,255,0.10);margin-bottom:14px;">'
    '<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="4" y="14" width="4" height="12" rx="1" fill="#A7F3D0" fill-opacity="0.85"/>'
    '<rect x="10" y="9" width="5" height="17" rx="1" fill="#5EEAD4" fill-opacity="0.9"/>'
    '<rect x="17" y="6" width="5" height="20" rx="1" fill="#FFFFFF"/>'
    '<rect x="24" y="12" width="4" height="14" rx="1" fill="#99F6E4" fill-opacity="0.85"/>'
    '<path d="M3 28C10 21 22 20 33 27" stroke="#2DD4BF" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M5 31C12 25 22 24 31 30" stroke="#FFFFFF" stroke-width="1.4" stroke-dasharray="3 3" stroke-linecap="round"/>'
    '</svg>'
    '<div><div style="color:#FFFFFF;font-weight:700;font-size:1.12rem;letter-spacing:0.04em;line-height:1.1;">CONGESTRA</div>'
    '<div style="color:#9CC2C7;font-size:0.68rem;margin-top:2px;">Predictive Traffic Analytics</div></div></div>'
)

_FOOTER_HTML = (
    '<div style="margin-top:90px;padding-top:14px;text-align:center;">'
    '<svg width="100%" height="74" viewBox="0 0 210 74" fill="none" xmlns="http://www.w3.org/2000/svg" style="opacity:0.45;">'
    '<rect x="18" y="24" width="14" height="34" fill="#2A656E"/>'
    '<rect x="36" y="14" width="18" height="44" fill="#357A84"/>'
    '<rect x="58" y="28" width="12" height="30" fill="#2A656E"/>'
    '<rect x="74" y="8" width="20" height="50" fill="#3E8B96"/>'
    '<rect x="98" y="20" width="16" height="38" fill="#2A656E"/>'
    '<rect x="118" y="16" width="14" height="42" fill="#357A84"/>'
    '<rect x="136" y="26" width="18" height="32" fill="#2A656E"/>'
    '<rect x="158" y="18" width="14" height="40" fill="#357A84"/>'
    '<path d="M5 72C55 56 155 56 205 72" stroke="#5EEAD4" stroke-width="2" fill="none"/>'
    '<path d="M85 72L105 56L125 72" fill="#0B2529"/>'
    '<line x1="105" y1="58" x2="105" y2="71" stroke="#F59E0B" stroke-width="1.5" stroke-dasharray="3 2"/>'
    '</svg>'
    '<div style="color:#CBE3E6;font-size:0.74rem;line-height:1.4;margin-top:4px;">'
    'Smarter Roads.<br/>A Smoother Tomorrow.</div></div>'
)


def render_sidebar() -> str:
    """Render the deep teal CONGESTRA sidebar and return the active page key."""
    if "active_page" not in st.session_state:
        st.session_state.active_page = "Overview"

    with st.sidebar:
        st.markdown(_SIDEBAR_ICON_CSS, unsafe_allow_html=True)
        st.markdown(_BRAND_HTML, unsafe_allow_html=True)

        for key, label in NAV_ITEMS:
            is_active = st.session_state.active_page == key
            if st.button(
                label,
                key=f"nav_{key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = key
                st.session_state.hotspot_mode = False
                st.rerun()

        st.markdown(_FOOTER_HTML, unsafe_allow_html=True)

    return str(st.session_state.active_page)
