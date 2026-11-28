"""台本JSONと生成済み素材から紙芝居アニメ動画 (1920x1080/30fps/H.264+AAC) を書き出す.

- 各シーンのセリフ音声を連結してシーンの長さを決める
- camera_motion (zoom_in / zoom_out / pan_right) を ffmpeg zoompan で再現
- 話者名付き日本語字幕を ASS ファイルとして焼き込む (長文は libass が自動改行)
- assets/bgm/ に音声ファイルがあればループ合成
- output/{episode}.mp4 に出力

使用例 (PowerShell):
    python src/render_video.py                       # script.json (ep01)
    python src/render_video.py --script scripts/ep02.json
    python src/render_video.py --script scripts/ep03.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCRIPT = ROOT / "script.json"
OUTPUT_DIR = ROOT / "output"
WORK_DIR = OUTPUT_DIR / "_work"
BG_DIR = ROOT / "assets" / "bgm"
FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"

W, H, FPS = 1920, 1080, 30
GAP_SEC = 0.4  # セリフ間の無音間隔(秒)
SUPER_W, SUPER_H = 3840, 2560  # ズーム元の超高解像度 (ジャター低減)


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg 失敗:\n{' '.join(cmd)}\n--- stderr ---\n{proc.stderr[-2000:]}")


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    raise SystemExit(
        "[ERROR] ffmpeg が見つかりません。winget install Gyan.FFmpeg 等でインストールし、"
        "PATH を通してから再実行してください。"
    )


def fmt_ts(sec: float) -> str:
    """ASS 用の H:MM:SS.CC タイムスタンプ."""
    h = int(sec // 3600)
    m = int(sec % 3600 // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def scene_motion_filter(motion: str, frames: int) -> str:
    """camera_motion に応じた zoompan フィルター式を返す."""
    total = max(frames - 1, 1)
    if motion == "zoom_in":
        z = f"1+0.18*on/{total}"
        pos = "x='iw/2-(iw/zoom)/2':y='ih/2-(ih/zoom)/2'"
    elif motion == "zoom_out":
        z = f"1.18-0.18*on/{total}"
        pos = "x='iw/2-(iw/zoom)/2':y='ih/2-(ih/zoom)/2'"
    elif motion == "pan_right":
        z = "1.18"
        pos = f"x='(iw-iw/zoom)*on/{total}':y='ih/2-(ih/zoom)/2'"
    else:  # unknown -> 静止
        z = "1.0"
        pos = "x=0:y=0"
    return (
        f"scale={SUPER_W}:{SUPER_H}:force_original_aspect_ratio=increase,"
        f"crop={SUPER_W}:{SUPER_H},"
        f"zoompan=z='{z}':{pos}:d={frames}:s={W}x{H}:fps={FPS},"
        f"format=yuv420p"
    )


def build_audio(inputs: list[Path], out: Path, ffmpeg: str, bgm: Path | None, dur: float) -> None:
    """セリフ音声を連結し (必要ならBGMをループ合成して) wav で書き出す."""
    list_file = out.with_suffix(".txt")
    with list_file.open("w", encoding="utf-8") as f:
        for p in inputs:
            f.write(f"file '{p.as_posix()}'\n")
    cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if bgm is not None:
        cmd += ["-stream_loop", "-1", "-i", str(bgm)]
        fc = (
            "[0:a]apad,atrim=0:{dur:.3f},volume=1.0[v];"
            "[1:a]atrim=0:{dur:.3f},volume=0.15[b];"
            "[v][b]amix=inputs=2:duration=first:dropout_transition=0[aout]"
        ).format(dur=dur)
    else:
        fc = "[0:a]apad,atrim=0:{dur:.3f}[aout]".format(dur=dur)
    cmd += ["-filter_complex", fc, "-map", "[aout]", "-ar", "44100", "-ac", "2", str(out)]
    run(cmd)
    list_file.unlink(missing_ok=True)


def build_ass(data: dict, offsets: list[float], durations: list[float], out: Path) -> None:
    """話者名 + セリフの ASS 字幕ファイルを作成 (libass が自動改行)."""
    chars = data.get("characters", {})
    colors = {"ron": "&H60C0FF&", "hermione": "&HFFD080&", "snape": "&HC0C0FF&"}  # BGR
    events: list[str] = []
    for scene, off, dur in zip(data.get("scenes", []), offsets, durations):
        t = off
        for line in scene.get("lines", []):
            d = line.get("duration_sec", 3.0)
            speaker = chars.get(line.get("speaker", ""), {}).get("name", line.get("speaker", ""))
            color = colors.get(line.get("speaker", ""), "&HFFFFFF&")
            text = f"{{\\c{color}\\fs38}}{speaker}　{{\\r\\fs44}}{line['text']}"
            events.append(f"Dialogue: 0,{fmt_ts(t)},{fmt_ts(t + d)},Sub,,0,0,0,,{text}")
            t += d + GAP_SEC
    header = f"""[Script Info]
Title: {data.get('title', 'kamishibai')}
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Yu Gothic,44,&H00FFFFFF,&H000000FF,&H00202020,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,80,80,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with out.open("w", encoding="utf-8-sig") as f:
        f.write(header)
        for e in events:
            f.write(e + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render kamishibai video with ffmpeg")
    parser.add_argument("--script", default=str(DEFAULT_SCRIPT), help="台本JSONのパス")
    args = parser.parse_args()

    ffmpeg = find_ffmpeg()
    script_path = Path(args.script).resolve()
    if not script_path.exists():
        print(f"[ERROR] 台本JSONが見つかりません: {script_path}", file=sys.stderr)
        return 1

    with script_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    episode = data.get("episode", "ep01")

    # BGM 探索
    bgm = None
    if BG_DIR.exists():
        for p in sorted(BG_DIR.iterdir()):
            if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
                bgm = p
                break
    print(f"[INFO] BGM: {bgm if bgm else 'なし'}")

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    offsets: list[float] = []
    durations: list[float] = []
    scene_files: list[Path] = []
    cursor = 0.0

    for idx, scene in enumerate(data.get("scenes", []), start=1):
        scene_id = scene["scene_id"]
        image = ROOT / scene["image_file"] if scene.get("image_file") else None
        audio_files = [ROOT / l["audio_file"] for l in scene.get("lines", []) if l.get("audio_file")]
        if image is None or not image.exists():
            print(f"[WARN] {scene_id}: 画像がないためスキップします ({scene.get('image_file')})", file=sys.stderr)
            continue
        missing = [p for p in audio_files if not p.exists()]
        if missing:
            print(f"[WARN] {scene_id}: 素材が不足のためスキップします: {missing}", file=sys.stderr)
            continue

        # セリフ音声を GAP 付きで連結するため、無音 mp3 を挟む
        padded: list[Path] = []
        for i, p in enumerate(audio_files):
            if i > 0:
                sil = WORK_DIR / f"gap_{episode}_{scene_id}_{i}.mp3"
                run([ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                     "-t", str(GAP_SEC), "-c:a", "libmp3lame", "-q:a", "4", str(sil)])
                padded.append(sil)
            padded.append(p)

        dur = sum(l.get("duration_sec", 3.0) for l in scene.get("lines", [])) + GAP_SEC * max(len(audio_files) - 1, 0)
        wav = WORK_DIR / f"{scene_id}.wav"
        build_audio(padded, wav, ffmpeg, bgm, dur + 0.5)

        frames = max(int(round((dur + 0.5) * FPS)), FPS)
        scene_mp4 = WORK_DIR / f"{scene_id}.mp4"
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-i", str(image),
            "-i", str(wav),
            "-filter_complex", scene_motion_filter(scene.get("camera_motion", ""), frames),
            "-t", f"{dur + 0.5:.3f}",
            "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", str(scene_mp4),
        ]
        run(cmd)

        offsets.append(cursor)
        durations.append(dur + 0.5)
        cursor += dur + 0.5
        scene_files.append(scene_mp4)
        print(f"[SCENE] {scene_id} ({dur + 0.5:.1f} 秒, {scene.get('camera_motion')})")

    # シーン連結
    concat_list = WORK_DIR / "concat.txt"
    with concat_list.open("w", encoding="utf-8") as f:
        for p in scene_files:
            f.write(f"file '{p.as_posix()}'\n")
    raw = WORK_DIR / f"{episode}_raw.mp4"
    run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw)])

    # 字幕焼き込み
    ass_path = WORK_DIR / f"{episode}.ass"
    build_ass(data, offsets, durations, ass_path)
    final = OUTPUT_DIR / f"{episode}.mp4"
    font_arg = f":fontsdir={FONT_DIR.as_posix()}" if FONT_DIR.exists() else ""
    # filtergraph 内では ':' をエスケープしないとパス区切りと衝突する
    esc = lambda s: s.replace("\\", "/").replace(":", "\\:")
    vf = f"subtitles='{esc(str(ass_path))}':fontsdir='{esc(str(FONT_DIR))}'" if FONT_DIR.exists() else f"subtitles='{esc(str(ass_path))}'"
    run([
        ffmpeg, "-y", "-i", str(raw),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-c:a", "copy", str(final),
    ])

    print(f"[DONE] 書き出し完了: {final}")
    return 0


if __name__ == "__main__":
    sys.exit(main())