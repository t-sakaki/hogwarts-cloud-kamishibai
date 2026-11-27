"""音声ファイルの存在確認と duration_sec の台本JSONへの書き戻し (MCP生成音声用)."""
import json
import sys
import pathlib
from mutagen.mp3 import MP3

root = pathlib.Path(".")
names = sys.argv[1:] or ["script.json", "scripts/ep01.json"]
for name in names:
    p = root / name
    d = json.load(p.open(encoding="utf-8"))
    episode = d.get("episode", "ep01")
    n = 0
    for s in d["scenes"]:
        for l in s["lines"]:
            f = root / "assets" / "audio" / f"{episode}_{s['scene_id']}_{l['line_id']}.mp3"
            if f.exists():
                l["audio_file"] = f.as_posix()
                l["duration_sec"] = round(MP3(str(f)).info.length, 2)
                n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(name, f"updated {n} lines")