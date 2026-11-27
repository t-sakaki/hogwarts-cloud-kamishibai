"""OpenAI gpt-image-1 で各シーンの横長画像 (1536x1024) を生成するスクリプト.

character_sheet.png が存在する場合は images.edit エンドポイントで参照画像として利用し、
存在しない場合は images.generate で生成する。

使用例 (PowerShell):
    python src/generate_image.py                       # script.json (ep01)
    python src/generate_image.py --script scripts/ep02.json
    python src/generate_image.py --script scripts/ep03.json --force
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCRIPT = ROOT / "script.json"
IMAGE_DIR = ROOT / "assets" / "images"
CHARACTER_SHEET = ROOT / "assets" / "characters" / "character_sheet.png"
MODEL = "gpt-image-1"
SIZE = "1536x1024"


def load_script(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_script(path: Path, data: dict) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def request_multipart(url: str, api_key: str, fields: dict[str, str], file_field: tuple[str, Path] | None) -> dict:
    """multipart/form-data で OpenAI API に POST する."""
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in fields.items():
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode("utf-8")
    if file_field is not None:
        name, fpath = file_field
        body += (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; "
            f"filename=\"{fpath.name}\"\r\nContent-Type: image/png\r\n\r\n"
        ).encode("utf-8")
        body += fpath.read_bytes()
        body += b"\r\n"
    body += f"--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        url,
        data=bytes(body),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode("utf-8"))


def generate_scene_image(prompt: str, api_key: str) -> bytes:
    """character_sheet があれば edit、なければ generate で画像 PNG を返す."""
    if CHARACTER_SHEET.exists():
        result = request_multipart(
            "https://api.openai.com/v1/images/edits",
            api_key,
            {
                "model": MODEL,
                "prompt": prompt,
                "size": SIZE,
                "n": "1",
            },
            ("image[]", CHARACTER_SHEET),
        )
    else:
        result = request_multipart(
            "https://api.openai.com/v1/images/generations",
            api_key,
            {
                "model": MODEL,
                "prompt": prompt,
                "size": SIZE,
                "n": "1",
            },
            None,
        )
    item = result["data"][0]
    if "b64_json" in item and item["b64_json"]:
        return base64.b64decode(item["b64_json"])
    # URL が返る場合 ( organization 設定依存 )
    with urllib.request.urlopen(item["url"], timeout=300) as resp:
        return resp.read()


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate scene images via OpenAI gpt-image-1")
    parser.add_argument("--script", default=str(DEFAULT_SCRIPT), help="台本JSONのパス")
    parser.add_argument("--force", action="store_true", help="既存画像を上書きする")
    args = parser.parse_args()

    script_path = Path(args.script).resolve()
    if not script_path.exists():
        print(f"[ERROR] 台本JSONが見つかりません: {script_path}", file=sys.stderr)
        return 1

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        print(
            "[ERROR] OPENAI_API_KEY が設定されていません。\n"
            "        PowerShell では $env:OPENAI_API_KEY = \"...\" で設定するか、"
            "プロジェクト直下の .env に記載してください。",
            file=sys.stderr,
        )
        return 1

    data = load_script(script_path)
    episode = data.get("episode", "ep01")
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    ref = "あり" if CHARACTER_SHEET.exists() else "なし (generations で生成します)"
    print(f"[INFO] 参照画像 (character_sheet.png): {ref}")

    ok, ng = 0, 0
    for scene in data.get("scenes", []):
        scene_id = scene["scene_id"]
        out_path = IMAGE_DIR / f"{episode}_{scene_id}.png"
        if out_path.exists() and not args.force:
            print(f"[SKIP] {out_path.name} は既に存在します (--force で上書き)")
            scene["image_file"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
            continue
        try:
            print(f"[GEN] {out_path.name} を生成中...")
            png = generate_scene_image(scene["image_prompt"], api_key)
            out_path.write_bytes(png)
            scene["image_file"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
            print("      -> OK")
            ok += 1
        except urllib.error.HTTPError as e:
            ng += 1
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            print(
                f"[ERROR] {out_path.name}: OpenAI API エラー (HTTP {e.code}) {body}",
                file=sys.stderr,
            )
        except Exception as e:  # noqa: BLE001
            ng += 1
            print(f"[ERROR] {out_path.name}: {e}", file=sys.stderr)

    save_script(script_path, data)
    print(f"[DONE] 成功 {ok} 件 / 失敗 {ng} 件。JSON を書き戻しました: {script_path}")
    return 1 if ng else 0


if __name__ == "__main__":
    sys.exit(main())