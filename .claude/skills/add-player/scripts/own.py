import sys, pathlib, json
from playwright.sync_api import sync_playwright
url=pathlib.Path("docs/index.html").resolve().as_uri(); d=json.load(open('data/vc_data.json',encoding='utf-8'))
blk=[(c['decade'],f"{c['company']}.{c['segment']}:DEV",b.get('own_use',False)) for c in d['chains'] for b in c['blocks'] if b['layer']=='DEV' and 'semi' in b['out']]
SEL="([dec,k])=>{document.querySelector(`[data-d=\"${dec}\"]`).click();const g=document.querySelector(`[data-key=\"${k}\"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('[data-forces]').click();const own=k.split('.')[0];const F=q=>[...document.querySelectorAll(q+' .fcard')].map(x=>x.dataset.fkey);const r={cus:F('.fright').filter(x=>x.split('.')[0]!==own),sup:F('.fleft'),riv:F('.ftop'),g:document.querySelector('.fright .gauge b').textContent,note:!!document.querySelector('.fright .ownuse')};document.querySelector('.fclose').click();return r}"
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=1.5); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(url); p.click('[data-bulk="all"]')
    bad=[]; own={(x,k) for x,k,o in blk if o}; zero=[]
    for dec,k,o in blk:
        r=p.evaluate(SEL,[dec,k])
        if o and (r['cus'] or not r['note']): bad.append((dec,k,r['cus']))
        if not o and r['note']: bad.append((dec,k,'note'))
        if not o and not r['cus']: zero.append((dec,k))
        if o: print(dec,k,"買い手",r['g'],"競合",len(r['riv']))
    # 買う側から見て、自社向けチップが他社のサプライヤ候補に出ないこと
    for c in d['chains']:
        for q in c['blocks']:
            if 'semi' not in q['in']: continue
            k=f"{c['company']}.{c['segment']}:{q['layer']}"; r=p.evaluate(SEL,[c['decade'],k])
            for s in r['sup']:
                if (c['decade'],s) in own and s.split('.')[0]!=c['company']: bad.append((c['decade'],k,'supplier',s))
    print("blocks",len(blk),"own",len(own),"bad",bad); print("外販ありで顧客候補なし",zero)
    print("TPU 2020s vs rivals", 'nvidia.cn:DEV' in p.evaluate(SEL,["2020s","google.cloud:DEV"])['riv'], "trainium rival", 'nvidia.cn:DEV' in p.evaluate(SEL,["2020s","amazon.aws:DEV"])['riv'])
    p.evaluate(SEL,["2020s","amazon.aws:DEV"]); print("既定の選択",p.input_value('#ifOutSel'))
    p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+"/own1.png"); p.keyboard.press('Escape')
    p.click('[data-if="out"]'); r=p.evaluate(SEL,["2020s","amazon.aws:DEV"]); print("if 外販",len(r['cus']),r['g'],r['cus'][:4])
    p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+"/own2.png"); p.keyboard.press('Escape')
    r=p.evaluate(SEL,["2020s","sony.gns:SYS"]); print("PS5 のサプライヤに Trainium（if）",'amazon.aws:DEV' in r['sup'])
    p.evaluate(SEL,["2020s","amazon.aws:DEV"]); p.click('[data-if="clear"]'); print("if を消すと",len(p.evaluate(SEL,["2020s","amazon.aws:DEV"])['cus'])); print(errs); b.close()
