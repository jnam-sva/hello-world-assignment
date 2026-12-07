# Talking Plant

A simulated plant that tells you how it feels, out loud. Water it, forget it, overwater it: it reacts in the voice of a chic, nonchalant young woman.

> **Status (Dec 7):** works as a terminal program on my Mac. No browser screen yet. Moisture is simulated. Not tested with another person yet.

## Run

Mac with Apple Silicon.

**Quick try** (my pre-written lines only, no setup):

```bash
python3 talking_plant.py
```

**Full version** (a local LLM writes new lines, a local voice model speaks them):

```bash
lms server start
lms load qwen2.5-1.5b-instruct
~/plant-voice-test/.venv/bin/python talking_plant.py
```

Setup for the full version: [LM Studio](https://lmstudio.ai) with `qwen2.5-1.5b-instruct`, and a Python 3.12 environment with `mlx-audio` and `scipy` plus the voice model `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` (2.9 GB, download once with `hf download`).

**Keys:** `w` water · `n` next day · `s` status · `q` quit

## How it works

```
keyboard ─▶ talking_plant.py ─▶ moisture ─▶ state (Dry / Good / Just watered / Soggy)
                                               │
                     4 basic states ───────────┼──▶ LLM line ─▶ check ─┬─ ok ──▶ live voice
                                               │                       └─ fail ─▶ my line
                     other moments ────────────┴──▶ my line ─▶ pre-made voice file
```

- **Everything runs on my laptop**, while someone uses it. No cloud, no API key, no microphone.
- **State rules** come from my Physical Computing Arduino sketch (not in this repository): Dry below 49%, Soggy at 83% or more.
- **The check:** no numbers, no weather words, not just a state name, a reply within 5 s. Otherwise the plant says one of my 21 lines.
- **The plant remembers:** after 3 dry days its lines turn sharp.

## What I learned

- **The small LLM invents and slips.** It made up "hot sun" and "light rain", and sometimes said only "Dry!". The check and my lines keep it honest. → [experiments/llm-test.md](experiments/llm-test.md)
- **Personality is hard to prompt.** The chic prompt (v4) made the LLM flat, not chic; adding tone hints (v5) made it break more rules.
- **Voice:** I compared Qwen3-TTS and Chatterbox; Qwen sounded more emotional and was 2–4× faster. → [experiments/voice-test.md](experiments/voice-test.md)

## Key decisions

| Decision | Why |
|---|---|
| Simulated moisture, not the sensor | each situation can be repeated exactly; the sensor belongs to my Physical Computing project |
| Check every LLM line, fall back to my lines | the LLM invented facts |
| A chic woman instead of a 10-year-old boy | I liked her better |
| Prompt v4 | flat, but it follows the rules best |
| Never repeat a line twice in a row | I heard the same line twice |

## AI use

- **Helped build:** Claude Code wrote most of the code and drafted the documents and my 21 lines. I made the decisions and approved every line. ✎ marks drafts I have not confirmed.
- **Runs inside:** Qwen2.5-1.5B-Instruct in LM Studio (lines), Qwen3-TTS via mlx-audio (voice). The voice is designed from text; no real person's voice was used.
- **Investigated:** whether a small LLM invents facts.

## Limits

- No browser screen: a visitor needs me to explain the keys.
- Not tested with another person yet.
- LLM lines sound flatter than my lines.
- Mac only. The full setup has not been tried from a fresh copy.

## Folders

| Path | What it is |
|---|---|
| `talking_plant.py` | the program |
| `make_voices.py`, `voices/` | makes and holds the 21 voice files for my lines |
| `experiments/` | LLM and voice tests; `llm-test.md` also holds the prompt the program uses |

Not included here (kept on my Mac): my Arduino sketch `plant_sensor/`, the Week 10 proposal `docs/` (when the project was called Plant Mood) and an out-of-date plan `images/`.
This folder is a copy of my project repository (private), commit `f389e30`, Dec 7.

No keys or passwords are stored here.
