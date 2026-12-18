"""データの読み書き（組み立て・書き出し）をまとめたもの。build.py と new_company.py が使う。

書く側の単位は「企業 1 社 = 1 ファイル」（data/companies/<id>.json）。
組み立てると spec/schema.md の形（chains・links・events を平らに並べたもの）になり、
data/vc_data.json に書き出して画面に埋め込む。
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / "data/master/vc_master.json"
COMPANIES = ROOT / "data/companies"
ASSEMBLED = ROOT / "data/vc_data.json"
COMPANY_KEYS = ("id", "name", "country", "type", "status", "semi_tech_player", "segments", "sources", "memo")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_themes():
    groups = read_csv(ROOT / "data/master/theme_groups.csv")
    g_of = {}
    for g in groups:
        for t in g["theme_ids"].split("|"):
            g_of[t] = g["group_id"]
    themes = [{"id": r["id"], "name": r["big_theme"], "group": g_of.get(r["id"], "")}
              for r in read_csv(ROOT / "data/master/big_themes.csv")]
    return themes, [{"id": g["group_id"], "name": g["group_name"]} for g in groups]


def load_companies():
    out = []
    for p in sorted(COMPANIES.glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        if c["id"] != p.stem:
            raise SystemExit(f"{p.name}: ファイル名と id が違う（{c['id']}）")
        out.append(c)
    order = json.loads(MASTER.read_text(encoding="utf-8")).get("companyOrder", [])
    rank = {cid: i for i, cid in enumerate(order)}
    out.sort(key=lambda c: (rank.get(c["id"], 10_000), c["id"]))
    return out


def assemble():
    """企業ファイルを平らな形に組み立てる。下書き（status=draft）は名簿にだけ載せる。"""
    d = json.loads(MASTER.read_text(encoding="utf-8"))
    d.pop("companyOrder", None)
    comps = load_companies()
    d["companies"], d["chains"], d["links"], d["events"], d["pendingLinks"] = [], [], [], [], []
    for c in comps:
        d["companies"].append({k: c[k] for k in ("id", "name", "country", "type", "segments") if k in c} |
                              {"status": c.get("status", "done")})
        for dec in d["decades"]:
            for seg, blocks in (c.get("chains", {}).get(dec) or {}).items():
                d["chains"].append({"decade": dec, "company": c["id"], "segment": seg, "blocks": blocks})
        for e in c.get("events", []):
            d["events"].append({"decade": f'{e["year"] // 10 * 10}s', "company": c["id"]} | e)
        for l in c.get("links", []):
            d["links"].append(l)
        for l in c.get("pending_links", []):
            d["pendingLinks"].append(l | {"company": c["id"]})
    d["events"].sort(key=lambda e: e["year"])
    themes, groups = load_themes()
    d["themes"], d["themeGroups"] = themes, groups
    return d


# ---------- 企業ファイルの書き出し（人が読み書きしやすい形） ----------
def _j(x):
    return json.dumps(x, ensure_ascii=False)


def dump_company(c):
    lines = ["{"]
    keys = [k for k in COMPANY_KEYS if k in c] + [k for k in ("chains", "events", "links", "pending_links") if k in c]
    for i, k in enumerate(keys):
        comma = "," if i < len(keys) - 1 else ""
        v = c[k]
        if k == "chains":
            decs = list(v.keys())
            lines.append('  "chains": {')
            for di, dec in enumerate(decs):
                segs = list(v[dec].keys())
                lines.append(f'    "{dec}": {{')
                for si, seg in enumerate(segs):
                    blocks = ",\n".join("        " + _j(b) for b in v[dec][seg])
                    lines.append(f'      "{seg}": [\n{blocks}\n      ]' + ("," if si < len(segs) - 1 else ""))
                lines.append("    }" + ("," if di < len(decs) - 1 else ""))
            lines.append("  }" + comma)
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            lines.append(f'  "{k}": [\n' + ",\n".join("    " + _j(x) for x in v) + "\n  ]" + comma)
        else:
            lines.append(f'  "{k}": {_j(v)}{comma}')
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_company(c):
    COMPANIES.mkdir(parents=True, exist_ok=True)
    (COMPANIES / f'{c["id"]}.json').write_text(dump_company(c), encoding="utf-8")
