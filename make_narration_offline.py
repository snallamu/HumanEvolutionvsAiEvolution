#!/usr/bin/env python3
"""make_narration_offline.py - Narration with Windows built-in voices (SAPI5)."""
import subprocess
import pyttsx3

RATE = 150  # words per minute (lower = slower)

LINES = {
    "narr_03": "But failure was not the end. It was the first lesson.",
    "narr_04": "Persistence turned a spark into a lasting flame.",
    "narr_05": "Strength was not enough. They needed a plan.",
    "narr_06": "Together, they learned to predict, plan and work as one.",
    "narr_07": "Some problems cannot be solved by working harder.",
    "narr_08": "Then came a different question.",
    "narr_09": "One idea, and the world began to move.",
    "narr_11": "Every discovery built on the one before.",
    "narr_B1": "Ten thousand years ago, we learned to grow our food.",
    "narr_B2": "Writing gave memory to the world.",
    "narr_B3": "Printing put knowledge into every hand.",
    "narr_B4": "Machines arrived, and people adapted.",
    "narr_B5": "Electric light turned night into day.",
    "narr_B6": "Voices began to travel across the world.",
    "narr_B7": "Computers learned to calculate faster than any of us.",
    "narr_B8": "More information than any mind could hold.",
    "narr_10": "And so, the machine began to learn.",
}

engine = pyttsx3.init()
voices = engine.getProperty("voices")
for i, v in enumerate(voices):
    print(i, v.name)          # run once to see which voices you have
engine.setProperty("voice", voices[0].id)   # change the index to pick another voice
engine.setProperty("rate", RATE)

for name, text in LINES.items():
    engine.save_to_file(text, f"{name}.wav")
engine.runAndWait()

for name in LINES:
    subprocess.run(["ffmpeg", "-y", "-i", f"{name}.wav",
                    "-ar", "48000", "-b:a", "192k", f"{name}.mp3"], check=True)
print("Done.")