import sys, pathlib
from playwright.sync_api import sync_playwright
d=sys.argv[1]; url=pathlib.Path("docs/index.html").resolve().as_uri()
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]
    p=b.new_page(viewport={"width":1600,"height":960}, device_scale_factor=2); p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(url)
    p.click('[data-launch]'); n=p.locator('.lev').count()
    print("items",n,"scrollable",p.evaluate("(()=>{const l=document.getElementById('launcherList');return [l.scrollHeight,l.clientHeight,l.scrollTop]})()"))
    # 全件を押して、年代と選択が合うか
    res=p.evaluate("""()=>{const out={bad:[],fallback:[]};
      for(const x of [...document.querySelectorAll('.lev')]){x.click();
        const s=JSON.parse(localStorage.getItem('vcview.v2')), e=DATA.events.slice().sort((a,b)=>a.year-b.year)[+x.dataset.li];
        const key=`${e.company}.${e.segment}:${e.layer}`, on=document.querySelector('.lev.on');
        if(s.decade!==e.decade||!s.sel||!document.querySelector('#cv .blk.sel')||on!==x) out.bad.push([e.year,key,s.decade,s.sel]);
        else if(s.sel!==key) out.fallback.push([e.year,key,s.sel]);}
      return out}""")
    print("bad",res["bad"]); print("fallback",res["fallback"])
    p.evaluate("localStorage.clear()"); p.reload()
    p.click('[data-launch]')
    p.locator('.lev',has_text='純粋ファウンドリとして設立').click()
    p.wait_for_function("(()=>{const r=document.querySelector('#cv .blk.sel').getBoundingClientRect();return r.top>110&&r.bottom<900})()")
    p.screenshot(path=d+"/l1.png")
    r0=p.locator('#launcher').bounding_box(); p.mouse.move(r0['x']+60,r0['y']+12); p.mouse.down(); p.mouse.move(900,200,steps=4); p.mouse.move(5000,200); p.mouse.up()
    print("drag",r0,p.locator('#launcher').bounding_box())
    p.click('#launcherClose'); print("closed",p.locator('#launcher').is_hidden())
    p.click('[data-launch]'); p.keyboard.press('Escape'); print("esc",p.locator('#launcher').is_hidden())
    p.locator('.ev').first.click(); print("bar ok",p.locator('#cv .blk.sel').count())
    # 5つの力を開いたまま押すと、5つの力のまま移る
    p.click('[data-forces]'); p.click('[data-launch]'); p.locator('.lev').first.click(); print("forces hidden (want False)",p.locator('#forces').is_hidden())
    m=b.new_page(**pw.devices["iPhone 13"]); m.on("pageerror", lambda e: errs.append(str(e))); m.goto(url)
    m.tap('[data-launch]'); m.locator('.lev',has_text='HBM3E を NVIDIA').tap()
    m.wait_for_function("(()=>{const r=document.querySelector('#cv .blk.sel').getBoundingClientRect();const l=document.getElementById('launcher').getBoundingClientRect();return r.top>90&&r.bottom<l.top&&r.left>=100&&r.left<250})()")
    m.screenshot(path=d+"/l2.png"); print("mobile blk",m.locator('#cv .blk.sel').bounding_box(),"launcher",m.locator('#launcher').bounding_box())
    print("errors",errs); b.close()
