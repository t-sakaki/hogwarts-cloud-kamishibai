"""ElevenLabs (eleven_multilingual_v2) でセリフ音声を生成するスクリプト.

使用例 (PowerShell):
    python src/generate_audio.py                       # script.json (ep01)
    python src/generate_audio.py --script scripts/ep02.json
    python src/generate_audio.py --script scripts/ep03.json --force
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

from mutagen.mp3 import MP3

API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_MODEL_ID = "eleven_multilingual_v2"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCRIPT = ROOT / "script.json"
AUDIO_DIR = ROOT / "assets" / "audio"


def load_script(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_script(path: Path, data: dict) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def synthesize(text: str, voice_id: str, api_key: str, model_id: str = DEFAULT_MODEL_ID) -> bytes:
    """ElevenLabs TTS を呼び出して MP3 バイト列を返す."""
    url = f"{API_BASE}/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": text,
        "model_id": model_id,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def get_duration(path: Path) -> float:
    try:
        return round(MP3(str(path)).info.length, 2)
    except Exception:
        return 0.0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate line audio via ElevenLabs")
    parser.add_argument("--script", default=str(DEFAULT_SCRIPT), help="台本JSONのパス")
    parser.add_argument("--force", action="store_true", help="既存音声を上書きする")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL_ID,
        help="ElevenLabs モデルID (感情タグを使う場合は eleven_v3)",
    )
    args = parser.parse_args()

    script_path = Path(args.script).resolve()
    if not script_path.exists():
        print(f"[ERROR] 台本JSONが見つかりません: {script_path}", file=sys.stderr)
        return 1

    api_key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not api_key:
        print(
            "[ERROR] ELEVENLABS_API_KEY が設定されていません。\n"
            "        PowerShell では $env:ELEVENLABS_API_KEY = \"...\" で設定するか、"
            "プロジェクト直下の .env に記載してください。",
            file=sys.stderr,
        )
        return 1

    data = load_script(script_path)
    episode = data.get("episode", "ep01")
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    # voice_id プレースホルダーが残っている場合は警告しつつスキップ対象にする
    pending: list[tuple[dict, dict, Path]] = []
    for scene in data.get("scenes", []):
        for line in scene.get("lines", []):
            out_path = AUDIO_DIR / f"{episode}_{scene['scene_id']}_{line['line_id']}.mp3"
            voice_id = line.get("voice_id", "")
            if voice_id.startswith("VOICE_ID_"):
                print(f"[WARN] {out_path.name}: voice_id がプレースホルダーです ({voice_id}) - スキップします")
                continue
            if out_path.exists() and not args.force:
                print(f"[SKIP] {out_path.name} は既に存在します (--force で上書き)")
                line["audio_file"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
                line["duration_sec"] = get_duration(out_path)
                continue
            pending.append((scene, line, out_path))

    ok, ng = 0, 0
    for _scene, line, out_path in pending:
        try:
            print(f"[GEN] {out_path.name} を生成中...")
            text = line["text"]
            emotion = line.get("emotion", "")
            if emotion:
                # 感情タグはテキストの先頭に付ける (v3 系モデルで有効)
                text = f"{emotion} {text}"
            audio = synthesize(text, line["voice_id"], api_key, args.model)
            out_path.write_bytes(audio)
            line["audio_file"] = str(out_path.relative_to(ROOT)).replace("\\", "/")
            line["duration_sec"] = get_duration(out_path)
            print(f"      -> {line['duration_sec']} 秒")
            ok += 1
        except urllib.error.HTTPError as e:
            ng += 1
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:200]
            except Exception:
                pass
            print(
                f"[ERROR] {out_path.name}: ElevenLabs API エラー (HTTP {e.code}) {body}",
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