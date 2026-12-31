"""EPRVALCHNview events → independent paginated reader. Run python novelize/build.py."""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'novelize'
DEST = ROOT / 'docs/novelize'
SERIES = '企業と半導体産業の通史'
CHAPTERS = json.loads((HERE / 'chapters.json').read_text())
SITE = 'https://tofu77.github.io/EPRVALCHNview/'
FIELDS = ('company', 'year', 'segment', 'layer', 'title')
LINK = re.compile(r'\[([^\]]+)\]\((https://[^\s)]+)\)')

def key(event):
    return json.dumps([event[k] for k in FIELDS], ensure_ascii=False, separators=(',', ':'))

def event_ref(event):
    return f"E{event['index']:03d}"

def mapping(data):
    current = {key(e) for e in data['events']}
    covered = set()
    result = {}
    refs = set()
    for c in CHAPTERS:
        for e in c['events']:
            k = key(e)
            if k in covered: raise ValueError(f'重複: {e}')
            covered.add(k)
            ref = event_ref(e)
            if ref in refs: raise ValueError(f"転換点IDの重複: {ref}")
            refs.add(ref)
            if k not in current: raise ValueError(f'転換点の変更を確認してください: {e}')
            if (HERE / 'manuscripts' / (c['id'] + '.md')).exists():
                result[k] = {'chapter': c['id'], 'ref': ref}
    return result

def esc(s):
    return html.escape(str(s), quote=True)

def inline(s):
    out, i = [], 0
    for m in LINK.finditer(s):
        out += [esc(s[i:m.start()]), f'<a href="{esc(m[2])}" target="_blank" rel="noopener noreferrer">{esc(m[1])}</a>']
        i = m.end()
    return ''.join(out) + esc(s[i:])

def head(url, description):
    return f'<link rel="canonical" href="{esc(url)}"><meta name="description" content="{esc(description)}">'

def page(title, css, depth, body, event_refs=(), head=''):
    back = depth + "../" + ("?event=" + event_refs[0] if event_refs else "")
    # 本編から特定の転換点を経由した場合だけ、その頁内の対応IDに戻す。
    script = "" if not event_refs else '''<script>
const back = document.querySelector(".back");
const ref = new URLSearchParams(location.search).get("event");
if (back.dataset.eventRefs.split(" ").includes(ref)) {
  const url = new URL(back.href);
  url.searchParams.set("event", ref);
  back.href = url.href;
}
</script>'''
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<link rel="icon" type="image/png" sizes="32x32" href="{depth}../assets/favicon-32.png">
<link rel="apple-touch-icon" href="{depth}../assets/apple-touch-icon.png">
<title>{esc(title)} — {SERIES}</title><link rel="stylesheet" href="{css}">{head}</head>
<body><header class="masthead"><a class="series" href="{depth}contents.html">{SERIES}</a><a class="back" href="{esc(back)}" data-event-refs="{esc(" ".join(event_refs))}">本編に戻る</a></header>
{body}
{script}
</body></html>
'''

def read(c):
    path = HERE / 'manuscripts' / (c['id'] + '.md')
    if not path.exists(): return None
    body, _, sources = path.read_text().strip().partition("\n## 参考資料\n")
    title, *paras = body.strip().split('\n\n')
    assert title == '# ' + c['title'], path
    assert paras, path
    return paras, [line[2:] for line in sources.splitlines() if line.startswith("- ")]

def main():
    data = json.loads((ROOT / 'data/vc_data.json').read_text())
    mapped = mapping(data)
    company = {c['id']: c['name'] for c in data['companies']}
    details = {key(e): e for e in data['events']}
    written = [(c, paras) for c in CHAPTERS if (paras := read(c))]
    DEST.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / 'style.css', DEST / 'style.css')
    toc = []
    def page_link(i, label):
        if 0 <= i < len(written): return f'<a class="page-link" href="../{written[i][0]["id"]}/">{label}</a>'
        return f'<button class="page-link" disabled>{label}</button>'
    for i,(c,(paras,refs)) in enumerate(written):
        years = [e['year'] for e in c['events']]
        span = str(min(years)) if min(years)==max(years) else f'{min(years)}–{max(years)}'
        toc.append(f'<li><a href="{c["id"]}/">{esc(c["title"])}</a><small>{span}年 · {len(years)}件の転換点</small></li>')
        article = '\n'.join(f'<p>{inline(p)}</p>' for p in paras)
        sources = []
        for e in c['events']:
            source = details[key(e)].get('source','')
            label = f'{e["year"]}年　{company[e["company"]]}：{e["title"]}'
            if source.startswith('https://'):
                label = f'{esc(label)}　<a href="{esc(source)}" target="_blank" rel="noopener noreferrer">資料</a>'
            else:
                label = esc(label) + (f'（{esc(source)}）' if source else '')
            sources.append(f'<li>{label}　<a href="../../?event={event_ref(e)}">本編で見る</a></li>')
        references = "".join(f"<li>{inline(ref)}</li>" for ref in refs)
        body = f'''<main><header><div class="chapter">第{i+1}頁　{span}年</div><h1>{esc(c['title'])}</h1></header><hr>
<article>{article}</article>
<nav class="pages" aria-label="ページ移動">{page_link(i-1,'‹ 前の頁')}<a class="page-count" href="../contents.html">{i+1} / {len(written)}</a>{page_link(i+1,'次の頁 ›')}</nav>
<details><summary>本編の対応する転換点（{len(years)}件）</summary>
<p>本編に収録された出来事をもとに再構成した読み物です。実際に現地で取材した記録ではありません。本文のリンクは関連するWikipediaの項目です。</p><ul>{''.join(sources)}</ul></details>
<details><summary>この頁の参考資料</summary><ul>{references}</ul></details>
<footer class="reader-copy">© 2026 福田徹 · <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.ja" target="_blank" rel="license noopener noreferrer">CC BY-NC 4.0</a> · <a href="../../data/">研究・分析用データ</a></footer></main>'''
        dest = DEST / c['id']
        dest.mkdir(exist_ok=True)
        (dest / 'index.html').write_text(page(c['title'],'../style.css','../',body, [event_ref(e) for e in c['events']],
            head(f"{SITE}novelize/{c['id']}/", f"{span}年。" + '、'.join(f"{company[e['company']]}：{e['title']}" for e in c['events']))))
    body = f'<main><h1>目次</h1><p class="chapter">全{len(written)}頁 · {len(mapped)}件の転換点</p><ol class="contents">{"".join(toc)}</ol><footer class="reader-copy"><a href="../guide/">はじめての方へ</a> · <a href="../data/">研究・分析用データ</a></footer></main>'
    # 入口を目次に統合する。従来の contents.html も既存リンク用に維持。
    contents = page('目次','style.css','',body, head=head(SITE + 'novelize/', f'半導体と関連産業の転換点{len(mapped)}件を、{len(written)}頁の読み物でたどる目次'))
    (DEST/'contents.html').write_text(contents)
    (DEST/'index.html').write_text(contents)
    print(f'執筆済み {len(written)}/{len(CHAPTERS)}頁、{len(mapped)}/{len(data["events"])}件 ({len(mapped)/len(data["events"]):.1%})')

if __name__ == '__main__':
    main()
