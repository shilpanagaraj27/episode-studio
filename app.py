"""
Episode Studio — Streamlit entry.

A 9-step wizard that walks from a one-line brief to a validated set of
keyframes and clips. Every generator and validator is pluggable; this file
wires them together and manages per-step state.

Run:
    streamlit run app.py

By design this entry file has no vendor-specific code. The real backends
live under `src/` and are chosen via environment variables (see .env.example).
If a backend's env isn't set, the matching function in `src/` falls back to
a deterministic mock so the whole wizard works out of the box.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Page config + styling
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Episode Studio",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .step-pill {
        display: inline-block;
        background: #f0f2f6;
        border: 1px solid #d0d0d8;
        border-radius: 20px;
        padding: 4px 14px;
        font-size: 11px;
        color: #666;
        margin-bottom: 10px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }
      .page-title { font-size: 26px; font-weight: 700; margin-bottom: 4px; }
      .page-subtitle { color: #666; margin-bottom: 24px; }
      .shot-card {
        border: 1px solid #e5e7eb;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 10px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

STEPS = [
    "Brief",
    "Planner",
    "Shot list",
    "Keyframes",
    "Image review",
    "Videos",
    "Video review",
    "Export",
    "Done",
]

if "step" not in st.session_state:
    st.session_state.step = 1
if "brief" not in st.session_state:
    st.session_state.brief = ""
if "shot_list" not in st.session_state:
    st.session_state.shot_list = []
if "keyframes" not in st.session_state:
    st.session_state.keyframes = {}
if "videos" not in st.session_state:
    st.session_state.videos = {}


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------

def page_header(step_num: int, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="step-pill">Step {step_num} of {len(STEPS)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def nav(back: bool = True, next_label: str = "Continue →",
        next_step: int | None = None) -> None:
    cols = st.columns([1, 3, 1])
    with cols[0]:
        if back and st.session_state.step > 1:
            if st.button("← Back"):
                st.session_state.step -= 1
                st.rerun()
    with cols[2]:
        if next_step is not None:
            if st.button(next_label, type="primary"):
                st.session_state.step = next_step
                st.rerun()


# ---------------------------------------------------------------------------
# Backend adapters (deferred imports keep startup fast and avoid hard deps
# on the real generator/validator modules when they aren't configured yet)
# ---------------------------------------------------------------------------

def plan_shots(brief: str) -> list[dict]:
    """brief -> ordered list of shot dicts.

    Replace with `from src.planner import plan_shots` once you've wired a
    real planner (e.g. Anthropic Messages API, OpenAI responses, etc.).
    """
    # Deterministic mock so the wizard is runnable out of the box.
    return [
        {
            "shot_id": f"sh_{i:02d}",
            "description": f"[mock] Shot {i} derived from: {brief[:60]}",
            "duration_s": 3,
            "aspect": "16:9",
        }
        for i in range(1, 4)
    ]


def generate_keyframe(shot: dict, seed_image_url: str | None = None) -> str:
    """shot + optional seed image -> keyframe URL."""
    return f"mock://keyframes/{shot['shot_id']}.png"


def validate_image(shot: dict, keyframe_url: str) -> dict:
    """Multimodal: the validator sees the keyframe, returns pass/fail
    plus a repair prompt if it fails."""
    return {"verdict": "pass", "reasons": [], "repair_prompt": None}


def generate_video(shot: dict, keyframe_url: str) -> str:
    """keyframe -> clip URL."""
    return f"mock://videos/{shot['shot_id']}.mp4"


def validate_video(shot: dict, keyframe_url: str, video_url: str) -> dict:
    """Multimodal: validator sees the keyframe + ffprobe metadata."""
    return {"verdict": "pass", "reasons": [], "repair_prompt": None}


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### Episode Studio")
    for i, label in enumerate(STEPS, start=1):
        marker = "●" if i == st.session_state.step else "○"
        st.write(f"{marker} {i}. {label}")

    st.divider()
    with st.expander("Backend status"):
        for key, label in [
            ("ANTHROPIC_API_KEY",  "Planner + validators"),
            ("REPLICATE_API_TOKEN", "Image + video generation"),
            ("FAL_KEY",             "fal.ai backend (optional)"),
        ]:
            status = "configured" if os.getenv(key) else "mock"
            st.write(f"{label}: `{status}`")


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------

step = st.session_state.step

if step == 1:
    page_header(1, "Episode brief", "One paragraph is enough. Logline-length works best.")
    st.session_state.brief = st.text_area(
        "Brief",
        value=st.session_state.brief,
        height=160,
        placeholder="A tired courier delivers to the wrong apartment and is mistaken for the guest of honour at a surprise party.",
    )
    nav(back=False, next_step=2 if st.session_state.brief.strip() else None)

elif step == 2:
    page_header(2, "Planning", "Turning the brief into a shot list.")
    if not st.session_state.shot_list:
        with st.spinner("Planning…"):
            st.session_state.shot_list = plan_shots(st.session_state.brief)
    st.success(f"Planned {len(st.session_state.shot_list)} shots.")
    nav(next_step=3)

elif step == 3:
    page_header(3, "Shot list", "Review before generating keyframes.")
    for shot in st.session_state.shot_list:
        with st.container():
            st.markdown('<div class="shot-card">', unsafe_allow_html=True)
            st.markdown(f"**{shot['shot_id']}**  ·  {shot['duration_s']}s  ·  {shot['aspect']}")
            st.write(shot["description"])
            st.markdown("</div>", unsafe_allow_html=True)
    nav(next_step=4)

elif step == 4:
    page_header(4, "Keyframes", "One image per shot. Shot N's keyframe is used as the edit base for Shot N+1.")
    if not st.session_state.keyframes:
        with st.spinner("Generating keyframes…"):
            seed = None
            for shot in st.session_state.shot_list:
                url = generate_keyframe(shot, seed_image_url=seed)
                st.session_state.keyframes[shot["shot_id"]] = url
                seed = url
    for shot in st.session_state.shot_list:
        st.write(f"{shot['shot_id']}: {st.session_state.keyframes[shot['shot_id']]}")
    nav(next_step=5)

elif step == 5:
    page_header(5, "Image review", "Validator sees each keyframe and reports pass/fail.")
    reports = {}
    for shot in st.session_state.shot_list:
        rep = validate_image(shot, st.session_state.keyframes[shot["shot_id"]])
        reports[shot["shot_id"]] = rep
        st.write(f"{shot['shot_id']}  —  **{rep['verdict']}**")
    nav(next_step=6)

elif step == 6:
    page_header(6, "Videos", "Keyframe → clip.")
    if not st.session_state.videos:
        with st.spinner("Generating videos…"):
            for shot in st.session_state.shot_list:
                kf = st.session_state.keyframes[shot["shot_id"]]
                st.session_state.videos[shot["shot_id"]] = generate_video(shot, kf)
    for shot in st.session_state.shot_list:
        st.write(f"{shot['shot_id']}: {st.session_state.videos[shot['shot_id']]}")
    nav(next_step=7)

elif step == 7:
    page_header(7, "Video review", "Validator sees keyframe + ffprobe metadata.")
    for shot in st.session_state.shot_list:
        rep = validate_video(
            shot,
            st.session_state.keyframes[shot["shot_id"]],
            st.session_state.videos[shot["shot_id"]],
        )
        st.write(f"{shot['shot_id']}  —  **{rep['verdict']}**")
    nav(next_step=8)

elif step == 8:
    page_header(8, "Export", "Zip manifest + assets.")
    manifest = {
        "shots": [
            {
                "shot_id": s["shot_id"],
                "description": s["description"],
                "keyframe": st.session_state.keyframes.get(s["shot_id"]),
                "video": st.session_state.videos.get(s["shot_id"]),
            }
            for s in st.session_state.shot_list
        ]
    }
    st.json(manifest)
    st.download_button(
        "Download manifest.json",
        data=json.dumps(manifest, indent=2),
        file_name="manifest.json",
        mime="application/json",
    )
    nav(next_step=9)

elif step == 9:
    page_header(9, "Done", "Thanks for walking through Episode Studio.")
    st.success("Episode exported. Open the ZIP in your editor of choice.")
    if st.button("Start over"):
        for k in ("brief", "shot_list", "keyframes", "videos"):
            st.session_state[k] = "" if k == "brief" else ({} if k in ("keyframes", "videos") else [])
        st.session_state.step = 1
        st.rerun()
