"""はじめての人（就職活動中の理系の大学院生・大学生）向けの案内ページ（docs/guide/）。build.py から呼ぶ。

文章は src/guide.html。社数・転換点の数・頁数・種類ごとの会社名はデータから入れる。
"""
import json
import re

import vcdata
from open_data import SITE
from open_data_core import AUTHOR, esc

URL = SITE + "guide/"
TITLE = "半導体業界の歴史と企業のつながり｜理系大学院生の就活・業界研究のための図解"
IMAGE, IMAGE_SIZE = "assets/guide-tsmc.webp", (1640, 1240)
TYPES = {  # 種類 → 見出し、仕事の説明
    "素材": ("素材メーカー", "シリコンウェハ、感光材料（レジスト）、薬品、基板などを作り、工場に納めます。"),
    "装置": ("装置メーカー", "回路を焼き付ける、膜を付ける、削る、検査するといった工程の機械を作ります。"),
    "IP・EDA": ("設計ツール・設計資産", "チップを設計するソフトウェアや、チップに組み込む回路の設計図を提供します。"),
    "ファブレス": ("ファブレス", "チップを設計して売り、製造は外部の工場に任せます。"),
    "受託製造": ("受託製造", "他社が設計したチップの製造や、組み立て、検査を引き受けます。"),
    "IDM": ("設計から製造まで（IDM）", "メモリ、センサ、パワー半導体などを、自社で設計し、自社の工場でも作ります。"),
    "システム・クラウド": ("製品・サービス", "チップを車、ロボット、ゲーム機、クラウドなどに組み込みます。自社でチップを設計する会社もあります。"),
}


def build(d, reader):
    kinds = {c["type"] for c in d["companies"]}
    if kinds != set(TYPES):
        raise ValueError(f"案内ページの会社の種類がデータと合わない: {kinds ^ set(TYPES)}")
    types = ""
    for k, (name, about) in TYPES.items():
        names = [c["name"] for c in d["companies"] if c["type"] == k]
        types += f'<div><dt>{esc(name)} <small>{len(names)}社</small></dt><dd>{esc(about)}</dd><dd class="names">{esc("、".join(names))}</dd></div>\n'
    n = len(d["companies"])
    description = f'半導体業界にはどんな会社があり、なぜ今の形に分かれたのか。就職活動中の理系の大学院生・大学生に向けて、{n}社のつながりの図と、1960年代からの歴史の読み物の巡り方を案内します。無料、登録不要。'
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": TITLE, "description": description, "url": URL, "image": SITE + IMAGE,
          "inLanguage": "ja", "author": {"@type": "Person", "name": AUTHOR}, "isAccessibleForFree": True}
    chapters = sum((reader["HERE"] / "manuscripts" / (c["id"] + ".md")).exists() for c in reader["CHAPTERS"])
    values = {"title": esc(TITLE), "url": URL, "description": esc(description), "image": SITE + IMAGE, "companies": n, "events": len(d["events"]),
              "chapters": chapters, "types": types, "image_width": IMAGE_SIZE[0], "image_height": IMAGE_SIZE[1],
              "jsonld": '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"}
    html = re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), (vcdata.ROOT / "src/guide.html").read_text(encoding="utf-8"))
    out = vcdata.ROOT / "docs/guide"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8", newline="\n")
