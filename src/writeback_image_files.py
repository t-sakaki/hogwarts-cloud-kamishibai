"""assets/images に配置済みの画像パスを台本JSONの image_file に書き戻す."""
import json
import pathlib

root = pathlib.Path(".")
for name in ["script.json", "scripts/ep01.json", "scripts/ep02.json", "scripts/ep03.json"]:
    p = root / name
    d = json.loads(p.read_text(encoding="utf-8"))
    episode = d.get("episode", "ep01")
    n = 0
    for s in d["scenes"]:
        f = root / "assets" / "images" / f"{episode}_{s['scene_id']}.png"
        if f.exists():
            s["image_file"] = f.as_posix()
            n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(name, f"image_file set for {n} scenes")