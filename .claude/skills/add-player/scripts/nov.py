import pathlib,sys
from playwright.sync_api import sync_playwright
T=sys.argv[1]; base=pathlib.Path("docs").resolve().as_uri()
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960}); p.on("pageerror",lambda e:errs.append(str(e)))
    p.goto(base+"/index.html?event=E120"); p.wait_for_timeout(300)
    s=p.evaluate("()=>({sel:JSON.parse(localStorage.getItem('vcview.v2')).sel,url:location.search,nov:document.getElementById('focusNovelize').getAttribute('href'),hid:document.getElementById('focusNovelize').hidden})"); print('event=E120 →',s)
    p.click('[data-launch]'); print('launcher link', p.locator('.launcher-novelize').get_attribute('href'))
    # 空白ドラッグでパン
    w=p.locator('#wrap').bounding_box(); y0=p.evaluate("document.getElementById('wrap').scrollTop"); p.keyboard.press('Escape')
    p.mouse.move(w['x']+w['width']-60,w['y']+w['height']-40); p.mouse.down(); p.mouse.move(w['x']+w['width']-60,w['y']+w['height']-240,steps=6); p.mouse.up()
    print('パン scrollTop',y0,'→',p.evaluate("document.getElementById('wrap').scrollTop"),'選択',p.evaluate("JSON.parse(localStorage.getItem('vcview.v2')).sel"))
    q=b.new_page(); q.on("pageerror",lambda e:errs.append(str(e))); q.goto(base+"/novelize/index.html"); print('目次',q.title(), q.locator('ol.contents li').count())
    q.goto(base+"/novelize/E001/index.html"); print('E001',q.title(),q.locator('article p').count(),'本編リンク',q.locator('a.back').get_attribute('href'))
    print('errors',errs); b.close()
