"""データを検査し、画面（docs/index.html）を組み立てる。

    python tools/build.py              # 既定：data/vc_sample.json
    python tools/build.py data/xxx.json

src/template.html の /*__CSS__*/ /*__JS__*/ /*__DATA__*/ を埋め、
assets/icons を docs/assets/icons へ写す。外部ライブラリは使わない。
"""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_themes():
    groups = read_csv(ROOT / "data/master/theme_groups.csv")
    g_of = {}
    for g in groups:
        for t in g["theme_ids"].split("|"):
            g_of[t] = g["group_id"]
    themes = [
        {"id": r["id"], "name": r["big_theme"], "group": g_of.get(r["id"], "")}
        for r in read_csv(ROOT / "data/master/big_themes.csv")
    ]
    return themes, [{"id": g["group_id"], "name": g["group_name"]} for g in groups]


def validate(d, theme_ids):
    errs = []
    layers = [l["id"] for l in d["layers"]]
    flows = {f["id"] for f in d["flows"]}
    acts = {a["id"] for a in d["activities"]}
    steps = {s["id"] for s in d["mfgSteps"]}
    moves = {m["id"] for m in d["moves"]}
    segs = {(c["id"], s["id"]) for c in d["companies"] for s in c["segments"]}
    keys = set()
    seen = set()
    for ch in d["chains"]:
        cid = (ch["company"], ch["segment"])
        where = f'{ch["decade"]} {cid[0]}.{cid[1]}'
        if ch["decade"] not in d["decades"]:
            errs.append(f"{where}: 年代が不明")
        if cid not in segs:
            errs.append(f"{where}: 企業・セグメントが名簿に無い")
        if (ch["decade"],) + cid in seen:
            errs.append(f"{where}: チェーンが重複")
        seen.add((ch["decade"],) + cid)
        last = -1
        for b in ch["blocks"]:
            li = layers.index(b["layer"]) if b["layer"] in layers else -9
            if li <= last:
                errs.append(f'{where}: ブロックの階層の並び（{b["layer"]}）')
            last = li
            keys.add(f'{ch["decade"]}|{cid[0]}.{cid[1]}:{b["layer"]}')
            for f in b["in"] + b["out"]:
                if f not in flows:
                    errs.append(f"{where}: 不明な形 {f}")
            if not b["in"] or not b["out"]:
                errs.append(f'{where}:{b["layer"]} 入力・出力が空')
            for a in b.get("acts", ""):
                if a not in acts:
                    errs.append(f"{where}: 不明な主活動 {a}")
            for s in (b.get("mfg", "") + " " + b.get("serves", "")).split():
                if s not in steps:
                    errs.append(f"{where}: 不明な工程 {s}")
            for t in b.get("themes", []):
                if t not in theme_ids:
                    errs.append(f"{where}: 不明なテーマ {t}")
            if not 1 <= b.get("va", 3) <= 5:
                errs.append(f"{where}: va は 1〜5")
    for l in d["links"]:
        for end in ("from", "to"):
            if f'{l["decade"]}|{l[end]}' not in keys:
                errs.append(f'link {l["decade"]} {l[end]}: ブロックが無い')
        if l["flow"] not in flows:
            errs.append(f'link {l["from"]}: 不明な形')
    for e in d["events"]:
        if e["move"] not in moves:
            errs.append(f'event {e["title"]}: 不明な動き')
        if (e["company"], e["segment"]) not in segs:
            errs.append(f'event {e["title"]}: 企業・セグメントが無い')
        if not str(e["year"]).startswith(e["decade"][:3]):
            errs.append(f'event {e["title"]}: 年と年代が合わない')
    return errs


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/vc_sample.json"
    d = json.loads(src.read_text(encoding="utf-8"))
    themes, groups = load_themes()
    d["themes"], d["themeGroups"] = themes, groups
    errs = validate(d, {t["id"] for t in themes})
    if errs:
        print("データの誤り:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    tpl = (ROOT / "src/template.html").read_text(encoding="utf-8")
    html = (
        tpl.replace("/*__CSS__*/", (ROOT / "src/style.css").read_text(encoding="utf-8"))
        .replace("/*__DATA__*/", "const DATA = " + json.dumps(d, ensure_ascii=False) + ";")
        .replace("/*__JS__*/", (ROOT / "src/app.js").read_text(encoding="utf-8"))
    )
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    shutil.copytree(ROOT / "assets/icons", out / "assets/icons", dirs_exist_ok=True)
    for f in ("mascot.webp", "favicon-32.png", "apple-touch-icon.png"):
        shutil.copy2(ROOT / "assets" / f, out / "assets" / f)
    print(f'docs/index.html を作成（チェーン {len(d["chains"])}・接続 {len(d["links"])}・出来事 {len(d["events"])}）')


if __name__ == "__main__":
    main()
