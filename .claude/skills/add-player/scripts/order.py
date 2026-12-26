import sys, pathlib, json
from playwright.sync_api import sync_playwright
d=json.load(open('data/vc_data.json',encoding='utf-8')); L=[l['id'] for l in d['layers']]; C={c['id']:c for c in d['companies']}
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=1.5); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(pathlib.Path("docs/index.html").resolve().as_uri())
    for pre in ("featured","all"):
        p.click(f'[data-bulk="{pre}"]')
        for dec in d['decades']:
            p.click(f'[data-d="{dec}"]'); ks=p.evaluate("[...document.querySelectorAll('#cv .blk')].map(x=>x.dataset.key)")
            o=[]; m={}
            for k in ks:
                c=k.split('.')[0]; m[c]=min(m.get(c,9),L.index(k.split(':')[1])); o.append(c) if c not in o else None
            nt=d.get('companyNextTo',{}); bad_next=[c for c,t in nt.items() if c in o and t in o and o.index(c)!=o.index(t)+1]
            o=[c for c in o if c not in nt or nt[c] not in o]
            key=[(m[c],d['types'].index(C[c]['type'])) for c in o]
            key=key if not bad_next else [(9,9),(0,0)]
            print(pre,dec,"sorted" if key==sorted(key) else "BAD",len(o)); 
            if pre=="featured" and dec=="2020s": print("  ",[C[c]['name'] for c in o]); p.screenshot(path=sys.argv[1]+"/order.png")
    print(errs); b.close()
