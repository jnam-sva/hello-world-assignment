# Voice test — can a local voice model give the plant feelings?

**Status:** run on Dec 3. Voice chosen. All 21 lines are voice files in `voices/`, and `talking_plant.py` plays them.

**Why not Chatterbox:** it was the plan, but its makers stopped maintaining it in August 2026. I chose to try Qwen3-TTS instead, because it takes the feeling as a written description.

**Setup:** Qwen3-TTS 1.7B VoiceDesign (8-bit, Apache 2.0) with `mlx-audio` 0.6.9 on my laptop (M3 Pro), offline. Installed outside this repository, in `~/plant-voice-test`. The voices are AI-generated; no real person's voice was used.

**Lines** (the same three every time, each with its own feeling):

| Line | Feeling in the instruction |
|---|---|
| I'm so thirsty, I want some water now! | thirsty and a little whiny. |
| Ugh, my soil is bone dry, why won't you water me?! | angry and whiny, almost shouting. |
| Woohoo, water, thank you so much! | relieved and very happy, almost laughing. |

**What I tried and decided**

| Voice | My judgment |
|---|---|
| small child, about 6 | too babyish |
| 10, 14 and 18 years old | asked for a male voice instead |
| **male, 10 years old (`male-10`)** | **chosen** |
| male, 14 and 18 years old | not chosen |
| male, 10, two takes with a steadier pitch | not chosen; I kept `male-10` |

Instruction for the chosen voice, followed by the feeling:

```text
A ten-year-old boy with a clear, lively male voice, not babyish,
```

**Measured:** about 2–3 s to make one line (7 s for the first line after the very first start).

**How the 21 files were made:** `make_voices.py` made 18 lines, each with a feeling that fits its state. It made 3 takes of each and kept the one closest to a target pitch. The 3 lines above were cut from the voice I chose. The feelings and pitch targets are drafts by Claude (✎ confirm).

**Limits**
- The voice changes a little every time, even with the same instruction. In `male-10` the happy line is much higher than the other two.
- I have not listened to the 18 new files yet.
- *Not checked yet:* whether other people hear the feelings, and whether all the lines sound like the same boy.

## Dec 6 — chic woman voice: Qwen vs Chatterbox

**Why:** I wanted to hear a different persona, a chic, nonchalant woman, instead of the 10-year-old boy. I said "Woohoo" did not fit her, so the test lines are new chic drafts by Claude.

**What was tried** (files in `~/plant-voice-test/`, outside this repo)
- Reference voice `chic-sample.wav` (8 s), made with Qwen3-TTS VoiceDesign: `A chic, nonchalant young woman in her twenties, with a cool, low, slightly bored voice,` + `calm and unbothered.`
- The same 3 lines, made two ways:
  - `chic2-qwen.wav`: Qwen3-TTS, the same persona plus a feeling per line
  - `chic2-chatterbox.wav`: Chatterbox (`mlx-community/chatterbox-fp16`) cloning `chic-sample.wav`, emotion exaggeration per line, cfg_weight 0.5

| Line (draft) | Qwen | Chatterbox (exaggeration) |
|---|---|---|
| I'm kind of thirsty, just so you know. | 1.4 s | 9.0 s (0.3, first run) |
| Seriously? My soil is bone dry. Water me. | 2.2 s | 5.2 s (0.8) |
| Oh, water. Nice. Thanks, I guess. | 2.4 s | 4.0 s (0.5) |

**Observed (my listening):** Qwen sounds more emotional. I like the chic woman better than the boy.

**Decision:** Qwen3-TTS stays the voice engine; Chatterbox is not used. Chatterbox was also 2–4× slower, which would add a wait to live LLM lines.

**Not decided yet:** whether the plant becomes the chic woman. That would change the lines, prompt v2's personality, the feelings, the voice instruction and all voice files.

## Dec 6 — the plant's voice becomes the chic woman

**Decision:** the whole plant became the chic woman (lines, prompt v4, voice). The boy voice files are in commit `b46cbac`.

- Voice instruction: the same one as `chic2-qwen.wav`: `A chic, nonchalant young woman in her twenties, with a cool, low, slightly bored voice,`
- Feelings (`FEELINGS` in `talking_plant.py`): Dry, Dry for days and Just watered come from the chic voice test. Good, Watered but still Dry, Watered when already very wet, and Soggy are drafts by Claude (✎ confirm). I approved them all.
- Pitch targets (`PITCH` in `make_voices.py`): `chic2-qwen.wav` measured about 203 Hz overall (rough estimate, same method as `make_voices.py`; the boy's `chosen-voice.wav` measured about 300 Hz). Targets 190–215 Hz: lower when angry ("cold, not loud"), a little higher when pleased. Drafts by Claude (✎ confirm).
- All 21 files were made by `make_voices.py` (3 takes each, closest to the target pitch). No lines were cut from the test recordings this time.
- Measured by `make_voices.py` (rough): the kept takes are 190–258 Hz. Far from the target: Dry 1 (258 Hz vs 200), Good 3 and Just watered 1 (235 Hz). All 3 takes of those lines may have been high.
- A listening file of all 21 in order is `~/plant-voice-test/chic-all-lines.wav` (outside the repo).
- **Listened (Dec 6):** my first listening file was loud and noisy. That was a mistake in Claude's join script (16-bit samples saved as float, so they clipped), not the voice files. After the fix, I listened to all 21 in order: fine (my judgment). No line remade.
- *Not checked yet:* whether other people hear all of them as the same woman; whether the sarcastic lines ("Cool. Really cool.", "Great.") sound sarcastic.
