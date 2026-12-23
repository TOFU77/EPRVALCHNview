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
FIELDS = ('company', 'year', 'segment', 'layer', 'title')
LINK = re.compile(r'\[([^\]]+)\]\((https://[^\s)]+)\)')

def key(event):
    return json.dumps([event[k] for k in FIELDS], ensure_ascii=False, separators=(',', ':'))

def mapping(data):
    current = {key(e) for e in data['events']}
    covered = set()
    result = {}
    for c in CHAPTERS:
        for e in c['events']:
            k = key(e)
            if k in covered: raise ValueError(f'重複: {e}')
            covered.add(k)
            if k not in current: raise ValueError(f'転換点の変更を確認してください: {e}')
            if (HERE / 'manuscripts' / (c['id'] + '.md')).exists():
                result[k] = c['id']
    return result

def esc(s):
    return html.escape(str(s), quote=True)

def inline(s):
    out, i = [], 0
    for m in LINK.finditer(s):
        out += [esc(s[i:m.start()]), f'<a href="{esc(m[2])}" target="_blank" rel="noopener noreferrer">{esc(m[1])}</a>']
        i = m.end()
    return ''.join(out) + esc(s[i:])

def page(title, css, depth, body):
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<title>{esc(title)} — {SERIES}</title><link rel="stylesheet" href="{css}"></head>
<body><header class="masthead"><a class="series" href="{depth}contents.html">{SERIES}</a><a class="back" href="{depth}../">本編に戻る</a></header>
{body}
</body></html>
'''

def read(c):
    path = HERE / 'manuscripts' / (c['id'] + '.md')
    if not path.exists(): return None
    title, *paras = path.read_text().strip().split('\n\n')
    assert title == '# ' + c['title'], path
    assert paras, path
    return paras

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
    for i,(c,paras) in enumerate(written):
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
            sources.append(f'<li>{label}</li>')
        body = f'''<main><header><div class="chapter">第{i+1}頁　{span}年</div><h1>{esc(c['title'])}</h1></header><hr>
<article>{article}</article>
<nav class="pages" aria-label="ページ移動">{page_link(i-1,'‹ 前の頁')}<a class="page-count" href="../contents.html">{i+1} / {len(written)}</a>{page_link(i+1,'次の頁 ›')}</nav>
<details><summary>本編の対応する転換点（{len(years)}件）</summary>
<p>本編に収録された出来事をもとに再構成した読み物です。実際に現地で取材した記録ではありません。本文のリンクは関連するWikipediaの項目です。</p><ul>{''.join(sources)}</ul></details>
<footer class="reader-copy">© 2026 福田徹 · <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.ja" target="_blank" rel="license noopener noreferrer">CC BY-NC 4.0</a></footer></main>'''
        dest = DEST / c['id']
        dest.mkdir(exist_ok=True)
        (dest / 'index.html').write_text(page(c['title'],'../style.css','../',body))
    body = f'<main><h1>目次</h1><p class="chapter">全{len(written)}頁 · {len(mapped)}件の転換点</p><ol class="contents">{"".join(toc)}</ol></main>'
    (DEST/'contents.html').write_text(page('目次','style.css','',body))
    if written:
        (DEST/'index.html').write_text(page(SERIES,'style.css','',f'<main><h1>{SERIES}</h1><p><a class="page-link" href="{written[0][0]["id"]}/">第一頁から読む</a></p><p><a href="contents.html">目次から選ぶ</a></p></main>'))
    print(f'執筆済み {len(written)}/{len(CHAPTERS)}頁、{len(mapped)}/{len(data["events"])}件 ({len(mapped)/len(data["events"]):.1%})')

if __name__ == '__main__':
    main()
