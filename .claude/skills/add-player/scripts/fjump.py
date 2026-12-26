import sys,pathlib
from playwright.sync_api import sync_playwright
url=pathlib.Path("docs/index.html").resolve().as_uri(); d=sys.argv[1]
VIS="""(()=>{const w=document.getElementById('wrap').getBoundingClientRect(),g=document.querySelector('#cv .blk.sel');if(!g)return null;const r=(g.querySelector('.body')||g).getBoundingClientRect();return {ok:r.top>=w.top&&r.bottom<=w.bottom&&r.left>=w.left&&r.left<w.right,key:g.dataset.key}})()"""
ST="""()=>{const s=JSON.parse(localStorage.getItem('vcview.v2')),f=document.getElementById('forces');return {dec:s.decade,sel:s.sel,open:!f.hidden,ck:(document.querySelector('#forces .fblock.on')||{dataset:{}}).dataset.ckey,head:(document.querySelector('.fhead')||{}).textContent,top:f.scrollTop,n:document.querySelectorAll('#forces .fgrid').length}}"""
def settle(p):
    p.evaluate("()=>new Promise(r=>{const w=document.getElementById('wrap');let l=[-1,-1],c=0;const f=()=>{const n=[w.scrollTop,w.scrollLeft];c=n[0]===l[0]&&n[1]===l[1]?c+1:0;l=n;c>8?r():requestAnimationFrame(f)};f()})")
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; bad=[]
    for name,kw in(('pc',dict(viewport={"width":1600,"height":960},device_scale_factor=2)),('sp',pw.devices["iPhone 13"])):
        p=b.new_page(**kw); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(url)
        p.click('[data-launch]'); p.locator('.lev').first.click(); assert p.locator('#forces').is_hidden()   # 閉じているときは今までどおり
        settle(p); p.evaluate("document.querySelector('#right [data-forces]').click()")
        n=p.locator('.lev').count()
        # 全件：5つの力のまま、年代・ブロックが一致
        r=p.evaluate("""(ST)=>{const st=eval('('+ST+')'),o=[];const E=DATA.events.slice().sort((a,b)=>a.year-b.year);for(const x of [...document.querySelectorAll('.lev')]){document.getElementById('forces').scrollTop=200;x.click();const s=st(),e=E[+x.dataset.li];if(!s.open||s.dec!==e.decade||s.ck!==s.sel||!s.sel||s.sel.split(':')[0]!==e.company+'.'+e.segment||!s.head.includes(e.decade)||s.top||s.n!==1||document.querySelector('.lev.on')!==x)o.push([e.title,s])}return o}""",ST)
        bad+=[(name,x) for x in r]
        # 閉じたら、移った先のブロックが見えている（25件おき。閉じる操作は × と Esc を交互に）
        for j,i in enumerate(range(0,n,25 if name=='pc' else 40)):
            if p.locator('#forces').is_hidden(): p.evaluate("document.querySelector('#right [data-forces]').click()")
            p.evaluate("i=>document.querySelectorAll('.lev')[i].click()",i); s=p.evaluate(ST); settle(p)
            if j%2: p.keyboard.press('Escape')
            else: p.evaluate("document.querySelector('.fclose').click()")
            v=p.evaluate(VIS)
            if not v or not v['ok'] or v['key']!=s['sel'] or not p.locator('#forces').is_hidden(): bad.append((name,'close',i,s['sel'],v))
        # 下の帯
        p.evaluate("document.querySelector('#right [data-forces]').click()"); p.evaluate("[...document.querySelectorAll('.ev')].at(-1).click()"); s=p.evaluate(ST)
        if not s['open'] or s['ck']!=s['sel']: bad.append((name,'bar',s))
        # 右の一覧
        p.evaluate("document.querySelector('#right [data-go]').click()"); s=p.evaluate(ST)
        if not s['open'] or s['ck']!=s['sel']: bad.append((name,'right',s))
        # 5つの力のカード → 閉じる（参考）
        if name=='pc':
            hid=0
            for i in range(0,n,12):
                p.evaluate("i=>document.querySelectorAll('.lev')[i].click()",i); settle(p); p.evaluate("(document.querySelector('.fright .fcard')||document.querySelector('.ftop .fcard')||document.querySelector('.fblock')).click()"); settle(p); hid+=not p.evaluate(VIS)['ok']
            print('カードで移ったあと画面外',hid,'/',len(range(0,n,12)))
            p.evaluate("()=>[...document.querySelectorAll('.lev')].find(x=>x.textContent.includes('純粋ファウンドリとして設立')).click()"); settle(p)
        p.screenshot(path=f"{d}/fj_{name}.png")
    print('items',n,'bad',bad[:6],len(bad),errs); b.close()
