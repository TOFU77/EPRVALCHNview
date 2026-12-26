# 1社を外したとき、残りの行の並びが変わらないか（全社×全年代）。companyNextTo の連動などを見る
import sys, pathlib, json
from playwright.sync_api import sync_playwright
JS="""()=>{const out=[];const rows=()=>{const o=[];for(const k of [...document.querySelectorAll('#cv .blk')].map(x=>x.dataset.key.split('.')[0]))if(!o.includes(k))o.push(k);return o};
for(const d of DATA.decades){document.querySelector(`[data-d="${d}"]`).click();const base=rows();
 for(const c of base){const cb=()=>document.querySelector(`[data-co="${c}"]`);cb().click();const now=rows(),want=base.filter(x=>x!==c);
  if(now.join()!==want.join())out.push([d,c,want.join(' '),now.join(' ')]);cb().click()}}return out}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; p=b.new_page(viewport={"width":1600,"height":960}); p.on("pageerror",lambda e: errs.append(str(e)))
    p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); bad=[]
    for pre in ("featured","all"):
        p.click(f'[data-bulk="{pre}"]'); r=p.evaluate(JS); bad+=r
        for x in r[:5]: print(pre,x[0],'外した',x[1],'\n  期待',x[2],'\n  実際',x[3])
    print('hide bad',len(bad),'errors',errs); b.close()
