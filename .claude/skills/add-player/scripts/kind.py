import sys, pathlib, json
from playwright.sync_api import sync_playwright
d=json.load(open('data/vc_data.json',encoding='utf-8')); B={(c['decade'],f"{c['company']}.{c['segment']}:{b['layer']}"):b for c in d['chains'] for b in c['blocks']}
LK={(l['decade'],l['from'],l['to']) for l in d['links']}
SEL="([dec,k])=>{document.querySelector(`[data-d=\"${dec}\"]`).click();const g=document.querySelector(`[data-key=\"${k}\"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('[data-forces]').click();const F=q=>[...document.querySelectorAll(q+' .fcard')].map(x=>x.dataset.fkey);const r={cus:F('.fright'),sup:F('.fleft'),riv:F('.ftop'),subs:F('.fbot2'),G:[...document.querySelectorAll('.fleft .fgh')].map(x=>x.textContent)};document.querySelector('.fclose').click();return r}"
hit=lambda a,b: bool(set(a or [])&set(b or []))
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=1.5); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-bulk="all"]'); bad=[]; n=0
    for (dec,k),q in B.items():
        if not(q['layer']=='SYS' or 'prod' in q['in']): continue
        r=p.evaluate(SEL,[dec,k]); n+=1; co=k.split('.')[0]+'.'
        for x in r['riv']:
            if q.get('kind') and not hit(q['kind'],B[dec,x].get('kind')): bad.append((dec,k,'riv',x))
        for x in r['cus']:
            o=B[dec,x]
            if q['out'][0]=='prod' and k.split(':')[0]!=x.split(':')[0] and (dec,k,x) not in LK and not hit(q.get('kind'),o.get('buys_kind')): bad.append((dec,k,'cus',x))
        for x in r['sup']:
            o=B[dec,x]
            if o['out'][0]=='prod' and k.split(':')[0]!=x.split(':')[0] and (dec,x,k) not in LK and not hit(o.get('kind'),q.get('buys_kind')): bad.append((dec,k,'sup',x))
        if dec in('2010s','2020s') and q['layer']=='SYS': print(dec,k,q.get('kind'),'| 競合',[x.split(':')[0] for x in r['riv']],'| 顧客',[x.split(':')[0] for x in r['cus']][:8])
    for (dec,k),q in B.items():
        if q.get('kind')==['autoparts']: print('PARTS',dec,p.evaluate(SEL,[dec,k])['cus'])
    for k in ('nvidia.cn:DEV','intel.ccg:DEV','samsung.mem:DEV','renesas.auto:DEV','st.apms:DEV','tsmc.fdy:MFG','asml.sys:MFG','tel.spe:MFG','tok.mat:MAT','arm.lic:DEV','synopsys.eda:SVC','google.cloud:SVC','microsoft.win:SVC'): print('TRADE',k,[x.split(':')[0] for x in p.evaluate(SEL,['2020s',k])['riv']])
    print("checked",n,"bad",bad[:10])
    for dec in('1990s','2000s','2010s','2020s'): r=p.evaluate(SEL,[dec,'sony.is:DEV']); print('センサ',dec,'競合',r['riv'],'顧客',r['cus'])
    for k in ('onsemi.isg:DEV','omnivision.cis:DEV','onsemi.psg:DEV'): r=p.evaluate(SEL,['2020s',k]); print(k,'競合',r['riv'],'顧客',r['cus'])
    print([x for x in p.evaluate(SEL,['2020s','toyota.auto:SYS'])['G']])
    p.evaluate(SEL,['2020s','toyota.auto:SYS']); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/k1.png'); p.keyboard.press('Escape'); p.evaluate(SEL,['2020s','sony.is:DEV']); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/k2.png'); print(errs); b.close()
