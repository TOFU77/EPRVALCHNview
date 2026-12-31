"""企業ファイルを組み立てて検査し、画面（docs/index.html）を作る。

    python tools/build.py            # 組み立て → 検査 → data/vc_data.json と docs/index.html
    python tools/build.py --check    # 組み立てと検査だけ（書き出さない）

入力：data/master/vc_master.json（共通の定義）と data/companies/*.json（企業 1 社 = 1 ファイル）
出力：data/vc_data.json（spec/schema.md の形。両エンジンの共通形式）と docs/
外部ライブラリは使わない。
"""
import json
import runpy
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide  # noqa: E402
import open_data  # noqa: E402
import vcdata  # noqa: E402
from open_data_core import notice  # noqa: E402

ROOT = vcdata.ROOT


def validate(d):
    errs, warns = [], []
    theme_ids = {t["id"] for t in d["themes"]}
    layers = [l["id"] for l in d["layers"]]
    flows = {f["id"] for f in d["flows"]}
    acts = {a["id"] for a in d["activities"]}
    steps = {s["id"] for s in d["mfgSteps"]}
    moves = {m["id"] for m in d["moves"]}
    types = set(d["types"])
    segs = {(c["id"], s["id"]) for c in d["companies"] for s in c["segments"]}
    has_chain = {ch["company"] for ch in d["chains"]}
    for cid in d.get("featured", []):
        if cid not in {c["id"] for c in d["companies"]}:
            errs.append(f"featured の {cid} が名簿に無い")
    domains = {x["id"] for x in d["domains"]}
    for c in d["companies"]:
        for s in c["segments"]:
            if c["status"] == "done" and (not s.get("domains") or set(s["domains"]) - domains):
                errs.append(f'{c["id"]}.{s["id"]}: domains（事業の種類）を vc_master.json の domains から 1 つ以上書く')
        if c["type"] not in types:
            errs.append(f'{c["id"]}: 種類「{c["type"]}」が vc_master.json の types に無い')
        if c["status"] not in ("done", "draft"):
            errs.append(f'{c["id"]}: status は done か draft')
        if c["status"] == "done" and c["id"] not in has_chain:
            errs.append(f'{c["id"]}: status が done なのにチェーンが無い')
    keys = set()
    for ch in d["chains"]:
        cid = (ch["company"], ch["segment"])
        where = f'{ch["decade"]} {cid[0]}.{cid[1]}'
        if cid not in segs:
            errs.append(f"{where}: セグメントが企業ファイルの segments に無い")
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
            for s in b.get("mfg", "").split() + [x for x in b.get("serves", "").split() if x != "fab"]:
                if s not in steps:
                    errs.append(f"{where}: 不明な工程 {s}")
            for t in b.get("themes", []) + [x for x in b.get("buys", []) + b.get("sells", []) if x not in {p["id"] for p in d["parts"]}]:
                if t not in theme_ids:
                    errs.append(f"{where}: 不明なテーマ {t}")
            if not b.get("themes"):
                warns.append(f'{where}:{b["layer"]} テーマが空')
            if set(b.get("buys", [])) & set(b.get("themes", [])) or (b.get("buys") and "semi" not in b["in"]):
                errs.append(f'{where}:{b["layer"]} buys は themes と重ねず、部品・チップを買うブロックだけに付ける')
            if "buys_from" in b and (b["buys_from"] not in layers or not b.get("buys")):
                errs.append(f'{where}:{b["layer"]} buys_from は buys と一緒に、階層の id で書く')
            if b.get("sells") and (b["layer"] != "DEV" or "semi" not in b["out"] or set(b["sells"]) - {p["id"] for p in d["parts"]} - {"T17"}):
                errs.append(f'{where}:{b["layer"]} sells は部品・チップを売るデバイスのブロックに、vc_master.json の parts か T17 から書く')
            if "power" in b and (b["layer"] != "SYS" or not b["power"].get("note") or not b["power"].get("source") or not {"PW", "T17"} & set(b.get("buys", []))):
                errs.append(f'{where}:{b["layer"]} power は製品のブロックに note と source を付け、buys に PW か T17 を入れる')
            kinds = {k["id"] for k in d["kinds"]}
            for key in ("kind", "buys_kind"):
                if key in b and (not b[key] or set(b[key]) - kinds):
                    errs.append(f'{where}:{b["layer"]} {key} は vc_master.json の kinds から選ぶ')
            if b["layer"] == "SYS" and b["out"][0] in ("prod", "semi") and not b.get("kind"):
                errs.append(f'{where}:SYS 製品の種別 kind が無い')
            if b["layer"] == "MAT" and not b.get("kind"):
                errs.append(f'{where}:MAT 素材の種別 kind が無い')
            if "prod" in b["in"] and not b.get("role") and not b.get("buys_kind"):
                errs.append(f'{where}:{b["layer"]} 買う完成品の種別 buys_kind が無い')
            if b.get("own_use"):
                of = {"DEV": "semi", "SYS": "prod"}.get(b["layer"])
                if of not in b["out"]:
                    errs.append(f'{where}:{b["layer"]} own_use は部品・チップを出すデバイスか、完成品を出す製品のブロックだけ')
                me = f'{cid[0]}.{cid[1]}:{b["layer"]}'
                for l in d["links"]:
                    if l["decade"] == ch["decade"] and l["from"] == me and l["flow"] == of and l["to"].split(".")[0] != cid[0]:
                        errs.append(f'{where}: own_use なのに {l["to"]} へ外販の接続がある')
            if b.get("hosts") and (b.get("role") != "platform" or not any(l["decade"] == ch["decade"] and l["to"] == f'{cid[0]}.{cid[1]}:SVC' and l["flow"] == "prod" for l in d["links"])):
                errs.append(f'{where}:{b["layer"]} hosts は platform のブロックに付け、載る機器からの接続（prod）を書く')
            if b.get("role") not in (None, "platform", "captive", "aftermarket"):
                errs.append(f'{where}:{b["layer"]} role は platform・captive・aftermarket のどれか')
            if not 1 <= b.get("va", 0) <= 5:
                errs.append(f"{where}: va は 1〜5")
    seen = set()
    for l in d["links"]:
        k = (l["decade"], l["from"], l["to"])
        if k in seen:
            errs.append(f'接続の重複 {l["decade"]} {l["from"]} → {l["to"]}')
        seen.add(k)
        for end in ("from", "to"):
            if f'{l["decade"]}|{l[end]}' not in keys:
                errs.append(f'接続 {l["decade"]} {l[end]}: ブロックが無い')
        if l["flow"] not in flows:
            errs.append(f'接続 {l["from"]}: 不明な形')
    for e in d["events"]:
        if e["move"] not in moves:
            errs.append(f'出来事 {e["title"]}: 不明な動き')
        if (e["company"], e["segment"]) not in segs:
            errs.append(f'出来事 {e["title"]}: セグメントが無い')
        if e["decade"] not in d["decades"]:
            errs.append(f'出来事 {e["title"]}: 年が範囲外')
    for p in d["pendingLinks"]:
        warns.append(f'保留中の接続（{p["company"]}）：{p.get("partner", "?")} … {p.get("note", "")}')
    return errs, warns


def main():
    check_only = "--check" in sys.argv
    d = vcdata.assemble()
    errs, warns = validate(d)
    n_done = sum(c["status"] == "done" for c in d["companies"])
    n_draft = len(d["companies"]) - n_done
    summary = f'企業 {n_done}（下書き {n_draft}）・チェーン {len(d["chains"])}・接続 {len(d["links"])}・出来事 {len(d["events"])}'
    for w in warns:
        print("注意:", w)
    if errs:
        print("データの誤り:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    if check_only:
        print("検査 OK：" + summary)
        return
    vcdata.ASSEMBLED.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    reader = runpy.run_path(str(ROOT / "novelize/build.py"))
    novelize_map = reader["mapping"](d)
    tpl = (ROOT / "src/template.html").read_text(encoding="utf-8")
    html = (
        tpl.replace("/*__CSS__*/", (ROOT / "src/style.css").read_text(encoding="utf-8"))
        .replace("/*__DATA__*/", "const DATA = " + json.dumps(d, ensure_ascii=False) + ";")
        .replace("/*__JS__*/", "const NOTICE_HTML = " + json.dumps(notice(open_data.info(d), 4), ensure_ascii=False).replace("</", "<\\/") + ";\nconst NOVELIZE_MAP = " + json.dumps(novelize_map, ensure_ascii=False) + ";\n" + (ROOT / "src/app.js").read_text(encoding="utf-8"))
    )
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    shutil.copytree(ROOT / "assets/icons", out / "assets/icons", dirs_exist_ok=True)
    for f in ("mascot.webp", "favicon-32.png", "apple-touch-icon.png", "guide-tsmc.webp"):
        shutil.copy2(ROOT / "assets" / f, out / "assets" / f)
    reader["main"]()
    guide.build(d, reader)
    open_data.build(d, reader)
    print("data/vc_data.json と docs/index.html、docs/guide/、docs/data/ を作成：" + summary)


if __name__ == "__main__":
    main()
