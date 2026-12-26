import sys,pathlib,json
from playwright.sync_api import sync_playwright
d=json.load(open('data/vc_data.json',encoding='utf-8'))
B=[(c['decade'],c['company'],f"{c['company']}.{c['segment']}:{b['layer']}",b) for c in d['chains'] for b in c['blocks']]
own={(x,k):co for x,co,k,b in B if b['layer']=='SYS' and b.get('own_use')}
SEL="([dec,k])=>{document.querySelector(`[data-d=\"${dec}\"]`).click();const g=document.querySelector(`[data-key=\"${k}\"]`);if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('[data-forces]').click();const F=q=>[...document.querySelectorAll(q+' .fcard')].map(x=>x.dataset.fkey);const r={cus:F('.fright'),sup:F('.fleft'),riv:F('.ftop'),note:(document.querySelector('.fright .ownuse')||{}).textContent};document.querySelector('.fclose').click();return r}"
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960},device_scale_factor=2); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-bulk="all"]'); bad=[]; n=0
    for (dec,k),co in own.items():
        r=p.evaluate(SEL,[dec,k]); out=[x for x in r['cus'] if x.split('.')[0]!=co]
        print(dec,k,'社内',[x for x in r['cus'] if x not in out],'外',out,'競合',len(r['riv']),r['note'][:30])
        if out or not r['note'] or '${' in r['note'] or '完成品を足すと' not in r['note']: bad.append((dec,k,out))
    # 供給側の一覧は8件で切れるため、接続候補の関数でも全件を見る
    for dec,co,k,q in B:
        if 'prod' not in q['in']: continue
        r=p.evaluate(SEL,[dec,k]); n+=1
        bad+=[(dec,k,'sup',s) for s in r['sup'] if (dec,s) in own and own[dec,s]!=co]
        txt=p.evaluate("()=>[...document.querySelectorAll('#right [data-go],#right [data-key]')].map(x=>x.dataset.go||x.dataset.key)")
        if dec=='2020s' and 'cloud' in k+'' or k.startswith('amazon.aws:SVC'): print(dec,k,'サプライヤ',r['sup'])
    print('buyers',n,'own',len(own),'bad',bad)
    p.evaluate(SEL,['2020s','amazon.aws:SYS']); print('既定',p.input_value('#ifOutSel')); p.click('[data-forces]'); p.screenshot(path=sys.argv[1]+'/srv.png'); p.keyboard.press('Escape')
    p.click('[data-if="out"]'); print('if 外販',p.evaluate(SEL,['2020s','amazon.aws:SYS'])['cus']); p.click('[data-if="clear"]'); print('戻す',p.evaluate(SEL,['2020s','amazon.aws:SYS'])['cus']); print(errs); b.close()
