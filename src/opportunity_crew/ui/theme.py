"""The app's look: page headers with small illustrations, stat cards, buttons and motion.

Colours come from the palette in .streamlit/config.toml. Illustrations are SVG drawn here: no
image files, no requests to other sites. Motion is slow and small, and it stops for anyone
whose system asks for reduced motion.
"""

from __future__ import annotations

from collections.abc import Sequence

import streamlit as st

CSS = """
<style>
@keyframes oc-rise {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: none; }
}

/* Headings: a warm serif, with a terracotta mark on section titles. */
[data-testid="stMainBlockContainer"] h3 {
  border-left: 4px solid #cb997e;
  padding-left: .65rem;
  margin-top: 1.2rem;
}

/* Page header band. */
.st-key-hero {
  background: linear-gradient(120deg, rgba(203,153,126,.24), rgba(221,190,169,.08) 55%,
              rgba(203,153,126,.14));
  border: 1px solid rgba(203,153,126,.28);
  border-radius: 1.2rem;
  padding: 1.1rem 1.6rem .9rem;
  margin-bottom: .6rem;
  animation: oc-rise .6s ease-out both;
}
.st-key-hero h1 { padding-top: .2rem; }
/* Stat cards: a terracotta edge, lift on hover, arrive one after another. */
.st-key-stats [data-testid="stMetric"] {
  background: rgba(221,190,169,.16);
  border: 1px solid rgba(107,112,92,.20);
  border-left: 4px solid #cb997e;
  border-radius: .9rem;
  padding: .75rem 1rem;
  transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease;
  animation: oc-rise .55s ease-out both;
}
.st-key-stats [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
  animation-delay: .07s;
}
.st-key-stats [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
  animation-delay: .14s;
}
.st-key-stats [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
  animation-delay: .21s;
}
.st-key-stats [data-testid="stMetric"]:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 22px rgba(107,112,92,.18);
  border-color: #cb997e;
}

/* Tables and panels: rounded, with a warm edge on hover. */
[data-testid="stDataFrame"] { border-radius: .8rem; overflow: hidden; }
[data-testid="stExpander"] details {
  border-radius: .8rem;
  transition: border-color .2s ease, box-shadow .2s ease;
}
[data-testid="stExpander"] details:hover {
  border-color: #cb997e;
  box-shadow: 0 6px 16px rgba(107,112,92,.12);
}
[data-testid="stTabs"] [role="tab"] { transition: color .15s ease; }

/* Sidebar navigation: a small nudge on hover. */
[data-testid="stSidebarNav"] a {
  border-radius: .6rem;
  transition: background-color .15s, transform .15s;
}
[data-testid="stSidebarNav"] a:hover { transform: translateX(3px); }

/* Buttons: one look in both themes. Primary is solid terracotta with dark text (7:1);
   secondary is outlined in sage. Both respond on hover and show a clear focus ring. */
[data-testid^="stBaseButton-"], [data-testid^="stBaseLinkButton-"] {
  font-weight: 600;
  padding: .45rem 1.1rem;
  border-width: 2px;
  transition: background-color .15s, border-color .15s, color .15s, transform .1s, box-shadow .15s;
}
[data-testid="stBaseButton-primary"], [data-testid="stBaseLinkButton-primary"] {
  background-color: #cb997e; border-color: #cb997e; color: #2b2d24;
}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseLinkButton-primary"]:hover {
  background-color: #b8826a; border-color: #b8826a; color: #1f201a;
  box-shadow: 0 6px 14px rgba(203,153,126,.35); transform: translateY(-1px);
}
[data-testid="stBaseButton-secondary"], [data-testid="stBaseLinkButton-secondary"] {
  background-color: transparent; border-color: #a5a58d; color: inherit;
}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseLinkButton-secondary"]:hover {
  background-color: rgba(203,153,126,.18); border-color: #cb997e; color: inherit;
  transform: translateY(-1px);
}
[data-testid^="stBaseButton-"]:active { transform: translateY(1px); box-shadow: none; }
[data-testid^="stBaseButton-"]:focus-visible, [data-testid^="stBaseLinkButton-"]:focus-visible {
  outline: 3px solid #6b705c; outline-offset: 2px; box-shadow: 0 0 0 5px #ffe8d6;
}
[data-testid^="stBaseButton-"]:disabled {
  background-color: transparent; border-color: #b7b7a4; border-style: dashed;
  color: #a5a58d; opacity: .7; cursor: not-allowed; transform: none; box-shadow: none;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""

# Shown as an image (st.html strips SVG), so each drawing carries its own motion styles.
_SVG_STYLE = """
@keyframes oc-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}
@keyframes oc-spin { to { transform: rotate(360deg); } }
@keyframes oc-pulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.35); opacity: .55; }
}
@keyframes oc-dash { to { stroke-dashoffset: -36; } }
@keyframes oc-grow { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@keyframes oc-slide {
  from { transform: translateX(0); }
  to { transform: translateX(26px); }
}
.oc-float { animation: oc-float 6s ease-in-out infinite; }
.oc-spin { transform-box: view-box; transform-origin: 100px 72px;
           animation: oc-spin 9s linear infinite; }
.oc-pulse { transform-box: fill-box; transform-origin: center;
            animation: oc-pulse 2.8s ease-in-out infinite; }
.oc-late { animation-delay: 1.4s; }
.oc-dash { animation: oc-dash 2.4s linear infinite; }
.oc-grow { transform-box: fill-box; transform-origin: bottom;
           animation: oc-grow .9s cubic-bezier(.2,.8,.2,1) both; }
.oc-d1 { animation-delay: .10s; } .oc-d2 { animation-delay: .22s; }
.oc-d3 { animation-delay: .34s; } .oc-d4 { animation-delay: .46s; }
.oc-slide { animation: oc-slide 3.5s ease-in-out infinite alternate; }

@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""
_SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><style>'


def drawing(art: str) -> str:
    """One illustration as a standalone SVG document."""
    return _SVG_OPEN + _SVG_STYLE + "</style>" + ART[art] + "</svg>"


ART = {
    # A path toward the sun: roles to go after.
    "opportunities": """
      <circle class="oc-float" cx="140" cy="46" r="22" fill="#cb997e"/>
      <path d="M0 108 Q50 68 100 98 T200 90 V140 H0Z" fill="#a5a58d"/>
      <path d="M0 124 Q60 94 120 116 T200 110 V140 H0Z" fill="#6b705c"/>
      <path class="oc-dash" d="M44 140 Q78 122 96 108 T134 92" fill="none" stroke="#ffe8d6"
            stroke-width="3" stroke-linecap="round" stroke-dasharray="2 7"/>""",
    # Two people and a conversation.
    "recruiters": """
      <circle cx="74" cy="64" r="16" fill="#cb997e"/>
      <path d="M46 120 a28 28 0 0 1 56 0Z" fill="#cb997e"/>
      <circle cx="124" cy="72" r="14" fill="#6b705c"/>
      <path d="M100 120 a24 24 0 0 1 48 0Z" fill="#6b705c"/>
      <rect x="30" y="119" width="140" height="4" rx="2" fill="#b7b7a4"/>
      <g class="oc-float">
        <rect x="112" y="16" width="54" height="30" rx="11" fill="#ddbea9"/>
        <path d="M124 45 l-5 11 14-11Z" fill="#ddbea9"/>
        <circle class="oc-pulse" cx="128" cy="31" r="3" fill="#6b705c"/>
        <circle class="oc-pulse oc-d2" cx="139" cy="31" r="3" fill="#6b705c"/>
        <circle class="oc-pulse oc-d4" cx="150" cy="31" r="3" fill="#6b705c"/>
      </g>""",
    # A CV and a cover letter, checked.
    "documents": """
      <rect x="60" y="22" width="70" height="92" rx="8" fill="#ddbea9"
            transform="rotate(-8 95 68)"/>
      <rect x="74" y="24" width="70" height="92" rx="8" fill="#ffe8d6" stroke="#b7b7a4"
            stroke-width="2"/>
      <rect x="86" y="42" width="46" height="5" rx="2.5" fill="#b7b7a4"/>
      <rect x="86" y="54" width="36" height="5" rx="2.5" fill="#b7b7a4"/>
      <rect x="86" y="66" width="46" height="5" rx="2.5" fill="#b7b7a4"/>
      <rect x="86" y="78" width="28" height="5" rx="2.5" fill="#cb997e"/>
      <g class="oc-float">
        <circle cx="146" cy="102" r="16" fill="#6b705c"/>
        <path d="M139 102 l5 5 9-10" fill="none" stroke="#ffe8d6" stroke-width="3.5"
              stroke-linecap="round" stroke-linejoin="round"/>
      </g>""",
    # A slow radar sweep: searching.
    "run": """
      <circle cx="100" cy="72" r="54" fill="none" stroke="#a5a58d" stroke-width="2"/>
      <circle cx="100" cy="72" r="36" fill="none" stroke="#b7b7a4" stroke-width="2"/>
      <circle cx="100" cy="72" r="18" fill="none" stroke="#b7b7a4" stroke-width="2"/>
      <path class="oc-spin" d="M100 72 L100 18 A54 54 0 0 1 146.8 45Z" fill="#cb997e"
            opacity=".35"/>
      <circle class="oc-pulse" cx="124" cy="44" r="5" fill="#cb997e"/>
      <circle class="oc-pulse oc-late" cx="70" cy="86" r="4" fill="#6b705c"/>
      <circle cx="100" cy="72" r="5" fill="#6b705c"/>""",
    # A timeline of runs.
    "run_log": """
      <rect class="oc-grow oc-d1" x="31" y="62" width="18" height="24" rx="4" fill="#ddbea9"/>
      <rect class="oc-grow oc-d2" x="71" y="46" width="18" height="40" rx="4" fill="#b7b7a4"/>
      <rect class="oc-grow oc-d3" x="111" y="54" width="18" height="32" rx="4" fill="#ddbea9"/>
      <rect class="oc-grow oc-d4" x="151" y="30" width="18" height="56" rx="4" fill="#cb997e"/>
      <rect x="20" y="98" width="160" height="4" rx="2" fill="#b7b7a4"/>
      <circle cx="40" cy="100" r="6" fill="#6b705c"/>
      <circle cx="80" cy="100" r="6" fill="#6b705c"/>
      <circle cx="120" cy="100" r="6" fill="#6b705c"/>
      <circle class="oc-pulse" cx="160" cy="100" r="6" fill="#cb997e"/>""",
    # A sheet of cells, one being read.
    "spreadsheet": """
      <rect x="36" y="20" width="128" height="100" rx="10" fill="#ffe8d6" stroke="#b7b7a4"
            stroke-width="2"/>
      <rect x="36" y="20" width="128" height="22" rx="10" fill="#ddbea9"/>
      <rect x="36" y="32" width="128" height="10" fill="#ddbea9"/>
      <g fill="#b7b7a4">
        <rect x="46" y="52" width="32" height="12" rx="3"/>
        <rect x="84" y="52" width="32" height="12" rx="3"/>
        <rect x="122" y="52" width="32" height="12" rx="3"/>
        <rect x="46" y="72" width="32" height="12" rx="3"/>
        <rect x="122" y="72" width="32" height="12" rx="3"/>
        <rect x="46" y="92" width="32" height="12" rx="3"/>
        <rect x="84" y="92" width="32" height="12" rx="3"/>
        <rect x="122" y="92" width="32" height="12" rx="3"/>
      </g>
      <rect class="oc-pulse" x="84" y="72" width="32" height="12" rx="3" fill="#cb997e"/>""",
    # Three sliders, settling.
    "setup": """
      <rect x="40" y="38" width="120" height="6" rx="3" fill="#b7b7a4"/>
      <rect x="40" y="70" width="120" height="6" rx="3" fill="#b7b7a4"/>
      <rect x="40" y="102" width="120" height="6" rx="3" fill="#b7b7a4"/>
      <circle class="oc-slide" cx="70" cy="41" r="10" fill="#cb997e"/>
      <circle class="oc-slide oc-late" cx="112" cy="73" r="10" fill="#6b705c"/>
      <circle class="oc-slide oc-d4" cx="84" cy="105" r="10" fill="#a5a58d"/>""",
}


def style() -> None:
    """The shared styles. Call once per run, before the page."""
    st.html(CSS)


def hero(title: str, caption: str, art: str) -> None:
    """The page header: title and caption on a soft band, an illustration beside them."""
    with st.container(key="hero"):
        text, picture = st.columns([4, 1.3], vertical_alignment="center")
        with text:
            st.title(title)
            st.caption(caption)
        with picture:
            st.image(drawing(art), width="stretch")


def stats(items: Sequence[tuple[str, int | str]]) -> None:
    """A row of stat cards. Values are numbers or short plain text."""
    with st.container(key="stats"):
        for col, (label, value) in zip(st.columns(len(items)), items, strict=True):
            col.metric(label, value)
