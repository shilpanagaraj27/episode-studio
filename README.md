# Episode Studio

A Streamlit app that walks you from a one-line episode brief all the way to validated keyframes and clips, with a per-shot quality loop. Built as a personal project to explore how far an LLM + image + video pipeline can go when every stage is self-critiquing.

## What it does

```
brief ─► planner ─► shot list ─► keyframe gen ─► image validator
                                                        │
                                                        ▼
                                                    video gen ─► video validator
                                                        │
                                                        ▼
                                                  export package
```

Each stage is pluggable:

| Stage                 | Role                                             |
|-----------------------|--------------------------------------------------|
| **Planner**           | brief → logline → script → structured shot list  |
| **Image validator**   | multimodal: sees the keyframe, returns pass/fail + a repair prompt |
| **Video validator**   | sees the keyframe + ffprobe metadata, returns pass/fail + a repair prompt |
| **Image generation**  | shot description + optional seed image → keyframe URL |
| **Video generation**  | keyframe → clip URL                              |
| **Media probe**       | ffprobe sanity check on every clip               |
| **Export**            | zips the whole episode (keyframes + clips + manifest) |

The validators are the interesting bit — they're **multimodal**: the image validator actually *looks at* the generated keyframe instead of just reading its URL, and the video validator uses the keyframe as visual context since current LLMs can't fetch videos themselves.

## Why

Most "text → video" demos stop at *one* clip. Making a coherent *episode* means:

1. splitting the brief into shots that cut together,
2. keeping identity / style / lighting continuous shot to shot,
3. catching garbage keyframes *before* you spend credits on video,
4. catching garbage clips *before* you spend time on edit.

Episode Studio is my attempt at (1)–(4) in one interface.

## Features

- **9-step wizard** in Streamlit (brief → planner → shots → keyframes → review → videos → review → export)
- **Single-shot regenerate** — re-roll one shot without wiping the others
- **Shot-to-shot continuity** — Shot N's keyframe is an edit base for Shot N+1
- **Backend-agnostic** — image gen and video gen are both behind a thin interface; drop in Replicate, fal.ai, Runway, whatever
- **Mock fallbacks** — if a service env isn't set, that stage returns mock data; demo end-to-end without burning credits
- **Export zip** — final package contains the actual files (not URLs)

## Tech Stack

Python 3.10+ · Streamlit · Anthropic Claude (Messages API, multimodal) · Replicate / fal.ai / Runway (pluggable) · ffmpeg / ffprobe

## Repo Layout

```
episode-studio/
├── src/
│   ├── planner.py           # brief → shot list JSON
│   ├── generators/
│   │   ├── image.py         # text + seed → keyframe URL
│   │   └── video.py         # keyframe → clip URL
│   ├── validators/
│   │   ├── image.py         # multimodal pass/fail + repair prompt
│   │   └── video.py         # multimodal pass/fail + repair prompt
│   ├── probe.py             # ffprobe wrapper
│   ├── export.py            # zip episode package
│   └── ui/                  # Streamlit pages (1–9)
├── app.py                   # Streamlit entry
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

```bash
git clone https://github.com/<you>/episode-studio.git
cd episode-studio
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # fill in your own keys
streamlit run app.py
```

Open http://localhost:8501.

## Environment Variables

See `.env.example`. Every key is optional — unset keys fall back to mocks so you can try the flow before paying for any API.

## Pipeline Status Notes

- **Planner + validators** default to Anthropic Claude via the Messages API.
- **Image + video** are backend-agnostic — plug in any text-to-image / image-to-video service through `src/generators/`.

The example assets in `examples/output/the_wrong_door/` were generated during development with **Google's Nano Banana Pro** (image) and **xAI's Grok Imagine** (image-to-video). The Google-AI watermark on the keyframes comes from Nano Banana Pro. Your own run can target different models — the pipeline doesn't care.

## My Role

Full build — pipeline design, Streamlit UI, multimodal validator pattern, export flow. Personal / portfolio project.

## License

MIT
