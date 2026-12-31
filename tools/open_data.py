"""配布用データ（docs/data/）とデータ案内ページ、サイトマップ。build.py から呼ぶ。

公開する列は tables() に挙げた分だけ。画面に埋め込むデータ（data/vc_data.json）とは別に書き出す。
"""
import subprocess
from datetime import date

import vcdata
from open_data_core import esc, export, jsonld, page_body, sitemap

SITE = "https://tofu77.github.io/EPRVALCHNview/"
REPOSITORY = "https://github.com/TOFU77/EPRVALCHNview"
BASIS = {"documented": "取引や関係を示す公開資料のURLがある", "unverified": "公開資料でまだ確かめていない（要確認の注がある）",
         "source_not_recorded": "作者が実際の接続として載せたが、資料のURLを記録していない"}


def basis(link):
    return "documented" if link.get("source") else "unverified" if "未確認" in link.get("note", "") else "source_not_recorded"


def tables(d, mapping, key):
    """mapping と key は novelize/build.py のもの。転換点の番号（E001〜）は chapters.json の固定の番号を使う。"""
    company = {c["id"]: c for c in d["companies"]}
    files = {c["id"]: c for c in vcdata.load_companies()}
    segment = {(c["id"], s["id"]): s["name"] for c in d["companies"] for s in c["segments"]}
    events = []
    for e in d["events"]:
        m, src = mapping[key(e)], e.get("source") or ""
        url = src if src.startswith("https://") else None
        events.append(e | {"event_id": m["ref"], "company_id": e["company"], "company_name": company[e["company"]]["name"], "segment_id": e["segment"],
                           "segment_name": segment[e["company"], e["segment"]], "direction": e["dir"], "note": e.get("note"),
                           "source_url": url, "source_label": None if url else src or None,
                           "article_url": f'{SITE}novelize/{m["chapter"]}/', "app_url": f'{SITE}?event={m["ref"]}'})
    blocks = [b | {"block_id": f'{ch["company"]}.{ch["segment"]}:{b["layer"]}', "decade": ch["decade"], "company_id": ch["company"], "segment_id": ch["segment"],
                   "position": i, "activities": list(b["acts"]), "process_steps": b.get("mfg", "").split(), "serves_steps": b.get("serves", "").split(),
                   "inputs": b["in"], "outputs": b["out"], "value_added": b["va"], "product_kinds": b.get("kind", []), "buys_kinds": b.get("buys_kind", []),
                   "buys_themes": b.get("buys", []), "sells_themes": b.get("sells", []), "service_role": b.get("role"), "own_use": b.get("own_use", False),
                   "note": b.get("note")}
              for ch in d["chains"] for i, b in enumerate(ch["blocks"], 1)]
    codes = [("layer", "layers"), ("activity", "activities"), ("process_step", "mfgSteps"), ("flow", "flows"), ("move", "moves"), ("domain", "domains"),
             ("product_kind", "kinds"), ("theme", "themes"), ("theme", "parts")]
    return [
        {"name": "events", "title": "産業の転換点", "about": "一件が、一つの企業の一つの事業に起きた出来事。",
         "fields": [("event_id", "転換点の番号（E001〜）。固定の番号で、年の順とは限らない"), ("year", "年"), ("decade", "年代"), ("company_id", "企業の番号"), ("company_name", "企業名"),
                    ("segment_id", "事業の番号"), ("segment_name", "事業名"), ("layer", "産業の階層（vocabulary の layer）"), ("move", "動きの種類（vocabulary の move）"),
                    ("direction", "1＝増やす・進める、-1＝減らす・退く"), ("title", "見出し"), ("note", "補足"), ("source_url", "資料のURL"),
                    ("source_label", "URLのない資料の略称（系譜＝『牽引の系譜』、AI21＝『この10年、主要21プレイヤーは何を選んだか』）"),
                    ("article_url", "この出来事を扱う読み物のURL。複数の出来事が同じ頁に対応することがある"), ("app_url", "画面でこの出来事を開くURL")],
         "rows": sorted(events, key=lambda e: e["event_id"])},
        {"name": "companies", "title": "企業と事業", "about": "一件が、一つの企業の一つの事業（IR上の事業区分が目安）。",
         "fields": [("company_id", "企業の番号"), ("company_name", "企業名"), ("country", "国・地域（二文字の符号）"), ("company_type", "企業の種類"),
                    ("segment_id", "事業の番号"), ("segment_name", "事業名"), ("domains", "事業の種類（vocabulary の domain）"),
                    ("dashboard_player", "技術開発マップの機関名（organizations の player）"), ("source_urls", "企業ごとに参照した公開ページ")],
         "rows": [{"company_id": c["id"], "company_name": c["name"], "country": c["country"], "company_type": c["type"], "segment_id": s["id"], "segment_name": s["name"],
                   "domains": s.get("domains", []), "dashboard_player": files[c["id"]].get("semi_tech_player") or None,
                   "source_urls": [u for u in files[c["id"]].get("sources", []) if u.startswith("https://")]}
                  for c in d["companies"] for s in c["segments"]]},
        {"name": "blocks", "title": "年代別の事業ブロック", "about": "一件が、ある年代の、一つの事業の一つの階層。何を受け取り、何を出し、どの主活動を自社で持つかを表す。",
         "fields": [("decade", "年代"), ("block_id", "ブロックの番号（企業.事業:階層）。decade と組で一つに決まる"), ("company_id", "企業の番号"), ("segment_id", "事業の番号"),
                    ("layer", "産業の階層"), ("position", "同じ事業の中で上流から数えた順"), ("label", "内容"), ("activities", "自社で持つ主活動（vocabulary の activity）"),
                    ("process_steps", "自社で行う製造工程（vocabulary の process_step）"), ("serves_steps", "装置・材料で支える製造工程。fab は前工程を持つ工場すべて"),
                    ("inputs", "入力の種類（vocabulary の flow）。先頭が主な入力"), ("outputs", "出力の種類。先頭が主な出力"), ("themes", "技術テーマ（T01〜）。先頭が主なテーマ"),
                    ("product_kinds", "製品・素材の種類（vocabulary の product_kind）"), ("buys_kinds", "買う完成品の種類"), ("buys_themes", "部材として買う技術テーマ"),
                    ("sells_themes", "売り先を限るときのテーマ"), ("service_role", "サービスの型。platform＝機器に載る基盤、captive＝自社機器の利用者向け、aftermarket＝保守。値なしは運営型"),
                    ("own_use", "自社の製品・サービスだけに使うなら true"), ("value_added", "付加価値の大きさ1〜5。作者による相対的な目安"), ("note", "補足")],
         "rows": blocks},
        {"name": "relations", "title": "企業間の接続", "about": "一件が、ある年代の、供給する側から受け取る側への一つの接続。",
         "fields": [("decade", "年代"), ("from_block", "供給する側のブロックの番号"), ("to_block", "受け取る側のブロックの番号"), ("flow", "渡すものの種類（vocabulary の flow）"),
                    ("basis", "根拠の状態。" + "、".join(f"{k}＝{v}" for k, v in BASIS.items())), ("note", "補足"), ("source_url", "資料のURL")],
         "rows": [l | {"from_block": l["from"], "to_block": l["to"], "basis": basis(l), "note": l.get("note"), "source_url": l.get("source")} for l in d["links"]]},
        {"name": "vocabulary", "title": "符号の一覧", "about": "ほかの表で使う符号の名前。theme の T番号は技術開発マップの technologies と共通。",
         "fields": [("code_type", "符号の種類"), ("id", "符号"), ("name", "名前"), ("description", "説明")],
         "rows": [{"code_type": t, "id": x["id"], "name": x["name"], "description": x.get("desc") or x.get("stage")} for t, k in codes for x in d[k]]},
    ]


def data_date():
    """企業ファイルを最後に変えた日。未コミットの変更があれば今日、なければ Git の記録の日付。"""
    git = lambda *a: subprocess.run(["git", *a, "--", "data/companies", "data/master"], cwd=vcdata.ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return date.today().isoformat() if git("status", "--porcelain") else git("log", "-1", "--format=%cs")


def info(d):
    done = sum(bool(l.get("source")) for l in d["links"])
    return {
        "base": SITE, "name": "EPRVALCHNview", "title": "半導体産業のバリューチェーンのデータ", "repository": REPOSITORY,
        "description": f'半導体にかかわる企業{len(d["companies"])}社について、1960年代から2020年代までの事業の入出力と主活動、企業間の接続、産業の転換点{len(d["events"])}件をまとめたデータです。',
        "data_date": data_date(), "data_date_note": "企業データと分類の定義を最後に改めた日",
        "license_scope": "作者の見出し、分類、付加価値の目安、接続の整理", "license_excluded": "出典の資料そのもの、企業名・製品名などの第三者の権利、プログラム",
        "excluded": ["画面が形や工程から計算する、未接続の有力な候補（資料で確かめた関係ではないため）", f'相手の事業を登録していない保留中の接続（{len(d["pendingLinks"])}件）',
                     "企業ファイルの編集メモ、下書きの状態、画面の表示用の設定", "電力の制約についての内部の記録", "読み物の全文（article_url で読めます）", "元資料の本文"],
        "notes": [("接続の根拠", f'公開資料のURLがある documented は{done}件です。ほかは basis で区別しています。画面に黄色で出る候補は含みません。'),
                  ("付加価値", "value_added は会計上の数値ではなく、同じ図の中で比べるための目安です。"),
                  ("転換点と読み物", "一つの頁が複数の転換点を扱うことがあります。読み物は資料をもとに再構成したもので、取材記録ではありません。"),
                  ("年代", "ブロックと接続は年代の単位です。始まりと終わりの年は示していません。")],
        "cross": "E番号の転換点と、技術創出事例（I番号）、技術開発マップの事例（C番号）との対応表（crosswalk）は、技術創出事例分析で配布しています。T番号のテーマは技術開発マップの technologies と共通です。",
        "example": f'''
# 2004年のソニーの転換点（E062）を取り出す（Python、標準ライブラリだけ）
import json, urllib.request
url = "{SITE}data/events.json"
rows = json.load(urllib.request.urlopen(url))["records"]
print(next(r for r in rows if r["event_id"] == "E062"))

# 保存する
curl -O {SITE}data/relations.csv''',
    }


def build(d, reader):
    """reader は novelize/build.py を読み込んだ名前空間。"""
    I, T = info(d), tables(d, reader["mapping"](d), reader["key"])
    out = vcdata.ROOT / "docs/data"
    export(out, I, T)
    index = "".join(f'<li id="{e["event_id"]}"><a href="../{e["article_url"].removeprefix(SITE)}">{e["year"]}年　{esc(e["company_name"])}：{esc(e["title"])}</a>　<a href="../?event={e["event_id"]}">{e["event_id"]}を画面で見る</a></li>'
                    for e in sorted(T[0]["rows"], key=lambda e: (e["year"], e["event_id"])))
    extra = f'<details open><summary>転換点の索引（{len(d["events"])}件）</summary><ul>{index}</ul></details>'
    html = reader["page"]("研究・分析用データ", "../novelize/style.css", "../novelize/", f'<main class="data">{page_body(out, I, T, extra)}</main>',
                          head=reader["head"](SITE + "data/", I["description"]) + jsonld(I, T))
    (out / "index.html").write_text(html, encoding="utf-8", newline="\n")
    chapters = [c["id"] for c in reader["CHAPTERS"] if (reader["HERE"] / "manuscripts" / (c["id"] + ".md")).exists()]
    sitemap(vcdata.ROOT / "docs/sitemap.xml", [SITE, SITE + "guide/", SITE + "novelize/", *(f"{SITE}novelize/{c}/" for c in chapters), SITE + "data/"])
