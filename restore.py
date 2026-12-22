#!/home/hanulis/.pyenv/shims/python
"""Restore videos with kukkiri, check their length, and file them under the -ltx tree.

    restore.py --src /19x/Videos/jpn-subtitle/_FAX/FAX-472.mp4
    restore.py --src /19x/Videos/jpn-subtitle/_FAX           (every video in the folder, one after another)

runs   KUKKIRI_WATCHABLE=1 .venv/bin/kukkiri restore /19x/Videos/jpn-subtitle/_FAX/FAX-472.mp4 -o "[LTX]FAX-472.mp4" \
       --model kiyo-ltx-v1.2 --codec hevc
in the current folder; if the result's length (mediainfo) is within 5 s of the source's, copies it to
/19x/Videos/jpn-subtitle-ltx/_FAX/[LTX]FAX-472.mp4 (or to --dest) and deletes the local copy; otherwise
reports the failure and deletes the result. On success the source then moves to
/19x/ori/_FAX/FAX-472.mp4 ({top folder}/ori/{series}/{file}). Without /19x/ori nothing runs.
--prefix SG names the result [LTX][SG]FAX-472.mp4 and the moved source [SG]FAX-472.mp4 instead.
Subtitles beside the source with its name (FAX-472.srt, FAX-472.smi) move to ori with it.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEST_ROOT = Path("/19x/Videos/jpn-subtitle-ltx")
PREFIX = "[LTX]"
DEFAULT_MODEL = "kiyo-ltx-v1.2"
MAX_DIFF_S = 5.0
ORI = "ori"  # originals go to /{top folder}/ori/{series}/
SUBTITLE_EXTS = {".srt", ".smi"}  # moved to ori along with the source
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".m4v", ".ts", ".webm"}
EXTRA_ARGS = ["--codec", "hevc"]  # always passed to kukkiri restore; it keeps embedded subtitles by itself
EXTRA_ENV = {"KUKKIRI_WATCHABLE": "1"}  # a keyframe every 2 s instead of 4, so players seek faster
KUKKIRI = Path(__file__).resolve().parent / ".venv" / "bin" / "kukkiri"


def duration_s(path: Path) -> float | None:
    """The file's length in seconds, from mediainfo's General section, or None if it has none."""
    out = subprocess.run(["mediainfo", "--Inform=General;%Duration%", str(path)],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)
    try:
        return float(out.stdout.strip()) / 1000
    except ValueError:
        return None


def error(msg: str) -> bool:
    print(f"error: {msg}", file=sys.stderr)
    return False


def fail(msg: str, result: Path) -> bool:
    error(msg)
    if result.exists():
        result.unlink()
        print(f"deleted {result}", file=sys.stderr)
    return False


def ori_dir(src: Path) -> Path:
    """{top folder}/ori: /19x/ori for anything under /19x."""
    return Path(src.anchor) / src.parts[1] / ORI


def subtitles(src: Path) -> list[Path]:
    """FAX-472.srt, FAX-472.smi (any case) next to FAX-472.mp4."""
    return sorted(p for p in src.parent.iterdir()
                  if p.stem == src.stem and p.suffix.lower() in SUBTITLE_EXTS and p.is_file())


def restore_one(src: Path, dest: Path | None, model: str, tag: str) -> bool:
    """Restore src, file the result, move the source and its subtitles to ori; True on success."""
    ori = ori_dir(src) / src.parent.name
    moves = [(f, ori / (tag + f.name)) for f in [src, *subtitles(src)]]
    for _, to in moves:
        if to.exists():
            return error(f"{to} already exists: skipped {src}")
    ori.mkdir(exist_ok=True)
    name = PREFIX + tag + src.name
    result = Path.cwd() / name
    dest = dest or DEST_ROOT / src.parent.name / name

    cmd = [str(KUKKIRI), "restore", str(src), "-o", name, "--model", model, *EXTRA_ARGS]
    print("$ " + " ".join([*(f"{k}={v}" for k, v in EXTRA_ENV.items()), *cmd]), flush=True)
    # stdin off the terminal: no ffmpeg underneath can then turn the shell's echo off.
    rc = subprocess.run(cmd, stdin=subprocess.DEVNULL, env={**os.environ, **EXTRA_ENV}).returncode
    if rc != 0:
        return fail(f"kukkiri exited with {rc}", result)
    if not result.is_file():
        return fail(f"kukkiri finished but {result} is missing", result)

    src_s, out_s = duration_s(src), duration_s(result)
    if src_s is None or out_s is None:
        return fail(f"mediainfo could not read the length (source {src_s}, result {out_s})", result)
    diff = abs(src_s - out_s)
    print(f"length: source {src_s:.3f} s, result {out_s:.3f} s, difference {diff:.3f} s")
    if diff > MAX_DIFF_S:
        return fail(f"lengths differ by {diff:.3f} s (more than {MAX_DIFF_S:g} s)", result)

    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    shutil.copyfile(result, part)
    if part.stat().st_size != result.stat().st_size:
        part.unlink()
        return error(f"copy to {dest} is incomplete; kept {result}")
    part.replace(dest)
    result.unlink()
    print(f"saved {dest}")
    for f, to in moves:
        if f.exists():  # a subtitle may have been taken away during the restore
            shutil.move(f, to)
            print(f"moved {'source' if f == src else 'subtitle'} to {to}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=Path, help="the video to restore, or a folder of videos")
    ap.add_argument("--dest", type=Path, help="full path of the file to save; skips the default dest folder and name "
                                              "(single file only)")
    ap.add_argument("--prefix", help=f"tag in brackets for the result's and the moved source's names: "
                                     f"--prefix SG gives {PREFIX}[SG]a.mp4 and ori/[SG]a.mp4")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"kukkiri model (default: {DEFAULT_MODEL})")
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)  # keep stdout and stderr in order in a log file

    src = Path(os.path.normpath(args.src.absolute()))  # not resolve(): /19x is a symlink and must stay the top folder
    if src.is_dir():
        if args.dest:
            return error("--dest names one file, so it cannot go with a folder --src") or 1
        # the folder's own videos (not subfolders such as @eaDir), listed once: each moves out as it is done
        videos = sorted(p for p in src.iterdir()
                        if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in VIDEO_EXTS)
        if not videos:
            return error(f"no videos in {src}") or 1
    elif src.is_file():
        videos = [src]
    else:
        return error(f"{src} not found") or 1
    if not KUKKIRI.exists():
        return error(f"{KUKKIRI} not found (run install.sh first)") or 1
    if not ori_dir(src).is_dir():
        return error(f"{ori_dir(src)} does not exist") or 1

    dest = args.dest.resolve() if args.dest else None
    tag = f"[{args.prefix}]" if args.prefix else ""
    failed = []
    for i, video in enumerate(videos, 1):
        if len(videos) > 1:
            print(f"\n=== [{i}/{len(videos)}] {video.name}", flush=True)
        if not restore_one(video, dest, args.model, tag):
            failed.append(video)
    if len(videos) > 1:
        print(f"\n{len(videos) - len(failed)}/{len(videos)} done" + (", failed:" if failed else ""))
        for v in failed:
            print(f"  {v}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
