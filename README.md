# MiniMax H3 Drama Studio

> **MiniMax H3 1080P AI Short Drama Production Agent Skill** — An end-to-end industrial workflow for live-action / cinematic AI short dramas (`1920×1080`): 9-element storyboard script -> official `Ref2VA` / `T2VA` / `Extend` prompts -> 4-layer visual & audio continuity -> Colab GPU batch CLI -> cohesive FFmpeg post-production.
>
> **MiniMax H3 电影级 AI 短剧全链路 Agent Skill** —— 覆盖 9 要素精细分镜剧本、H3 官方六段式 `Ref2VA` / 三段式 `T2VA` 提示词规范、四层声画连贯工程、Google Colab 云卡省点自动化调度，以及本地 FFmpeg 1080P 连贯合片。

Compatible with **Claude Code**, **Codex**, **Gemini CLI**, and **Antigravity**.

---

## Core Capabilities / 核心能力

1. **Conflict-Driven 60s Storyboard (`references/script_9element_template.md`)**
   - 60s four-quadrant pacing (`12 shots × 5s`), 9 required elements per shot, physicalized micro-expressions, 3-beat 5s action chains, and Chiaroscuro lighting color-temperature rules.
2. **Official MiniMax H3 Prompt Spec (`references/h3_official_prompt_spec.md`)**
   - `Ref2VA` 6-section structure (`subject_definitions` -> `summary` -> `retention_analysis` -> `detailed_description` -> `overall_soundscape` -> `non_diegetic_music`).
   - `T2VA` / `I2VA` 3-section structure for macro/insert shots.
   - Strict `@ImageN` / `@AudioN` binding order without passing `final_prompt`, 3D camera motion syntax, and `<d>[Chinese] ...</d>` lip-sync / off-screen voiceover syntax.
3. **4-Layer Continuity Engineering**
   - **L1 Visual Identity Lock**: 16:9 35mm character & location stills via `@ImageN`.
   - **L2 Spatial & Motion Extend**: Scene consolidation + `{id, extend: true}` 22-frame motion continuation.
   - **L3 Voice Timbre Lock**: `@Audio1` (`use_audio: true`) vocal consistency across shots.
   - **L4 Theatrical Post-Composition**: Full 5.00s per-shot preservation, `-16 LUFS` loudness normalization, `0.15s` audio fades (avoiding audio-desyncing `acrossfade`), continuous 60s ambient bed, unified `eq`/vignette grading, and `scene_break_after` transitions.
4. **Resumable Batch CLI (`scripts/h3_drama_pipeline.py`)**
   - Cross-platform font auto-detection (`--font` override supported), optional `--voice-map`, offline `--dry-run` validator, `--only-shot` single-shot QA, resumable `[SKIP]` rendering, and `--compose-only` zero-GPU re-mastering.

---

## Installation / 安装方式

Clone directly into your agent skills directory (e.g., `~/.agents/skills/` or `~/.claude/skills/`):

```bash
git clone https://github.com/sammyteng/minimax-h3-drama-studio.git ~/.agents/skills/minimax-h3-drama-studio
```

---

## Requirements / 环境依赖

- **Local Machine**:
  - `Python 3.10+` with `Pillow` (`pip install pillow`)
  - `ffmpeg` and `ffprobe` on `PATH`
  - `curl`
- **Cloud GPU (Colab)**:
  - GPU compute capability `>= 8.0` and NVIDIA driver `>= 580` (e.g. **L4**, **A100**, **H100**; **T4** is unsupported for H3 int8).
  - Running `H3_Toybox` HTTP server exposed via Cloudflare Tunnel (`cloudflared`).

---

## Google Colab Setup / 云卡快速启动

1. **Open Notebook**: Launch [`H3_Toybox.ipynb`](https://colab.research.google.com/github/dseditor/minimax-h3-colab/blob/main/H3_Toybox.ipynb) in Google Colab and choose an **L4** / **A100** / **H100** GPU (`>= 8.0` compute capability, driver `>= 580`; `T4` is unsupported).
2. **Save VRAM & Skip Prompts**: In Cell 2 uncheck `INCLUDE_REWRITER = False` and `INSTALL_IMAGE = False` (saves ~17 GB download); in Cell 3 uncheck `SAVE_TO_DRIVE = False`.
3. **Get Tunnel URL**: Run Cells 1–4 and copy `https://<your-tunnel>.trycloudflare.com` (if Cloudflare returns `429`, restart tunnel with `cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8190`).
4. **Release GPU After Render**: Click `Runtime -> Disconnect and delete runtime` and verify `Manage sessions` is empty immediately after completion.

> Full step-by-step guide, compute-unit estimates, keep-alive tips, and troubleshooting: [references/colab_setup_guide.md](references/colab_setup_guide.md)

---

## Quick Start / 快速上手

Prepare a project folder (e.g., `./my_drama_ep01/`) containing `shots.json` (see [`examples/shots.example.json`](examples/shots.example.json)) and `ref_assets/`:

```bash
# 1. Offline validation (checks ref_assets, @ImageN/@AudioN ordering, no final_prompt, subtitle overlay)
python3 ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 --dry-run

# 2. Single-shot lightning QA (verify live-action look & native H3 audio before full batch)
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 \
  --tunnel "https://<your-tunnel>.trycloudflare.com" \
  --only-shot S02

# 3. Full resumable batch render + cohesive 1080P master composition
# (Tip on macOS: prefix with `caffeinate -i` to prevent sleep during long renders)
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 \
  --tunnel "https://<your-tunnel>.trycloudflare.com" \
  --title "Series Title · EP01"

# 4. Zero-GPU re-composition from local clips/
python3 -u ~/.agents/skills/minimax-h3-drama-studio/scripts/h3_drama_pipeline.py \
  --project-dir ./my_drama_ep01 --compose-only --title "Series Title · EP01"
```

---

## Repository Structure / 目录结构

```text
minimax-h3-drama-studio/
├── SKILL.md                              # Agent skill entry & SOP
├── README.md                             # Project overview & quick start
├── LICENSE                               # MIT License
├── .gitignore
├── examples/
│   └── shots.example.json                # Minimal T2VA + Ref2VA schema example
├── references/
│   ├── colab_setup_guide.md              # Step-by-step Google Colab GPU & tunnel guide
│   ├── script_9element_template.md       # 60s 4-quadrant & 9-element storyboard spec
│   └── h3_official_prompt_spec.md        # Official H3 Ref2VA/T2VA/Extend & API spec
└── scripts/
    └── h3_drama_pipeline.py              # Cross-platform batch render & FFmpeg master CLI
```

---

## License

MIT
