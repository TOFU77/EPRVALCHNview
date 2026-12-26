# 全ブロック×全年代。測る内容は以前と同じで、操作と計測をページ内で同期的に行う
import sys, pathlib, os
from concurrent.futures import ProcessPoolExecutor
from playwright.sync_api import sync_playwright
URL=pathlib.Path("docs/index.html").resolve().as_uri()
DEC=["1960s","1970s","1980s","1990s","2000s","2010s","2020s"]
JS="""([d0,DEC])=>{
 const J=q=>document.querySelector(q).click(), dec=d=>J(`[data-d="${d}"]`), w=document.getElementById('wrap');
 const row=key=>{const ck=key.split(':')[0],c=ck.split('.')[0]+'.',a=[...document.querySelectorAll('#cv .blk')];
  const g=a.find(x=>x.dataset.key===key)||a.find(x=>x.dataset.key.startsWith(ck+':'))||a.find(x=>x.dataset.key.startsWith(c));
  return g?[g.dataset.key,g.querySelector('.body').getBoundingClientRect().top]:null};
 const L=['MAT','MFG','DEV','SYS','SVC'], col=key=>document.querySelectorAll('#cv .colband')[L.indexOf(key.split(':')[1])].getBoundingClientRect().left;
 const out={cols:0,n:0,lost:0,absent:0,blocks:0,bad:[]}; J('[data-bulk="all"]'); dec(d0);
 const keys=[...document.querySelectorAll('#cv .blk')].map(x=>x.dataset.key), i=DEC.indexOf(d0);
 const path=[...DEC.slice(0,i).reverse(),...DEC,...DEC.slice(i).reverse()];
 for(const key of keys){ dec(d0); out.blocks++;
  const g=document.querySelector(`[data-key="${key}"] .body`); w.scrollTop+=g.getBoundingClientRect().top-w.getBoundingClientRect().top-220;
  const gl=g.getBoundingClientRect().left-w.getBoundingClientRect().left; if(gl<112||gl>w.clientWidth-150) w.scrollLeft+=gl-120;
  if(!document.querySelector(`.blk.sel[data-key="${key}"]`)) g.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  if(!document.querySelector(`.blk.sel[data-key="${key}"]`)) out.bad.push(['not selected',key]);
  const base=row(key), cx=col(key);
  let t=0; for(const d of path){ dec(d); if(t++===2||t===6) J('#tgMfg'); out.cols++; if(Math.abs(col(key)-cx)>1) out.bad.push(['col',d0,key,d,cx,col(key)]); const q=row(key); if(!q){out.absent++;continue} out.n++;
   if(Math.abs(q[1]-base[1])>1) out.bad.push([d0,key,d,base,q]);
   if(!document.querySelector('#cv .blk.sel')) out.lost++; }
  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'})); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));
 } return out}"""
def run(job):
    dev,d0=job; errs=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(); p=b.new_page(**(pw.devices["iPhone 13"] if dev=="iphone" else dict(viewport={"width":1600,"height":960})))
        p.on("pageerror",lambda e: errs.append(str(e))); p.goto(URL); r=p.evaluate(JS,[d0,DEC]); b.close()
    return job,r,errs
if __name__=="__main__":
    jobs=[(v,d) for d in DEC[::-1] for v in ("pc","iphone")]; tot=dict(n=0,lost=0,absent=0,blocks=0,cols=0); bad=[]; er=[]
    with ProcessPoolExecutor(max(1,min(4,(os.cpu_count() or 2)//2))) as ex:
        for job,r,e in ex.map(run,jobs):
            for k in tot: tot[k]+=r[k]
            bad+=[(job[0],)+tuple(x) for x in r["bad"]]; er+=e; print(job,{k:r[k] for k in tot},"bad",len(r["bad"]),flush=True)
    print("TOTAL",tot,"bad",len(bad),"errors",er); [print(x) for x in bad[:12]]
