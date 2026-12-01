# Human Evolution x AI Evolution: Audio and Final Video Pipeline

Steps to turn the Google Flow clips into one finished video with music, narration and no logo.

Working folder: `D:\MyApps\MergeMP3`

```powershell
cd D:\MyApps\MergeMP3
```

---

## 1. Requirements

- Windows PowerShell
- [FFmpeg](https://ffmpeg.org) 4.4 or newer on PATH (`winget install ffmpeg`), check with `ffmpeg -version`
- Python 3 (no extra pip packages needed for the mixing scripts)

## 2. Files in the folder

| File | Where it comes from |
|---|---|
| `full_video_clean.mp4` | The joined Flow clips, already cropped/zoomed |
| `part1.mp3`, `part2.mp3` | Music generated in Flow Music (Lyria) |
| `cues.json` | Music volume cues (optional, see Appendix A) |
| `narr_03.mp3` ... `narr_10.mp3` (17 files) | Narration voice files (see Step 5) |
| `mix_bgm_cues.py` | Music mixing script with ducking |
| `add_narration.py` | Narration overlay script |
| `make_narration_json.py` | Writes `narration.json` (see Appendix B) |

---

## 3. Pipeline overview

```
part1.mp3 + part2.mp3  --(Step 4)-->  bgm_full.mp3 ----------------------+
                                                                          |
full_video_clean.mp4 --(Step 6, delogo)--> full_video_nologo.mp4 --+      |
                                                                   v      v
                                              (Step 7) final.mp4  <-- music mix
                                                                   |
narr_*.mp3 + narration.json ---------------(Step 8)---------------> final_narrated.mp4
```

---

## 4. Join the clips (only if still separate)

```powershell
# list every clip in order, one line each
@"
file 'scene01.mp4'
file 'scene02.mp4'
"@ | Set-Content -Encoding ascii list.txt

ffmpeg -f concat -safe 0 -i list.txt -c copy full_video.mp4
```

If the clips have different codecs or frame rates and the joins glitch, re-encode instead of `-c copy`:

```powershell
ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -crf 18 -c:a aac full_video.mp4
```

## 5. Music: generate and merge

### 5a. Generate in Flow Music (Lyria)

Make two parts of about 105 seconds each, instrumental, no vocals, bright and inventive (major key, marimba, kalimba, pizzicato strings, piano, soft synth). Part 2 starts with:
`Continue from the previous section, same five-note melody, same key and tempo.`
Download them as `part1.mp3` and `part2.mp3`.

### 5b. Merge with a crossfade

```powershell
ffmpeg -y -i part1.mp3 -i part2.mp3 -filter_complex "acrossfade=d=3:c1=tri:c2=tri" -b:a 256k bgm_full.mp3
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 bgm_full.mp3
```

The result should be at least as long as your video. If the two parts need an exact total length with a hard cut, use:

```powershell
ffmpeg -y -i part1.mp3 -i part2.mp3 -filter_complex "[0:a][1:a]concat=n=2:v=0:a=1" -b:a 256k bgm_full.mp3
```

Optional, even out loudness between the parts:

```powershell
ffmpeg -y -i bgm_full.mp3 -af loudnorm=I=-16:TP=-1.5:LRA=11 -b:a 256k bgm_full.tmp.mp3
Move-Item -Force bgm_full.tmp.mp3 bgm_full.mp3
```

## 6. Narration voice files

Generate one MP3 per line, all with the same voice and settings. Names must match `narration.json`.

Options:

- Offline Windows voices (robotic, fine for timing tests): the PowerShell `System.Speech` script or `pyttsx3`
- Better quality: Gemini TTS in Google AI Studio, ElevenLabs, or Google Cloud Text-to-Speech
- `edge-tts` is unofficial and may return a 403 error; run `python -m pip install -U edge-tts` and retry, or switch to another option

Direction for the voice:
`Calm, warm documentary narrator, slow and thoughtful, about 150 words per minute, gentle wonder, same voice for every line.`

The 17 lines are listed in Appendix B.

## 7. Remove the logo

The four-pointed star is in the bottom-right corner. Numbers below assume 1920x1080. If your video is a different size, scale them by width/1920 and height/1080.

Check the box on one frame first:

```powershell
ffmpeg -ss 26 -i full_video_clean.mp4 -vf "delogo=x=1695:y=962:w=95:h=100:show=1" -frames:v 1 -y test.png
start test.png
```

The star must be fully inside the rectangle. Then run the full fix (the only slow step):

```powershell
ffmpeg -y -i full_video_clean.mp4 -vf "delogo=x=1695:y=962:w=95:h=100" -c:v libx264 -crf 18 -preset slow -c:a copy full_video_nologo.mp4
```

Alternative: crop and zoom instead of `delogo`:

```powershell
ffmpeg -i full_video.mp4 -vf "crop=iw:ih-80:0:0,scale=1920:1080" -c:v libx264 -crf 18 -preset slow -c:a copy full_video_clean.mp4
```

Note: this removes the visible logo only. It does not (and should not) remove the invisible SynthID watermark. Label the video as AI-generated when you publish.

## 8. Mix the music (with dialogue ducking)

```powershell
python mix_bgm_cues.py full_video_nologo.mp4 bgm_full.mp3 final.mp4 --cues cues.json
```

Arguments are always in this order: `video music output`, then options.

Without a cues file (flat level for a first test):

```powershell
python mix_bgm_cues.py full_video_nologo.mp4 bgm_full.mp3 final.mp4 --music-db -16
```

Useful options:

| Option | Effect |
|---|---|
| `--music-db -18` | Quieter music (use `-10` for louder) |
| `--duck-ratio 10` | Music dips more under dialogue |
| `--duck-threshold 0.02` | Ducking triggers on quieter sounds |
| `--music-start 2` | Music starts 2 seconds in |
| `--fade-out 6` | Longer fade at the end |

## 9. Add the narration

```powershell
python make_narration_json.py
python add_narration.py final.mp4 narration.json final_narrated.mp4
```

`final_narrated.mp4` is the finished video.

## 10. Check the result

```powershell
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 final_narrated.mp4
start final_narrated.mp4
```

Watch once with headphones:

1. Music never covers dialogue or narration.
2. Each narration line lands in a gap, not over a spoken line.
3. The 2 seconds of silence at the end of the bridge (B8 into Scene 10) are silent.
4. The lower-right corner has no smudge, especially in fire scenes.
5. The music fades out with the end of the video.

## 11. Run everything at once

Save as `run_all.ps1` and run `.\run_all.ps1`:

```powershell
cd D:\MyApps\MergeMP3
$ErrorActionPreference = "Stop"

ffmpeg -y -i part1.mp3 -i part2.mp3 -filter_complex "acrossfade=d=3:c1=tri:c2=tri" -b:a 256k bgm_full.mp3
ffmpeg -y -i full_video_clean.mp4 -vf "delogo=x=1695:y=962:w=95:h=100" -c:v libx264 -crf 18 -preset slow -c:a copy full_video_nologo.mp4
python mix_bgm_cues.py full_video_nologo.mp4 bgm_full.mp3 final.mp4 --cues cues.json
python make_narration_json.py
python add_narration.py final.mp4 narration.json final_narrated.mp4

Write-Host "Finished: final_narrated.mp4"
```

After the first run you can comment out the logo line (add `#` at the start) when you only change music or narration, since the video is not re-encoded in the other steps.

---

## 12. Troubleshooting

| Problem | Fix |
|---|---|
| `error: the following arguments are required: video, music, output` | Give all three file names: `python mix_bgm_cues.py video.mp4 music.mp3 out.mp4` |
| `File not found` | Run `dir` and compare the real file names. Quote paths with spaces. |
| `FFmpeg not found` | Install FFmpeg and reopen the terminal |
| `No module named 'pyttsx3'` | `python -m pip install pyttsx3`, or use the PowerShell voice script |
| `edge-tts` 403 error | `python -m pip install -U edge-tts`; if it persists use another TTS option |
| `JSONDecodeError` in `add_narration.py` | `narration.json` has curly quotes or a trailing comma. Regenerate it with `make_narration_json.py`, or check it with `python -m json.tool narration.json` |
| `amix` rejects `normalize` | FFmpeg older than 4.4. Update it. |
| `test.png` not found | It is saved in the folder you ran the command from. Check with `pwd` and `dir test.png` |
| Music shorter than video | Extend the last part in Flow Music, or use `d=1` in the crossfade |
| Narration overlaps dialogue | Change that line's offset in `make_narration_json.py` and rerun Step 9 |
| Music too loud or quiet in a scene | Edit the dB value in `cues.json` and rerun Steps 8 and 9 |
| Logo smudge | Use a smaller `delogo` box, or the crop and zoom alternative |

Only Step 7 re-encodes the video. Steps 8 and 9 copy the video stream, so they take seconds and cause no quality loss.

---

## Appendix A: `cues.json` (music level by time)

Each pair is `[seconds, dB]`. The music glides between points. Adjust the times to your real scene starts.

```json
[
  [0,   -40],
  [10,  -30],
  [20,  -20],
  [30,  -22],
  [45,  -14],
  [50,  -26],
  [60,  -28],
  [70,  -10],
  [80,  -18],
  [90,  -20],
  [100, -16],
  [115, -16],
  [130, -14],
  [160, -12],
  [180, -10],
  [190, -40],
  [192, -40],
  [195, -20],
  [210, -24]
]
```

## Appendix B: narration lines and `make_narration_json.py`

Positions assume the clip order 1, 2, 3A, 3B, 4, 5, 6A, 6B, 7, 8, 9, B1 to B8, 10 with 10 seconds per clip. `clip` is the 0-based position and `offset` is seconds into the clip.

| File | Clip | Offset | Line |
|---|---|---|---|
| narr_03.mp3 | 2 | 6.0 | But failure was not the end. It was the first lesson. |
| narr_04.mp3 | 3 | 7.5 | Persistence turned a spark into a lasting flame. |
| narr_05.mp3 | 4 | 7.0 | Strength was not enough. They needed a plan. |
| narr_06.mp3 | 5 | 6.5 | Together, they learned to predict, plan and work as one. |
| narr_07.mp3 | 6 | 6.0 | Some problems cannot be solved by working harder. |
| narr_08.mp3 | 7 | 0.5 | Then came a different question. |
| narr_09.mp3 | 8 | 8.0 | One idea, and the world began to move. |
| narr_11.mp3 | 10 | 7.5 | Every discovery built on the one before. |
| narr_B1.mp3 | 11 | 0.3 | Ten thousand years ago, we learned to grow our food. |
| narr_B2.mp3 | 12 | 0.3 | Writing gave memory to the world. |
| narr_B3.mp3 | 13 | 0.3 | Printing put knowledge into every hand. |
| narr_B4.mp3 | 14 | 0.3 | Machines arrived, and people adapted. |
| narr_B5.mp3 | 15 | 7.0 | Electric light turned night into day. |
| narr_B6.mp3 | 16 | 7.0 | Voices began to travel across the world. |
| narr_B7.mp3 | 17 | 7.0 | Computers learned to calculate faster than any of us. |
| narr_B8.mp3 | 18 | 4.8 | More information than any mind could hold. |
| narr_10.mp3 | 19 | 8.0 | And so, the machine began to learn. |

`make_narration_json.py`:

```python
import json

items = [
    ("narr_03.mp3", 2,  6.0),
    ("narr_04.mp3", 3,  7.5),
    ("narr_05.mp3", 4,  7.0),
    ("narr_06.mp3", 5,  6.5),
    ("narr_07.mp3", 6,  6.0),
    ("narr_08.mp3", 7,  0.5),
    ("narr_09.mp3", 8,  8.0),
    ("narr_11.mp3", 10, 7.5),
    ("narr_B1.mp3", 11, 0.3),
    ("narr_B2.mp3", 12, 0.3),
    ("narr_B3.mp3", 13, 0.3),
    ("narr_B4.mp3", 14, 0.3),
    ("narr_B5.mp3", 15, 7.0),
    ("narr_B6.mp3", 16, 7.0),
    ("narr_B7.mp3", 17, 7.0),
    ("narr_B8.mp3", 18, 4.8),
    ("narr_10.mp3", 19, 8.0),
]

data = [{"file": f, "clip": c, "offset": o} for f, c, o in items]

with open("narration.json", "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2)

print("narration.json written with", len(data), "entries")
```

An entry can also use an exact `"start": 123.4` (seconds) instead of `clip` and `offset`, and an optional `"gain_db": 3` to make one line louder.

## Appendix C: Flow Music prompt (bright and inventive)

Part 1 (0:00 to 1:45, Scenes 1 to 9) and Part 2 (1:45 to 3:30, bridge B1 to B8 and Scene 10) use one five-note "Invention Theme", first on marimba and kalimba, then evolving through the eras (guitar and marimba, harp, harpsichord-style keys, brass, piano, jazzy strings, retro synth), then a build to a sudden 2-second silence, then clean piano and soft synth for the AI scene. Keep it major key, instrumental, spacious, with no sudden loud hits, so dialogue stays clear.

## Appendix D: Notes

- Check each tool's terms (Flow Music, TTS service) before publishing commercially.
- Label the finished video as AI-generated when you publish it.
