import sys, pathlib, json
from playwright.sync_api import sync_playwright
d=json.load(open('data/vc_data.json',encoding='utf-8'))
SEL="([dec,k])=>{document.querySelector(`[data-d=\"${dec}\"]`).click();const g=document.querySelector(`[data-key=\"${k}\"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('[data-forces]').click();const F=q=>[...document.querySelectorAll(q+' .fcard')].map(x=>x.dataset.fkey);const G=[...document.querySelectorAll('.fleft .fgh')].map(x=>x.textContent);const r={cus:F('.fright'),sup:F('.fleft'),riv:F('.ftop'),subs:F('.fbot2'),G,gs:document.querySelector('.fleft .gauge b').textContent,gc:document.querySelector('.fright .gauge b').textContent};document.querySelector('.fclose').click();return r}"
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=1.5); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-bulk="all"]')
    for c in d['chains']:
        for q in c['blocks']:
            if 'semi' in q['out'] and set(q['themes'])&{'T12','T13'} and c['company']!='nvidia':
                k=f"{c['company']}.{c['segment']}:{q['layer']}"; r=p.evaluate(SEL,[c['decade'],k]); ext=[x for x in r['cus'] if not x.startswith(c['company']+'.')]
                print("EMPTY" if not ext else "ok",c['decade'],k,q['label'],"買い手",r['gc'],len(ext),"競合",[x.split(':')[0] for x in r['riv']][:9] if q['layer']=='SYS' else len(r['riv']))
    for dec,k in (("1990s","dell.csg:SYS"),("2010s","hp.ps:SYS"),("2020s","dell.isg:SYS"),("2020s","apple.mac:SYS")):
        r=p.evaluate(SEL,[dec,k]); print(dec,k,"供給者",r['gs'],r['G'],"競合",[x.split(':')[0] for x in r['riv']])
    for k in ('samsung.mem:SYS','samsung.mem:DEV','nvidia.cn:DEV','intel.dc:DEV','tsmc.fdy:MFG','dell.isg:SYS','synopsys.eda:SVC'): print('代替',k,p.evaluate(SEL,['2020s',k])['subs'])
    for q in (('2000s','apple.iphone:SYS'),('2010s','apple.iphone:SYS'),('2020s','apple.iphone:SYS'),('2010s','samsung.mx:SYS'),('2020s','samsung.mx:SYS')):
        r=p.evaluate(SEL,list(q)); print('PHONE',q,r['gs'],r['G'],'競合',[x.split(':')[0] for x in r['riv']])
    for q in ('skhynix.dram:DEV','micron.mem:SYS'): print('PHONE in',q,[x for x in p.evaluate(SEL,['2020s',q])['cus']])
    for q in [(x,'toyota.auto:SYS') for x in ('1980s','1990s','2000s','2010s','2020s')]+[(x,'denso.auto:SYS') for x in ('1990s','2000s','2010s','2020s')]+[('2020s','apple.mac:SYS')]:
        r=p.evaluate(SEL,list(q)); print('CAR',q,r['gs'],r['G'],'競合',[x.split(':')[0] for x in r['riv']])
    for q in (('2010s','sony.is:DEV'),('2020s','sony.is:DEV'),('1990s','infineon.atv:DEV'),('2020s','infineon.atv:DEV'),('2020s','rohm.sc:DEV'),('2020s','melco.dev:DEV'),('2020s','st.apms:DEV'),('2020s','ti.semi:DEV'),('2020s','samsung.mem:SYS')): print('CAR in',q,[x for x in p.evaluate(SEL,list(q))['cus']])
    p.evaluate(SEL,['2020s','toyota.auto:SYS']); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/car1.png'); p.keyboard.press('Escape'); p.evaluate(SEL,['2010s','toyota.auto:SYS']); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/car2.png'); p.keyboard.press('Escape')
    p.evaluate(SEL,["2020s","dell.isg:SYS"]); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+"/mem1.png"); p.keyboard.press('Escape')
    p.evaluate(SEL,["2020s","samsung.mem:SYS"]); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+"/mem2.png"); print(errs); b.close()
