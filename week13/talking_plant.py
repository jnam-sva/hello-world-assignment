#!/usr/bin/env python3
"""
Talking Plant — stage 1: terminal + browser screen.

Open http://localhost:8000 for the screen (a p5.js sketch in web/), or type a letter in the terminal and press Enter:
  w  water the plant
  n  next day (the soil dries)
  s  show the state and moisture
  q  quit

When the plant's state changes, and on every dry day, the plant speaks:
  - in the four basic states, a local LLM (LM Studio) writes a new line from the facts, using prompt v4 (chic persona)
    in experiments/llm-test.md. Python checks the line, and the voice model (Qwen3-TTS) speaks it.
  - in the other moments, or when the LLM line fails a check, it says one of my fallback lines.
    Their voice files are in voices/ (made with make_voices.py). A line without a file is read by macOS `say`.
The moisture is SIMULATED (no sensor). The state rules come from my Arduino sketch plant_sensor.ino (kept out of this repository); my changes are marked.

Run (full):          lms server start
                     ~/plant-voice-test/.venv/bin/python talking_plant.py
Run (my lines only): python3 talking_plant.py      (no LM Studio or voice model needed)
"""

import json
import os
import queue
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
VOICE_DIR = HERE / "voices"
WEB_DIR = HERE / "web"
WEB_PORT = 8000          # the screen: http://localhost:8000 (only this Mac can open it)

# ★ Simulation — my decisions (Dec 1). Simulated moisture, not a sensor.
START_MOISTURE = 40     # % when the program starts (Dry, so the first action is clear)
WATER_ADD = 20          # one watering raises the settled moisture by this much
WATER_OVERSHOOT = 10    # right after watering it reads this much higher...
DRAIN_S = 30            # ...and drains down to the settled value over 30 s (like real soil)
DAY_LOSS = 10           # "next day" lowers the moisture by this much
POUR_RATE = 10          # pouring on the screen: +10% per second held (2 s = one watering), ✎ draft
MAX_POUR_S = 15         # stop pouring by itself after 15 s (if the screen never says "stop")

# ★ State rules — from plant_sensor.ino (my Physical Computing project, not in this repository); changes are marked
DRY_MAX = 52            # Dry below 49 (52 - MARGIN), back to Good at 55 (52 + MARGIN)
WET_MIN = 80            # Soggy at 83 (80 + MARGIN), back to Good below 77 (80 - MARGIN)
MARGIN = 3
WATER_JUMP = 8          # a rise of 8% or more within 3 s = "just watered"
START_READING_S = 5     # Reading at startup (Arduino: 8 s; I shortened it to 5 s)
WATER_READING_S = 3     # Reading after watering, before Just watered
CELEBRATE_S = 10        # Just watered lasts at least 10 s
SETTLE_S = 15           # then wait 15 s before Soggy can appear (Arduino: 30 s; my change)
                        # still 83% or more while waiting = stay Just watered, quietly (Arduino: Good; my change)
SOGGY_HOLD_S = 10       # Soggy only if moisture stays at 83% or more for 10 s

ANGRY_DAY = 3           # still Dry on the 3rd day = angry lines (my decision)

DRY, GOOD, WATERED, SOGGY, READING = "Dry", "Good", "Just watered", "Soggy", "Reading"
# Not states: these only pick which lines to use
DRY_DAYS = "Dry for days"
MORE = "Thanks, more"        # watered, but the soil will still be Dry
ENOUGH = "Thanks, enough"    # watered when the soil was already very wet, but not full

# ★ LLM — decided Dec 6 (experiments/llm-test.md): prompt v4 (chic, was v2) for the four basic states, my lines for the rest
LLM_PORT = 1234         # LM Studio's usual port; the real one is asked from `lms server status` at start
LLM_MODEL = "qwen2.5-1.5b-instruct"
PROMPT_FILE = HERE / "experiments" / "llm-test.md"
PROMPT_VERSION = "v4"
LLM_TIMEOUT_S = 5       # no reply within 5 s = my line
BANNED = ["sun", "sunny", "sunlight", "sunshine", "rain", "rainy", "raining", "weather",
          "season", "seasons", "spring", "summer", "autumn", "winter", "snow", "cloud", "clouds", "cloudy"]

# ★ Voice — my choice (Dec 3, experiments/voice-test.md). The same for my lines and the LLM's lines.
VOICE_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit"
VOICE_INSTRUCTION = "A chic, nonchalant young woman in her twenties, with a cool, low, slightly bored voice, "

# My fallback lines (experiments/llm-test.md, "Fallback lines").
LINES = {   # chic, nonchalant woman (Dec 6)
    DRY: [
        "I'm kind of thirsty, just so you know.",
        "My soil's getting dry. Not a big deal. Yet.",
        "Water would be nice. Whenever you're ready.",
    ],
    DRY_DAYS: [
        "Seriously? My soil is bone dry. Water me.",
        "Still nothing? Wow. I'm not asking again.",
        "Days without water. Cool. Really cool.",
    ],
    GOOD: [
        "I'm good. Actually, really good. Don't touch anything.",
        "Soil's perfect. I'm not going to make a big deal of it.",
        "This is nice. I could get used to this.",
    ],
    WATERED: [
        "Oh, water. Nice. Thanks, I guess.",
        "Okay, that hits the spot. Thanks.",
        "Finally. Mm, that's better.",
    ],
    MORE: [
        "Thanks. Better. But I'm still thirsty, so keep going.",
        "That helped. Don't stop there, though.",
        "Okay, not bad. I could use a little more.",
    ],
    ENOUGH: [
        "Thanks, but I'm good. You can stop.",
        "Cute. But I'm already full.",
        "Appreciate it. That's plenty, though.",
    ],
    SOGGY: [
        "Okay, too much. My roots are drowning here.",
        "Too much water. My roots are soggy. Great.",
        "Stop. I'm soaking. This is not cute.",
    ],
}
LLM_STATES = [DRY, GOOD, WATERED, SOGGY]   # the LLM speaks only in these (not in DRY_DAYS, MORE, ENOUGH)

# How each group of lines should sound (added to VOICE_INSTRUCTION). Drafts by Claude (✎ confirm).
FEELINGS = {   # chic persona (Dec 6); Dry, Dry for days and Just watered come from the voice test
    DRY:      "thirsty, but with a flat, unimpressed tone.",
    DRY_DAYS: "annoyed and sharp, cold rather than loud.",
    GOOD:     "content and relaxed, cool and unbothered.",
    WATERED:  "pleased, with a small, cool smile in her voice.",
    MORE:     "a little relieved, but still thirsty, dry and matter-of-fact.",
    ENOUGH:   "politely unimpressed, a little too full.",
    SOGGY:    "irritated and uncomfortable, flat and sarcastic.",
}


class Plant:
    """Simulated soil + the Arduino state rules. `now` is time in seconds."""

    def __init__(self, now):
        self.start = now
        self.day = 1
        self.dry_days = 0               # days in a row in Dry (1 = the day it became Dry)
        # Simulated soil
        self.settled = START_MOISTURE   # where the moisture ends up
        self.peak = START_MOISTURE      # reading right after watering
        self.quiet = False              # True = the next state change is shown but not spoken
        self.plenty = False             # True = already very wet when it was last watered
        self.before_water = START_MOISTURE  # moisture just before the last watering (a fact for the LLM)
        self.drain_start = None         # when draining began (None = not draining)
        self.m = START_MOISTURE         # current moisture reading (%)
        self.pouring = False            # True while the person holds the watering can over the pot
        self.pour_began = self.last_pour = now
        self.poured = 0                 # how much this pour has added (%)
        # State (same variables as the Arduino sketch)
        self.base = GOOD                # soil state: Dry / Good / Soggy
        self.state = READING            # state the person sees and hears
        self.reading_end = now + START_READING_S
        self.watered_next = False
        self.settle_until = now         # no Soggy before this time
        self.high_since = None          # when moisture went to 83% or more
        self.celebrate_start = 0
        self.waiting = False            # Just watered is over, but the soil is still very wet
        self.history = [self.m] * 6     # moisture for the last 3 s (one sample every 0.5 s)
        self.hist_i = 0
        self.last_hist = now
        self._update_base(now)

    # ---------- simulated soil ----------
    def moisture_at(self, now):
        if self.pouring:
            return self.peak
        if self.drain_start is None:
            return self.settled
        left = 1 - (now - self.drain_start) / DRAIN_S
        if left <= 0:
            self.drain_start = None
            return self.settled
        return self.settled + (self.peak - self.settled) * left

    def too_full(self):
        """True when the soil is at 100% and the plant is done saying thank you: more water is too much."""
        return self.settled >= 100 and (self.state == SOGGY or self.waiting)

    def water(self, now):
        """Every watering gets a reaction (my decision, Dec 6): Reading, then a Just watered line.
        The one exception is a full pot, where main() says a Soggy line instead."""
        full = self.too_full()
        self.before_water = round(self.moisture_at(now))
        self.plenty = self.state == SOGGY or self.settled >= WET_MIN + MARGIN
        if not full:
            self._start_watered(now)    # the Arduino notices a sudden rise; here we know the plant was watered,
                                        # so watering while it is already saying thanks is not missed
        self.settled = min(100, self.settled + WATER_ADD)
        self.peak = min(100, self.settled + WATER_OVERSHOOT)
        self.drain_start = now
        return full

    def pour_start(self, now):
        """Start pouring (the screen). Like water(), but the amount grows while the can is held.
        Returns True if the pot is already full (no pouring; main() says a Soggy line)."""
        if self.pouring:
            return False
        if self.too_full():
            return True
        self.before_water = round(self.moisture_at(now))
        self.plenty = self.state == SOGGY or self.settled >= WET_MIN + MARGIN
        self._start_watered(now)
        self.peak = self.moisture_at(now)
        self.drain_start = None
        self.pouring, self.pour_began, self.last_pour, self.poured = True, now, now, 0
        return False

    def _pour(self, now):
        """While pouring: the settled moisture rises by POUR_RATE per second, and the reading rises a bit more
        (the same overshoot as one watering: +10 on top of +20). It stays Reading until the pouring stops."""
        add = POUR_RATE * (now - self.last_pour)
        self.last_pour = now
        room = 100 - self.settled
        add = min(add, room)
        self.settled += add
        self.poured += add
        self.peak = min(100, max(self.peak, self.settled + self.poured * WATER_OVERSHOOT / WATER_ADD))
        self.reading_end = now + WATER_READING_S
        self.settle_until = now + WATER_READING_S + CELEBRATE_S + SETTLE_S

    def pour_stop(self, now):
        """Stop pouring. The extra water drains over DRAIN_S, and the plant reacts 3 s later."""
        if not self.pouring:
            return None
        self._pour(now)
        self.pouring = False
        self.settled = round(self.settled)
        self.drain_start = now
        return round(self.poured)

    def next_day(self, now):
        self.day += 1
        self.settled = max(0, self.settled - DAY_LOSS)
        self.drain_start = None         # a day later, the water has long drained
        self.m = self.settled
        self._reset_history()           # so watering right after "next day" is noticed at once
        if self.state == DRY:
            self.dry_days += 1

    def mood(self):
        """Which group of lines fits now."""
        if self.state == DRY and self.dry_days >= ANGRY_DAY:
            return DRY_DAYS
        if self.state == WATERED and self.plenty:
            return ENOUGH
        if self.state == WATERED and (self.base == DRY or self.settled < DRY_MAX - MARGIN):
            return MORE
        return self.state

    def facts(self):
        """The facts for the LLM, in the same form as the fact sets in experiments/llm-test.md."""
        if self.state == WATERED:
            moisture = f"{self.m}%, up from {self.before_water}% within the last 3 seconds"
        else:
            moisture = f"{self.m}%"
        if self.state == DRY:
            time_in = "less than a day" if self.dry_days <= 1 else f"{self.dry_days} days"
        else:
            time_in = "a few seconds"
        return (f"Facts:\n- state: {self.state}\n- moisture: {moisture}\n"
                f"- time in this state: {time_in}\nSay one sentence as the plant.")

    # ---------- state rules (ported from plant_sensor.ino) ----------
    def _soggy_confirmed(self, now):
        if self.m >= WET_MIN + MARGIN:
            if self.high_since is None:
                self.high_since = now
        else:
            self.high_since = None
        settled = now >= self.settle_until
        held = self.high_since is not None and now - self.high_since >= SOGGY_HOLD_S
        return settled and held

    def _update_base(self, now):
        soggy = self._soggy_confirmed(now)
        if self.state == READING or (self.state == WATERED and not self.waiting):
            soggy = False
        if self.base == DRY:
            if self.m >= DRY_MAX + MARGIN:
                self.base = GOOD
        elif self.base == SOGGY:
            if self.m < WET_MIN - MARGIN:
                self.base = GOOD
        else:
            if self.m < DRY_MAX - MARGIN:
                self.base = DRY
            elif soggy:
                self.base = SOGGY

    def _reset_history(self):
        self.history = [self.m] * 6

    def _just_watered(self):
        oldest = self.history[self.hist_i]
        return self.m - oldest >= WATER_JUMP

    def _start_watered(self, now):
        self.state = READING
        self.reading_end = now + WATER_READING_S
        self.watered_next = True
        self.waiting = False
        self.settle_until = now + WATER_READING_S + CELEBRATE_S + SETTLE_S
        self.high_since = None
        if self.base == SOGGY:
            self.base = GOOD
        self._reset_history()

    def tick(self, now):
        """Run every 0.1 s. Returns True when the state changed."""
        if self.pouring:
            self._pour(now)
        self.m = round(self.moisture_at(now))
        before = self.state
        self._update_base(now)

        if self.state == READING:
            if now >= self.reading_end:
                if self.watered_next:
                    self.state = WATERED
                    self.celebrate_start = now
                    self.watered_next = False
                else:
                    self.state = self.base
                self._reset_history()
        elif self.state == WATERED:
            if now - self.celebrate_start >= CELEBRATE_S:
                if not self.waiting:
                    self.waiting = True
                    self.settle_until = now + SETTLE_S
                    self.high_since = None
                very_wet = self.m >= WET_MIN + MARGIN
                if self._just_watered():
                    self._start_watered(now)     # watered again: don't say a Good line in between
                elif self.base == SOGGY or not very_wet:
                    self.waiting = False
                    self.state = self.base
                    # still Dry: the "thanks, but I need more" line already said so (my decision, Dec 6)
                    self.quiet = self.state == DRY
        elif self._just_watered():
            self._start_watered(now)
        else:
            self.state = self.base

        if now - self.last_hist >= 0.5:
            self.last_hist = now
            self.history[self.hist_i] = self.m
            self.hist_i = (self.hist_i + 1) % 6

        if self.state != DRY:
            self.dry_days = 0
        elif before != DRY:
            self.dry_days = 1
        return self.state != before


last_line = {}   # the line each group said last time


def pick_line(mood):
    """A random line from the group, but never the same as the last one it said (decided Dec 6)."""
    choices = [line for line in LINES[mood] if line != last_line.get(mood)]
    line = random.choice(choices)
    last_line[mood] = line
    return line


def voice_file(line):
    """The voice file for a line is named after its words, so a changed line never plays old audio."""
    words = re.sub(r"[^a-z0-9]+", "-", line.lower().replace("'", "")).strip("-")
    return VOICE_DIR / f"{words}.wav"


class Voice:
    """Plays the line's voice file, or reads it with macOS `say`. A new line stops the one still speaking."""

    def __init__(self):
        self.can_play = shutil.which("afplay") is not None
        self.can_say = shutil.which("say") is not None
        self.ok = self.can_play or self.can_say
        self.proc = None

    def speak(self, line):
        self.stop()
        if self.can_play and voice_file(line).exists():
            self.proc = subprocess.Popen(["afplay", str(voice_file(line))])
        elif self.can_say:
            self.proc = subprocess.Popen(["say", line])

    def play(self, path):
        self.stop()
        if self.can_play:
            self.proc = subprocess.Popen(["afplay", str(path)])

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()


# ---------- the LLM's line ----------
def read_prompt():
    """The prompt (PROMPT_VERSION), read from experiments/llm-test.md so the program uses exactly the prompt I tested."""
    try:
        text = PROMPT_FILE.read_text()
        block = text[text.index(f"## System prompt — {PROMPT_VERSION}"):]
        block = block[block.index("```text\n") + 8:]
        return block[:block.index("\n```")]
    except (OSError, ValueError):
        return None


def llm_url():
    """LM Studio's local server on this laptop. Its port can differ (on my laptop it is 1235)."""
    port = LLM_PORT
    try:
        status = subprocess.run(["lms", "server", "status"], capture_output=True, text=True, timeout=5)
        found = re.search(r"port (\d+)", status.stdout + status.stderr)
        if found:
            port = int(found.group(1))
    except (OSError, subprocess.SubprocessError):
        pass
    return f"http://localhost:{port}/v1/chat/completions"


def ask_llm(url, prompt, facts):
    """Ask LM Studio once. Returns the reply, or raises an error (server off, too slow...)."""
    body = json.dumps({"model": LLM_MODEL, "max_tokens": 60, "messages": [
        {"role": "system", "content": prompt}, {"role": "user", "content": facts}]}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_S) as reply:
        return json.load(reply)["choices"][0]["message"]["content"]


def check_line(line):
    """The checks I decided after the experiment. Returns the reason it fails, or None if it passes."""
    if not line:
        return "no reply"
    if re.search(r"[0-9]", line):
        return "has a number"
    words = re.findall(r"[a-z]+", line.lower())
    banned = [w for w in words if w in BANNED]
    if banned:
        return f"made up '{banned[0]}'"
    if " ".join(words) in [s.lower() for s in LLM_STATES]:
        return "only a state name"
    return None


class Speaker:
    """Speaks in the background, so the clock and the keys never wait for the LLM or the voice model.
    Only the newest request is spoken: if the state changes while a line is being made, the old one is dropped."""

    def __init__(self, voice, stamp):
        self.voice = voice
        self.stamp = stamp
        self.prompt = read_prompt()
        self.url = llm_url()
        self.latest = 0
        self.jobs = queue.Queue()
        self.tts = None
        self.ready = threading.Event()   # the voice model is loaded (or failed to load)
        self.note = "voice model loading"
        self.last_file = None
        self.shown = {"id": 0, "line": "", "source": ""}   # the last line, for the screen
        threading.Thread(target=self._work, daemon=True).start()

    def cancel(self):
        self.latest += 1

    def say(self, mood, label, facts, llm=True):
        """mood picks my lines; facts go to the LLM (only in the four basic states)."""
        self.latest += 1
        if not llm or mood not in LLM_STATES:
            return self._my_line(mood, label, None)
        if self.prompt is None:
            return self._my_line(mood, label, f"prompt {PROMPT_VERSION} not found")
        if not self.ready.is_set() or self.tts is None:
            return self._my_line(mood, label, self.note)
        self.jobs.put((self.latest, mood, label, facts))

    def _my_line(self, mood, label, why):
        line = pick_line(mood)
        source = "my line" + (f" ({why})" if why else "")
        print(f'{self.stamp()} {label} → "{line}"   [{source}]')
        self._show(line, "my line")
        self.voice.speak(line)

    def _work(self):
        try:
            from mlx_audio.tts.utils import load_model   # only in ~/plant-voice-test/.venv
            os.environ.setdefault("HF_HUB_OFFLINE", "1")   # use the model on this laptop; never download
            self.tts = load_model(VOICE_MODEL)
            self.note = ""
        except Exception as error:                     # not installed, or the model is missing
            self.note = f"no voice model: {type(error).__name__}"
        self.ready.set()
        while True:
            job, mood, label, facts = self.jobs.get()
            if job != self.latest:
                continue
            started = time.monotonic()
            try:
                line = ask_llm(self.url, self.prompt, facts).strip().strip('"').strip()
                why = check_line(line)
            except Exception as error:                 # server off, model not loaded, too slow...
                line, why = "", f"LLM: {type(error).__name__}"
            if job != self.latest:
                continue
            if why:
                self._my_line(mood, label, why)
                continue
            asked = time.monotonic() - started
            path = self._make_voice(line, mood)
            if job != self.latest:
                continue
            print(f'{self.stamp()} {label} → "{line}"   [LLM, {asked:.1f} s + voice {time.monotonic() - started - asked:.1f} s]')
            self._show(line, "LLM")
            self.voice.play(path)

    def _show(self, line, source):
        self.shown = {"id": self.shown["id"] + 1, "line": line, "source": source}

    def _make_voice(self, line, mood):
        import numpy as np
        from scipy.io import wavfile
        parts = list(self.tts.generate_voice_design(
            text=line, language="English", instruct=VOICE_INSTRUCTION + FEELINGS[mood]))
        audio = np.concatenate([np.array(p.audio, dtype=np.float32) for p in parts])
        audio = audio / max(float(np.abs(audio).max()), 1e-6) * 0.8
        if self.last_file:
            Path(self.last_file).unlink(missing_ok=True)
        handle, self.last_file = tempfile.mkstemp(prefix="plant-line-", suffix=".wav")
        os.close(handle)
        wavfile.write(self.last_file, parts[0].sample_rate, (audio * 32767).astype(np.int16))
        return self.last_file


def main():
    lock = threading.Lock()
    stop = threading.Event()
    plant = Plant(time.monotonic())
    voice = Voice()

    def stamp(now=None):
        now = time.monotonic() if now is None else now
        return f"[{now - plant.start:5.1f}s · day {plant.day}]"

    speaker = Speaker(voice, stamp)

    def announce(now):
        if plant.state == READING:
            speaker.cancel()                     # a line still being made is no longer wanted
            print(f"{stamp(now)} Reading...")
            return
        if plant.quiet:
            plant.quiet = False
            speaker.cancel()
            print(f"{stamp(now)} {plant.state} · moisture {plant.m}% (quiet: it already asked for more)")
            return
        say_line(now, plant.mood(), plant.state)

    def say_line(now, mood, label, llm=True):
        speaker.say(mood, f"{label} · moisture {plant.m}%", plant.facts(), llm)

    def water(now):
        before = plant.state
        too_full = plant.water(now)
        print(f"{stamp(now)} You water the plant. Moisture {round(plant.moisture_at(now))}%, "
              f"settles to {plant.settled}% in {DRAIN_S} s.")
        if plant.state != before:
            announce(now)
        if too_full:
            say_line(now, SOGGY, "Already full", llm=False)       # moisture can't rise, so no state change: ask to stop

    def pour_start(now):
        before = plant.state
        if plant.pour_start(now):
            say_line(now, SOGGY, "Already full", llm=False)
            return
        print(f"{stamp(now)} You start pouring.")
        if plant.state != before:
            announce(now)

    def pour_stop(now):
        poured = plant.pour_stop(now)
        if poured is not None:
            print(f"{stamp(now)} You stop pouring: +{poured}%. Moisture {round(plant.moisture_at(now))}%, "
                  f"settles to {plant.settled}% in {DRAIN_S} s.")

    def next_day(now):
        plant.next_day(now)
        print(f"{stamp(now)} A day passes. Moisture {plant.settled}%.")
        if plant.state == DRY:
            say_line(now, plant.mood(), f"Dry, day {plant.dry_days}")

    def status(now):
        """What the screen shows."""
        return {"state": plant.state, "moisture": round(plant.moisture_at(now)), "day": plant.day,
                "dry_days": plant.dry_days, "pouring": plant.pouring, **speaker.shown}

    class Screen(SimpleHTTPRequestHandler):
        """Serves web/ and answers the sketch: GET /state, POST /water, POST /next."""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(WEB_DIR), **kwargs)

        def do_GET(self):
            if self.path == "/state":
                with lock:
                    return self._json(status(time.monotonic()))
            super().do_GET()

        def do_POST(self):
            if self.path.startswith("/say?state="):
                return self._say(self.path.split("=", 1)[1])
            actions = {"/water": water, "/next": next_day, "/pour/start": pour_start, "/pour/stop": pour_stop}
            if self.path not in actions:
                return self.send_error(404)
            with lock:
                now = time.monotonic()
                actions[self.path](now)
                self._json(status(now))

        def _say(self, number):
            """The doorbell from my Plant Mood sketch: its sound for this state has played, now say one of my lines.
            Numbers as in the Arduino sketch: 0 Dry, 1 Good, 2 Just watered, 3 Soggy. My lines only, no LLM (yet)."""
            states = {"0": DRY, "1": GOOD, "2": WATERED, "3": SOGGY}
            if number not in states:
                return self.send_error(400, "state must be 0, 1, 2 or 3")
            with lock:
                now = time.monotonic()
                print(f"{stamp(now)} Plant Mood rang: {states[number]}")
                say_line(now, states[number], f"Plant Mood · {states[number]}", llm=False)
                self._json({"said": states[number]})

        def _json(self, data):
            body = json.dumps(data).encode()
            self.send_response(200)
            # let my Plant Mood sketch in the p5 web editor read this reply (its preview runs on this site)
            self.send_header("Access-Control-Allow-Origin", "https://preview.p5js.org")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):    # keep the terminal for the plant
            pass

    def clock():
        while not stop.is_set():
            with lock:
                now = time.monotonic()
                if plant.pouring and now - plant.pour_began >= MAX_POUR_S:
                    pour_stop(now)                   # the screen never said stop
                if plant.tick(now):
                    announce(now)
            time.sleep(0.1)

    print("Talking Plant — stage 1. Moisture is simulated.")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", WEB_PORT), Screen)   # 127.0.0.1: only this Mac
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"Screen: open http://localhost:{WEB_PORT} in a browser.")
    except OSError as error:
        print(f"Note: the screen could not start on port {WEB_PORT} ({error.strerror}); the terminal still works.")
    print("Or type w (water), n (next day), s (status) or q (quit), then press Enter.")
    if not voice.ok:
        print("Note: no macOS voice was found, so the lines are only printed.")
    if speaker.prompt is None:
        print(f"Note: prompt {PROMPT_VERSION} was not found in experiments/llm-test.md, so the plant uses only my lines.")
    with lock:
        announce(time.monotonic())               # starts with "Reading..."
    threading.Thread(target=clock, daemon=True).start()

    try:
        while True:
            cmd = input().strip().lower()
            with lock:
                now = time.monotonic()
                if cmd == "w":
                    water(now)
                elif cmd == "n":
                    next_day(now)
                elif cmd == "s":
                    print(f"{stamp(now)} {plant.state} · moisture {plant.m}%")
                elif cmd == "q":
                    break
                elif cmd:
                    print("Type w, n, s or q, then press Enter.")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        stop.set()
        voice.stop()
        print("Bye.")


if __name__ == "__main__":
    main()
