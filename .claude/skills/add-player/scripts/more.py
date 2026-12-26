import sys,pathlib
from playwright.sync_api import sync_playwright
url=pathlib.Path("docs/index.html").resolve().as_uri()
ALL="""()=>{const bad=[];let n=0,riv=0,ov=0;const f=document.getElementById('forces');
const vis=e=>!!e.offsetParent;
for(const d of DATA.decades){document.querySelector(`[data-d="${d}"]`).click();
 for(const k of [...document.querySelectorAll('#cv [data-key]')].map(x=>x.dataset.key)){
  if(f.hidden||true){const g=document.querySelector(`#cv [data-key="${k}"]`);if(!g)continue;f.querySelector('.fclose')?.click();if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('#right [data-forces]').click()}
  for(const b of f.querySelectorAll('[data-fmore]')){n++;const box=b.parentElement,top=!!b.closest('.ftop'),lim=top?12:8;riv+=top;
   const v=()=>[...box.querySelectorAll('.fcard')].filter(vis).length,tot=box.querySelectorAll('.fcard').length,L=()=>document.querySelectorAll('#flines path').length;
   const a=v();document.querySelector('#flines').innerHTML='';b.click();const o=v(),l1=L(),ex=b.getAttribute('aria-expanded');ov=Math.max(ov,f.scrollWidth-f.clientWidth);b.click();const c=v(),l0=L();
   if(a!==lim||o!==tot||c!==lim||tot-lim!==+b.dataset.fmore||ex!=='true'||(!top&&innerWidth>760&&l1<=l0)||!b.textContent.includes('ほか'))bad.push([d,k,a,o,c,tot,l1,l0]);}
 }} return {n,riv,ov,bad:bad.slice(0,5),nb:bad.length}}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]
    for name,kw in(('pc',dict(viewport={"width":1600,"height":960},device_scale_factor=2)),('sp',pw.devices["iPhone 13"])):
        p=b.new_page(**kw); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(url); p.evaluate("document.querySelector('[data-bulk=\"all\"]').click()")
        print(name,p.evaluate(ALL))
        if name=='pc':
            p.evaluate("()=>{document.querySelector('.fclose')?.click();document.querySelector('[data-d=\"2020s\"]').click();const g=document.querySelector('#cv [data-key=\"tsmc.fdy:MFG\"]');if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));document.querySelector('#right [data-forces]').click()}")
            p.wait_for_timeout(200); p.screenshot(path=sys.argv[1]+'/more0.png')
            p.locator('.fright [data-fmore]').first.click(); p.wait_for_timeout(200); p.screenshot(path=sys.argv[1]+'/more1.png')
    print('errors',errs); b.close()
