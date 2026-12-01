#!/usr/bin/env python3
"""
add_narration.py - Overlay narration clips on a video at set times, ducking the
existing audio (music + dialogue + SFX) while the narrator speaks.
Requires FFmpeg 4.4+ on PATH.

python add_narration.py final.mp4 narration.json final_narrated.mp4
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path


def run(cmd):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


def has_audio(path):
    return bool(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True).stdout.strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("narration_json")
    p.add_argument("output")
    p.add_argument("--clip-length", type=float, default=10.0,
                   help="Seconds per clip, used for 'clip' + 'offset' entries")
    p.add_argument("--duck-ratio", type=float, default=4.0)
    p.add_argument("--duck-threshold", type=float, default=0.02)
    p.add_argument("--target-lufs", type=float, default=-16.0)
    p.add_argument("--audio-bitrate", default="256k")
    a = p.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("FFmpeg not found. Install from https://ffmpeg.org")
    if not Path(a.video).exists():
        sys.exit(f"File not found: {a.video}")
    if not has_audio(a.video):
        sys.exit("The video has no audio track. Run the BGM mix first.")

    items = json.load(open(a.narration_json))
    if not items:
        sys.exit("narration.json is empty.")

    inputs, chains, labels = [], [], []
    for i, it in enumerate(items, start=1):
        f = Path(it["file"])
        if not f.exists():
            sys.exit(f"Narration file not found: {f}")
        start = it["start"] if "start" in it else (
            it["clip"] * a.clip_length + it.get("offset", 0.0))
        ms = int(round(start * 1000))
        gain = it.get("gain_db", 0)
        chains.append(
            f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"adelay={ms}|{ms},volume={gain}dB[n{i}]")
        labels.append(f"[n{i}]")
        inputs += ["-i", str(f)]

    n = len(items)
    if n == 1:
        narr = "[n1]anull[narr]"
    else:
        narr = f"{''.join(labels)}amix=inputs={n}:duration=longest:normalize=0[narr]"

    graph = ";".join(chains + [
        narr,
        "[narr]asplit=2[nmix][nside]",
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[base]",
        f"[base][nside]sidechaincompress=threshold={a.duck_threshold}:"
        f"ratio={a.duck_ratio}:attack=30:release=500[ducked]",
        "[ducked][nmix]amix=inputs=2:duration=first:normalize=0[mixed]",
        f"[mixed]loudnorm=I={a.target_lufs}:TP=-1.5:LRA=11[aout]",
    ])

    run(["ffmpeg", "-y", "-i", a.video, *inputs,
         "-filter_complex", graph,
         "-map", "0:v:0", "-map", "[aout]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", a.audio_bitrate,
         "-movflags", "+faststart", a.output])
    print(f"\nDone: {a.output}")


if __name__ == "__main__":
    main()