import sys,pathlib,json
from playwright.sync_api import sync_playwright
d=json.load(open('data/vc_data.json',encoding='utf-8')); B={(c['decade'],f"{c['company']}.{c['segment']}:{b['layer']}"):b for c in d['chains'] for b in c['blocks']}
SEL="([dec,k])=>{document.querySelector(`[data-d=\"${dec}\"]`).click();const g=document.querySelector(`[data-key=\"${k}\"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('[data-forces]').click();const F=q=>[...document.querySelectorAll(q+' .fcard')].map(x=>x.dataset.fkey);const r={riv:F('.ftop'),ent:F('.fbot1'),sub:F('.fbot2'),cus:F('.fright'),sup:F('.fleft')};document.querySelector('.fclose').click();return r}"
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=2); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-bulk="all"]'); bad=[]; n=0
    for (dec,k),q in B.items():
        if q['layer']!='MAT': continue
        r=p.evaluate(SEL,[dec,k]); n+=1
        for t in('riv','ent','sub'): bad+=[(dec,k,t,x) for x in r[t] if not set(q['kind'])&set(B[dec,x]['kind'])]
        bad+=[(dec,k,t,x) for t in('cus','sup') for x in r[t] if x.endswith(':MAT')]
        exp={x for (e,x),o in B.items() if e==dec and o['layer']=='MAT' and x!=k and set(o['kind'])&set(q['kind'])}
        if exp-set(r['riv']): bad.append((dec,k,'欠け',exp-set(r['riv'])))
        if dec in('2000s','2020s'): print(dec,k,q['kind'],'競合',[x[:-4] for x in r['riv']],'代替',[x[:-4] for x in r['sub']],'顧客',len(r['cus']))
    print('checked',n,'bad',bad,errs); p.evaluate(SEL,['2020s','shinetsu.mat:MAT']); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/mat.png'); b.close()
