# Talking Plant

> **Week 13:** a copy of my [final-project repository](https://github.com/jnam-sva/my-final) as of Dec 14 (commit `aeabe8d`). The full Git history is there. The `.gitignore` and `.git/` mentioned under Folders are in that repository, not in this copy.

A plant that tells you how it feels, out loud. Water it, forget it, give it too much: it answers in the voice of a cool, bored young woman.

It also works with my Physical Computing project, **Plant Mood**. Plant Mood shows the plant's mood with light and sound. After each sound, Talking Plant says a line.

> **Status (Dec 14)**
> - Works on my Mac, with a 3D screen in the browser.
> - The moisture on the screen is **simulated** (not a real sensor).
> - Plant Mood + Talking Plant: works with the keyboard test, and with the Arduino connected (see the video below).
> - Not tested with another person yet.

## Run

You need a Mac with Apple Silicon.

**Quick try** (only my pre-written lines, no setup):

```bash
python3 talking_plant.py
```

**Full version** (a small AI model writes new lines, another one speaks them):

```bash
lms server start
lms load qwen2.5-1.5b-instruct
~/plant-voice-test/.venv/bin/python talking_plant.py
```

Setup for the full version: [LM Studio](https://lmstudio.ai) with `qwen2.5-1.5b-instruct`, and Python 3.12 with `mlx-audio`, `scipy` and the voice model `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit` (2.9 GB).

**Then:**
- **Screen:** open http://localhost:8000 in Chrome. Hold the water button to water. Press ▶ for the next day. Drag to turn the plant.
- **Or the terminal:** type `w` (water), `n` (next day), `s` (status) or `q` (quit), then Enter.

**With Plant Mood:**

1. Start Talking Plant (above). Keep it running.
2. Upload `plant_emotion.ino` (the version with the dial) to the Arduino. Close the Arduino app.
3. Open my Plant Mood sketch in the p5 web editor. Press ▶, then **Connect Arduino + turn on sound**.
4. **No Arduino?** Click the sketch, then press `0` Dry, `1` Good, `2` Just watered, `3` Soggy. For Dry and Soggy, wait until "CHANGING…" goes away, then press **space**. Space pretends to be the Arduino's beat.

**Tip:** if you change `talking_plant.py`, quit it and start it again. The running program still uses the old code.

## How it works

```
  soil sensor ─┐
  dial ────────┴─▶ Arduino ──USB──▶ Plant Mood (p5, in Chrome) ──"say Dry"──▶ Talking Plant (Python, on my Mac)
                   lights up         plays the sound                          says one of my lines
```

1. **Arduino** reads the soil and the dial. It lights the LEDs and sends short text over USB, like `B,0,45` (beat, Dry, 45%).
2. **Plant Mood** plays the sound for that state.
3. After the **first** sound, it waits 1.5 s and rings Talking Plant's "doorbell" (`/say`).
4. **Talking Plant** says a line for that state.

If the state changes again before the doorbell, the old one is cancelled. So turning the dial fast gives one line, not many.

**Talking Plant on its own:**

```
screen or keyboard ─▶ talking_plant.py ─▶ simulated moisture ─▶ state (Dry / Good / Just watered / Soggy)
                                             │
                         4 basic states ─────┼─▶ AI line ─▶ check ─┬─ ok ───▶ live voice
                                             │                     └─ fail ─▶ my line
                         other moments ──────┴─▶ my line ─▶ pre-made voice file
```

**Good to know:**
- **Talking Plant is a program, not a web page.** It runs in the terminal and opens a small "counter" (a web server) at `localhost:8000`. The screen and Plant Mood talk to it there. Only this Mac can reach it.
- **Why the extra header?** Plant Mood runs on the p5 editor's website. Chrome only lets that website read Talking Plant's answers if Talking Plant says it is allowed (`Access-Control-Allow-Origin`, also called CORS).
- **Everything runs on my laptop.** No cloud, no API key, no microphone. (Only the p5 web editor needs the internet.)
- **State rules** come from my Arduino sketch: Dry below 49%, Soggy at 83% or more.
- **The check:** no numbers, no weather words, not only a state name, an answer within 5 s. If a line fails, the plant says one of my 21 lines.
- **The plant remembers:** after 3 dry days its lines get sharp.

## Process

What I tried, what I saw, and what I learned.

- **The small AI model makes things up.** It said "hot sun" and "light rain", and sometimes only "Dry!". The check and my lines keep it honest. → [experiments/llm-test.md](experiments/llm-test.md)
- **Personality is hard to prompt.** The cool-girl prompt (v4) made the lines flat. Adding tone hints (v5) made it break more rules.
- **Voice:** I compared Qwen3-TTS and Chatterbox. Qwen sounded more emotional and was 2–4× faster. → [experiments/voice-test.md](experiments/voice-test.md)
- **Linking Plant Mood (Dec 7–14), what I saw:**
  - First try: Plant Mood could not read Talking Plant. The console said *blocked by CORS policy*.
  - I added the header, but it still failed: the old program was still running. After a restart it worked (`OK {state: 'Good', moisture: 51, …}`).
  - The first doorbell rang 4 s after the state changed. With key `0` I heard **the line but no Dry sound**. Dry and Soggy only sound on a beat. So I changed it: ring after the first sound.
  - After that change: with keys 0–3 and space, I heard the sound first, then the line, for all four states.
  - I found three versions of the Plant Mood sketch on my Mac. The doorbell is in the newest one (Dec 9).
  - **Video (Dec 14):** [media/plant-mood-dial-demo.mp4](media/plant-mood-dial-demo.mp4), 40 s. With the Arduino connected: each state's sound and voice ("아두이노를 연결한 후 상태별 소리와 목소리"). Filmed on my phone; shrunk from 4K (123 MB) to 1080p (12 MB) with ffmpeg so GitHub accepts it; location data removed. No person's voice in it, only the plant's sounds.

## Key decisions

| Decision | Why |
|---|---|
| Simulated moisture, not the sensor | I can repeat each situation exactly; the sensor belongs to my Physical Computing project |
| Check every AI line, use my line if it fails | the AI made up facts |
| A cool young woman instead of a 10-year-old boy | I liked her better |
| Prompt v4 | flat, but it follows the rules best |
| Never the same line twice in a row | I heard the same line twice |
| One Arduino for both projects | I wanted to experiment with using both Python and p5.js from one Arduino ("아두이노 하나로 파이썬과 p5.js를 모두 활용할 수 있도록 실험하고 싶어서") |
| A line after **every** sound, like a translation (other option: speak only what a sound cannot say) | visitors may not understand what a sound means from the sound alone ("관람객이 소리만 들으면 무슨 뜻인지 모를 것 같아서") |
| Dial examples → my lines. NOW (the real plant) → the AI, with real facts | at NOW, a different line every time would be fun ("NOW에서는 매번 다른 말이 나오면 재미있을 것 같아서"; Claude offered this wording as an example, I chose it). Also: examples have no real facts, so an AI line there could only make them up |
| Ring after the first sound, not after a fixed time | 4 s could come before the Dry sound (I saw this in the keyboard test) |
| Keep Plant Mood in the p5 web editor for now (other option: let Talking Plant serve it from my Mac, which needs no internet and no CORS header, and keeps the sketch in this folder) | I am used to it ("익숙해서"). There will be internet at the show |

## AI use

- **Helped build:** Claude Code wrote most of the code and drafted the documents and my 21 lines. I made the decisions and approved every line. For the Plant Mood link, Claude Code explained the options and wrote the code (CORS header, `/say`, doorbell); I chose each step and did every listening test. ✎ = a draft I have not confirmed yet.
- **Runs inside:** Qwen2.5-1.5B-Instruct in LM Studio (writes lines), Qwen3-TTS via mlx-audio (speaks). The voice was designed from a text description; no real person's voice was used.
- **Investigated:** does a small AI model make up facts?

## Limits

- Not tested with another person yet.
- With Plant Mood, the AI does not speak yet, even at NOW (Talking Plant can't tell NOW from an example yet).
- With Plant Mood, Talking Plant may sometimes talk on its own.
- The Plant Mood sketch is not in this folder.
- AI lines sound flatter than my lines.
- Mac only.

## Credits

- [three.js](https://threejs.org) r187 (`web/three/`), MIT license. My Plant Mood sketch uses [p5.js](https://p5js.org) (MIT) in the p5 web editor.
- 3D plant shape: based on two photos I chose (one marked "made by 디어그린", one source not recorded). The photos are not in this folder.

## Folders

| Path | What it is |
|---|---|
| `talking_plant.py` | the program (also the small web server) |
| `web/index.html`, `web/plant3d.js`, `web/three/` | the 3D screen |
| *(removed Dec 14)* | the older line-drawing screen in p5.js (`web/lines.html`, `web/sketch.js`, `web/p5.min.js`). It is still in the Git history (commit `a365695`) |
| `make_voices.py`, `voices/` | makes and holds the 21 voice files for my lines |
| `experiments/` | AI and voice tests; `llm-test.md` also holds the prompt the program uses |
| `media/` | demo video: Plant Mood + Talking Plant with the Arduino (Dec 14) |
| `.gitignore`, `.git/` (hidden) | Git settings and history. `.gitignore` keeps three folders on my Mac only: `plant_sensor/` (Arduino sketch), `docs/` (Week 10 proposal, when the project was called Plant Mood), `images/` (an old plan) |

No keys or passwords are stored here.
