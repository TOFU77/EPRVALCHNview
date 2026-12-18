"""企業ファイルの雛形（下書き）を作る。中身は manual/データ収集手順.md に沿って埋める。

    python tools/new_company.py --list-semitech
        semi-tech-dashboard-draft のプレイヤーのうち、まだ取り込んでいないものを種類の見立てつきで並べる
    python tools/new_company.py --semitech SUMCO --id sumco --type 素材 [--name SUMCO]
        semi-tech のプレイヤーから下書きを作る（国・テーマの手がかり・出典 URL を写す）
    python tools/new_company.py --id xxx --name 名前 --country JP --type 素材
        semi-tech に無い企業の下書きを作る

semi-tech の場所は既定で ../semi-tech-dashboard-draft（環境変数 SEMI_TECH_DIR で変えられる）。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vcdata  # noqa: E402

SEMI = Path(os.environ.get("SEMI_TECH_DIR", vcdata.ROOT.parent / "semi-tech-dashboard-draft"))

# semi-tech の side・note から種類を見立てる（最後は人が決める）
NOT_COMPANY = {"学会", "コンソーシアム"}
RESEARCH = {"産総研", "NIMS", "理研", "JAXA", "imec", "ミライズ"}
OVERRIDE = {"Rapidus": "受託製造", "富士フイルム": "素材", "Menlo": "システム・クラウド"}
HINTS = [
    (r"装置|検査|テスタ|計測", "装置"),
    (r"ウェハ|レジスト|材料|基板|マスク|部材", "素材"),
    (r"ファウンドリ|受託", "受託製造"),
    (r"ASIC|IP|設計|EDA", "IP・EDA"),
    (r"AI半導体|GPU|プロセッサ", "ファブレス"),
    (r"パワー|アナログ|マイコン|メモリ|NAND|DRAM|センサ|半導体|車載|MEMS|SiC", "IDM"),
]


def semitech_players():
    p = SEMI / "data/master/players.csv"
    if not p.exists():
        raise SystemExit(f"semi-tech のプレイヤー表が見つからない：{p}")
    return vcdata.read_csv(p)


def guess_type(r):
    if r["side"] in NOT_COMPANY:
        return "（対象外：" + r["side"] + "）"
    if r["player"] in RESEARCH:
        return "研究機関"
    if r["player"] in OVERRIDE:
        return OVERRIDE[r["player"]]
    for pat, t in HINTS:
        if re.search(pat, r["note"] + r["official_name"]):
            return t
    return "システム・クラウド" if r["side"] == "応用側" else "?"


def imported():
    return {c.get("semi_tech_player") for c in vcdata.load_companies()}


def cmd_list():
    done = imported()
    rows = [r for r in semitech_players() if r["player"] not in done]
    print(f"未取り込み {len(rows)} 件（semi-tech のプレイヤー表から）")
    for r in rows:
        print(f'  {r["player"]:<16} {guess_type(r):<16} {r["country"]:<4} {r["note"][:50]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-semitech", action="store_true")
    ap.add_argument("--semitech")
    ap.add_argument("--id")
    ap.add_argument("--name")
    ap.add_argument("--country")
    ap.add_argument("--type")
    a = ap.parse_args()
    if a.list_semitech:
        return cmd_list()
    if not (a.id and a.type):
        ap.error("--id と --type は必須")
    master = json.loads(vcdata.MASTER.read_text(encoding="utf-8"))
    if a.type not in master["types"]:
        ap.error(f'--type は {master["types"]} のどれか')
    path = vcdata.COMPANIES / f"{a.id}.json"
    if path.exists():
        raise SystemExit(f"もうある：{path}")
    c = {"id": a.id, "name": a.name or a.id, "country": a.country or "", "type": a.type, "status": "draft"}
    memo = []
    if a.semitech:
        r = next((r for r in semitech_players() if r["player"] == a.semitech), None)
        if not r:
            raise SystemExit(f"semi-tech に「{a.semitech}」が無い")
        c["semi_tech_player"] = r["player"]
        c["name"] = a.name or r["player"]
        c["country"] = a.country or r["country"]
        hints = re.findall(r"T\d\d", r["note"])
        memo.append(f'semi-tech：{r["official_name"]}／{r["note"]}')
        if hints:
            memo.append("テーマの手がかり：" + "・".join(hints))
        c["sources"] = [r["source_url"]] if r["source_url"] else []
    else:
        c["sources"] = []
    c["segments"] = [{"id": "TODO", "name": "IR 上のセグメント名（最新の有価証券報告書・Annual Report）"}]
    c["memo"] = memo + ["手順：manual/データ収集手順.md の 2〜7"]
    c["chains"] = {}
    vcdata.write_company(c)
    print(f"作成：{path.relative_to(vcdata.ROOT)}（下書き）")


if __name__ == "__main__":
    main()
