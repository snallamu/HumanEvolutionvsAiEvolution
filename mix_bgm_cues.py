#!/usr/bin/env python3
"""
mix_bgm_cues.py - Mix BGM into a long video with timeline volume cues + ducking.
Requires FFmpeg 4.4+ on PATH. No pip packages.

python mix_bgm_cues.py full_video.mp4 bgm_full.mp3 final.mp4 --cues cues.json
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path


def run(cmd):
    print(">>", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True)


def probe_duration(path):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True).stdout.strip())


def has_audio(path):
    return bool(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True).stdout.strip())


def gain_expr(cues):
    """[[seconds, dB], ...] -> ffmpeg volume expression, linear ramps in dB."""
    pts = []
    for t, db in sorted(cues):
        if not pts or t > pts[-1][0]:
            pts.append((float(t), float(db)))
    expr = f"{pts[-1][1]}"
    for (t0, d0), (t1, d1) in reversed(list(zip(pts, pts[1:]))):
        seg = f"{d0}+(t-{t0})*({d1}-{d0})/({t1}-{t0})"
        expr = f"if(lt(t,{t1}),{seg},{expr})"
    expr = f"if(lt(t,{pts[0][0]}),{pts[0][1]},{expr})"
    return f"pow(10,({expr})/20)"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("music"); p.add_argument("output")
    p.add_argument("--cues", help="JSON file: [[seconds, dB], ...]")
    p.add_argument("--music-db", type=float, default=-14.0,
                   help="Flat level if no cues file is given")
    p.add_argument("--music-start", type=float, default=0.0)
    p.add_argument("--fade-in", type=float, default=2.0)
    p.add_argument("--fade-out", type=float, default=4.0)
    p.add_argument("--duck-ratio", type=float, default=6.0)
    p.add_argument("--duck-threshold", type=float, default=0.03)
    p.add_argument("--target-lufs", type=float, default=-16.0)
    p.add_argument("--audio-bitrate", default="256k")
    a = p.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("FFmpeg not found. Install from https://ffmpeg.org")
    for f in (a.video, a.music):
        if not Path(f).exists():
            sys.exit(f"File not found: {f}")

    vdur = probe_duration(a.video)
    mdur = probe_duration(a.music)
    print(f"Video {vdur:.1f}s | Music {mdur:.1f}s")
    if mdur < vdur - 1:
        print("WARNING: music is shorter than the video; it will end early.")

    vol = (f"volume='{gain_expr(json.load(open(a.cues)))}':eval=frame"
           if a.cues else f"volume={a.music_db}dB")
    d = int(a.music_start * 1000)

    music = (f"[1:a]asetpts=PTS-STARTPTS,adelay={d}|{d},apad,atrim=0:{vdur:.3f},"
             f"{vol},"
             f"afade=t=in:st={a.music_start}:d={a.fade_in},"
             f"afade=t=out:st={max(vdur - a.fade_out, 0):.3f}:d={a.fade_out},"
             f"aformat=sample_rates=48000:channel_layouts=stereo[music]")

    if has_audio(a.video):
        graph = ";".join([
            "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[orig][side]",
            music,
            f"[music][side]sidechaincompress=threshold={a.duck_threshold}:"
            f"ratio={a.duck_ratio}:attack=20:release=400[ducked]",
            "[orig][ducked]amix=inputs=2:duration=first:normalize=0[mixed]",
            f"[mixed]loudnorm=I={a.target_lufs}:TP=-1.5:LRA=11[aout]",
        ])
    else:
        graph = ";".join([music,
                          f"[music]loudnorm=I={a.target_lufs}:TP=-1.5:LRA=11[aout]"])

    run(["ffmpeg", "-y", "-i", a.video, "-i", a.music,
         "-filter_complex", graph,
         "-map", "0:v:0", "-map", "[aout]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", a.audio_bitrate,
         "-movflags", "+faststart", a.output])
    print(f"\nDone: {a.output}")


if __name__ == "__main__":
    main()