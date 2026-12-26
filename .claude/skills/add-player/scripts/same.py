import pathlib,sys
from playwright.sync_api import sync_playwright
JS="""()=>{const o={};for(const d of DATA.decades){document.querySelector('.fclose')?.click();document.querySelector(`[data-d="${d}"]`).click();for(const k of [...document.querySelectorAll('#cv [data-key]')].map(x=>x.dataset.key)){document.querySelector('.fclose')?.click();const g=document.querySelector(`#cv [data-key="${k}"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('#right [data-forces]').click();const F=q=>[...document.querySelectorAll(q)].map(x=>x.dataset.fkey||x.dataset.ckey).sort().join();o[d+' '+k]=[F('.fleft .fcard'),F('.fright .fcard'),F('.ftop .fcard'),F('.fbots .fcard'),F('.fcenter .fblock')]}}return o}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); R=[]
    for u in(sys.argv[1]+'/base/index.html','docs/index.html'):
        p=b.new_page(viewport={"width":1600,"height":960}); p.goto(pathlib.Path(u).resolve().as_uri()); p.click('[data-bulk="all"]'); R.append(p.evaluate(JS))
    N=lambda v:v
    srt=lambda v:[','.join(sorted(x.split(','))) for x in v]
    a={N([k])[0]:srt(N(v)) for k,v in R[0].items()}; c={k:srt(v) for k,v in R[1].items()}
    sp=lambda x:{y for y in x.split(',') if y}
    for k in sorted(a.keys()|c.keys()):
        if a.get(k)==c.get(k): continue
        if not a.get(k) or not c.get(k): print(k,('追加 '+str([x.split(',') for x in c[k]])) if k in c else '削除'); continue
        print(k,' '.join(f"{n}(-{sorted(sp(x)-sp(y))} +{sorted(sp(y)-sp(x))})" for n,x,y in zip(('供給','顧客','競合','参入代替','中央'),a[k],c[k]) if x!=y))
    print('ブロック',len(a),len(c)); b.close()
