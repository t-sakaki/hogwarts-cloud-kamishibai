"""台本JSONの各セリフに感情タグ (emotion) を付与する.

ElevenLabs v3 のオーディオタグ形式 ([whispers], [angry] 等) を想定。
キーは "episode:line_id"。
"""
import json
import pathlib

TAGS = {
    # ---- ep01 ----
    "ep01:line01": "[sternly][calm]",
    "ep01:line02": "[exasperated][whiny]",
    "ep01:line03": "[scolding][firm]",
    "ep01:line04": "[panicked][pleading]",
    "ep01:line05": "[matter_of_fact][sharp]",
    "ep01:line06": "[cold][ominous]",
    "ep01:line07": "[nervous][sheepish]",
    "ep01:line08": "[whiny][dramatic]",
    "ep01:line09": "[resolute][firm]",
    "ep01:line10": "[satisfied][proud]",
    "ep01:line11": "[cheerful][grinning]",
    # ---- ep02 ----
    "ep02:line01": "[panicked][straining]",
    "ep02:line02": "[cold][lecturing]",
    "ep02:line03": "[scolding][firm]",
    "ep02:line04": "[frantic][excited]",
    "ep02:line05": "[measured][wise]",
    "ep02:line06": "[sheepish][deadpan]",
    "ep02:line07": "[exasperated][scolding]",
    "ep02:line08": "[triumphant][relieved]",
    "ep02:line09": "[ominous][warning]",
    # ---- ep03 ----
    "ep03:line01": "[shocked][alarmed]",
    "ep03:line02": "[calm][reassuring]",
    "ep03:line03": "[ominous][measured]",
    "ep03:line04": "[analytical][practical]",
    "ep03:line05": "[glum][deadpan]",
    "ep03:line06": "[anguished][dramatic]",
    "ep03:line07": "[cold][practical]",
    "ep03:line08": "[warm][resolute]",
    "ep03:line09": "[cheerful][grinning]",
    "ep03:line10": "[sternly][announcing]",
}

root = pathlib.Path(".")
for name in ["script.json", "scripts/ep01.json", "scripts/ep02.json", "scripts/ep03.json"]:
    p = root / name
    d = json.loads(p.read_text(encoding="utf-8"))
    episode = d.get("episode", "ep01")
    n = 0
    for s in d["scenes"]:
        for l in s["lines"]:
            tag = TAGS.get(f"{episode}:{l['line_id']}")
            if tag:
                l["emotion"] = tag
                n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(name, f"tags added to {n} lines")