"""Tiny pet sounds, made from sine waves. Nothing is downloaded."""
import array
import math
import os
import shutil
import subprocess
import wave

RATE = 22050
# Each sound is a few notes: (start Hz, end Hz, seconds, wobble, buzz), with None for a pause.
VOICES = {
    "dog": [(420, 260, 0.09, 0, 0.5), None, (440, 250, 0.11, 0, 0.5)],
    "cat": [(620, 880, 0.14, 6, 0.3), (880, 560, 0.24, 6, 0.3)],
    "bunny": [(1100, 1350, 0.06, 0, 0.1), None, (1200, 1500, 0.07, 0, 0.1)],
    "fox": [(700, 1050, 0.09, 0, 0.4), None, (760, 1000, 0.11, 8, 0.4)],
    "penguin": [(360, 430, 0.12, 22, 0.6), (430, 330, 0.14, 22, 0.6)],
    "frog": [(210, 260, 0.11, 34, 0.7), None, (220, 300, 0.14, 34, 0.7)],
    "panda": [(330, 420, 0.16, 12, 0.3), (420, 340, 0.14, 12, 0.3)],
    "redpanda": [(900, 700, 0.08, 14, 0.2), (720, 960, 0.12, 14, 0.2)],
    "hamster": [(1600, 1900, 0.05, 0, 0.1), None, (1700, 2000, 0.05, 0, 0.1), None, (1650, 2050, 0.06, 0, 0.1)],
    "owl": [(390, 370, 0.16, 4, 0.05), None, (400, 350, 0.32, 4, 0.05)],
    "monkey": [(720, 1020, 0.07, 0, 0.35), None, (780, 1120, 0.07, 0, 0.35), None, (740, 1180, 0.11, 10, 0.35)],
    "turtle": [(300, 340, 0.12, 0, 0.1), None, (340, 420, 0.14, 0, 0.1)],
}
PLAYER = next((p for p in ("pw-play", "paplay", "aplay") if shutil.which(p)), None)


def make(pet, path, volume=0.13):
    out, phase = array.array("h"), 0.0
    for note in VOICES[pet]:
        if note is None:
            out.extend([0] * int(RATE * 0.06))
            continue
        a, b, seconds, wobble, buzz = note
        n = int(RATE * seconds)
        for i in range(n):
            t = i / n
            f = (a + (b - a) * t) * (1 + (0.04 * math.sin(i / RATE * wobble * math.tau) if wobble else 0))
            phase += math.tau * f / RATE
            v = math.sin(phase) + buzz * 0.5 * math.sin(2 * phase) + buzz * 0.25 * math.sin(3 * phase)
            fade = min(1, i / (RATE * 0.012), (n - i) / (RATE * 0.04))       # no clicks
            out.append(int(32767 * volume * fade * v / (1 + 0.75 * buzz)))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(out.tobytes())


def play(pet, folder):
    """Play a pet's sound without waiting for it."""
    if not PLAYER:
        return
    path = os.path.join(folder, pet + ".wav")
    try:
        if not os.path.exists(path):
            make(pet, path)
        subprocess.Popen([PLAYER, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print("couldn't play a sound:", e)
