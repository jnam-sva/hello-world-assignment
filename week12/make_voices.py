"""
Make a voice file for every line in talking_plant.py → voices/*.wav

Only needed when a line changes; talking_plant.py itself does not need this or the voice model.
A line that already has a file is skipped. To remake one, delete its file and run this again.
Needs mlx-audio and Qwen3-TTS (see experiments/voice-test.md). Run:
  ~/plant-voice-test/.venv/bin/python make_voices.py
"""

import numpy as np
from mlx_audio.tts.utils import load_model
from scipy.io import wavfile

import talking_plant as pm

MODEL = pm.VOICE_MODEL
TAKES = 3   # the voice changes a little every time: make 3 and keep the one closest to the target pitch

# The voice and the feelings are in talking_plant.py (VOICE_INSTRUCTION, FEELINGS), shared with the live LLM lines.
# The voice pitch to stay near for each group of lines (Hz)
PITCH = {   # chic woman (Dec 6): my chosen chic voice measured about 203 Hz; drafts by Claude (✎ confirm)
    pm.DRY: 200, pm.DRY_DAYS: 190, pm.GOOD: 205, pm.WATERED: 215,
    pm.MORE: 200, pm.ENOUGH: 200, pm.SOGGY: 200,
}


def pitch(y, sr):
    """Rough middle pitch of the voice (Hz)."""
    n, found = int(0.04 * sr), []
    low, high = int(sr / 600), int(sr / 75)
    for i in range(0, len(y) - n, n // 2):
        w = y[i:i + n] - y[i:i + n].mean()
        if np.sqrt((w ** 2).mean()) < 0.03:
            continue
        a = np.correlate(w, w, "full")[n - 1:]
        k = low + a[low:high].argmax()
        if a[k] > 0.5 * a[0]:
            found.append(sr / k)
    return float(np.median(found)) if found else 0.0


def save(path, y, sr):
    """Cut the silence at both ends and make every file equally loud."""
    loud = np.flatnonzero(np.abs(y) > 0.02)
    pad = int(0.05 * sr)
    y = y[max(0, loud[0] - pad):loud[-1] + 3 * pad]
    y = y / np.abs(y).max() * 0.8
    path.parent.mkdir(exist_ok=True)
    wavfile.write(path, sr, (y * 32767).astype(np.int16))


def main():
    todo = [(mood, line) for mood, lines in pm.LINES.items() for line in lines
            if not pm.voice_file(line).exists()]
    print(f"{len(todo)} lines to make")
    if not todo:
        return
    model = load_model(MODEL)
    for mood, line in todo:
        feeling, target = pm.FEELINGS[mood], PITCH[mood]
        takes = []
        for _ in range(TAKES):
            parts = list(model.generate_voice_design(text=line, language="English", instruct=pm.VOICE_INSTRUCTION + feeling))
            sr = parts[0].sample_rate
            y = np.concatenate([np.array(p.audio, dtype=np.float32) for p in parts])
            takes.append((abs(pitch(y, sr) - target), pitch(y, sr), y))
        _, hz, y = min(takes, key=lambda t: t[0])
        save(pm.voice_file(line), y, sr)
        print(f"{mood:15} {hz:4.0f} Hz  {len(y) / sr:.1f}s  {line}")


if __name__ == "__main__":
    main()
