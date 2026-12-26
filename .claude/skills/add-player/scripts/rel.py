import sys,pathlib
from playwright.sync_api import sync_playwright
url=pathlib.Path("docs/index.html").resolve().as_uri()
JS="""()=>{const bad=[];let n=0,both=0,f=0;const R=document.getElementById('right'),FN=DATA.flows.map(x=>x.name);
for(const d of DATA.decades){document.querySelector(`[data-d="${d}"]`).click();const DL=DATA.links.filter(l=>l.decade===d);
 for(const k of [...document.querySelectorAll('#cv [data-key]')].map(x=>x.dataset.key)){const g=document.querySelector(`#cv [data-key="${k}"]`);if(!g)continue;if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));
  let sec='',role='';const G={};
  for(const e of R.children){if(e.tagName==='H4'){sec=e.textContent;role='';G[sec]={}}
   if(e.classList.contains('role')){role=e.textContent.includes('サプライヤ')?'up':'down';G[sec][role]={t:e.textContent,ks:[]}}
   if(e.classList.contains('plist')&&!sec.startsWith('同じ形')){if(!role){bad.push([d,k,sec,'群なし']);continue}
     G[sec][role].ks=[...e.querySelectorAll('li')].map(x=>x.dataset.go);for(const x of e.querySelectorAll('li')){n++;if(x.querySelector('.rel')||/undefined|\\$\\{/.test(x.textContent)||!FN.some(q=>x.querySelector('.why').textContent.startsWith(q)))bad.push([d,k,x.textContent.slice(0,80)])}
     const b=e.querySelector('[data-fmore]');if(b){f++;const v=()=>[...e.querySelectorAll('li')].filter(x=>x.offsetParent).length,a=v();b.click();const o=v();b.click();if(a!==8||o!==G[sec][role].ks.length||v()!==8)bad.push([d,k,'fold',a,o])}}}
  for(const [s,o] of Object.entries(G)){const m=s.match(/（(\\d+)）/);if(!m||!/^(接続済み|未接続|形だけ)/.test(s))continue;const u=o.up?.ks||[],w=o.down?.ks||[];const un=new Set([...u,...w]);both+=u.length+w.length-un.size;if(un.size!==+m[1])bad.push([d,k,s,un.size]);
   for(const r of Object.values(o))if(!r.t.includes(`（${r.ks.length}）`))bad.push([d,k,r.t]);
   if(s.startsWith('接続済み')){const eu=new Set(DL.filter(l=>l.to===k).map(l=>l.from)),ew=new Set(DL.filter(l=>l.from===k).map(l=>l.to));if(u.some(x=>!eu.has(x))||w.some(x=>!ew.has(x)))bad.push([d,k,'向き'])}}
 }}return {n,both,folds:f,nb:bad.length,bad:bad.slice(0,6)}}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]
    for name,kw in(('pc',dict(viewport={"width":1600,"height":960},device_scale_factor=2)),('sp',pw.devices["iPhone 13"])):
        p=b.new_page(**kw); p.on("pageerror",lambda e: errs.append(str(e))); p.goto(url); p.evaluate("document.querySelector('[data-bulk=\"all\"]').click()"); print(name,p.evaluate(JS))
        p.evaluate("()=>{const g=document.querySelector('#cv [data-key=\"tsmc.fdy:MFG\"]');if(!g.classList.contains('sel'))g.querySelector('.body').dispatchEvent(new MouseEvent('click',{bubbles:true}));const r=document.getElementById('right');[...r.querySelectorAll('h4')].find(x=>x.textContent.startsWith('接続済み')).scrollIntoView()}"); p.wait_for_timeout(200); p.screenshot(path=f"{sys.argv[1]}/rel_{name}.png")
    print('errors',errs); b.close()
