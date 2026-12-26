import sys, pathlib
from playwright.sync_api import sync_playwright
d=sys.argv[1]; url=pathlib.Path("docs/index.html").resolve().as_uri()
POS="""()=>{const g=document.querySelector('#cv .blk.sel .body'); if(!g) return null; const r=g.getBoundingClientRect(),w=document.getElementById('wrap').getBoundingClientRect();
 const b=document.getElementById('focusGroup').getBoundingClientRect(); return [r.left-w.left,r.top-w.top,b.top-r.top].map(v=>Math.round(v*10)/10)}"""
SEL="k=>document.querySelector(`[data-key=\"${k}\"] .body`).dispatchEvent(new MouseEvent('click',{bubbles:true}))"
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; fails=[]; seen=[]; gone=[]
    for name,opt in (("pc",dict(viewport={"width":1600,"height":960})),("small",dict(viewport={"width":1280,"height":720})),("iphone",pw.devices["iPhone 13"])):
        p=b.new_page(**opt); p.on("pageerror", lambda e: errs.append(str(e)))
        for key in ("nvidia.cn:DEV","tsmc.fdy:MFG","apple.mac:SYS","shinetsu.mat:MAT","google.cloud:SVC"):
          for off in (150,400):
            p.goto(url); p.evaluate("localStorage.clear()"); p.reload()
            p.evaluate("document.querySelector('[data-bulk=all]').click()")
            p.evaluate(SEL,key)
            # ブロックを画面内の off px の高さ、見える横位置に置く
            p.evaluate("""([k,off])=>{const w=document.getElementById('wrap'),g=document.querySelector('#cv .blk.sel .body').getBoundingClientRect(),r=w.getBoundingClientRect();
              w.scrollTop+=g.top-r.top-off; if(g.left<r.left+172||g.right>r.right) w.scrollLeft+=g.left-r.left-180;}""",[key,off])
            base=p.evaluate(POS)
            def chk(step):

                q=p.evaluate(POS)
                if q is None: gone.append((key,step)); return
                seen.append(step)
                if abs(q[1]-base[1])>1 or abs(q[0]-base[0])>1: fails.append((name,key,off,step,base,q))
            J=lambda sel:p.evaluate("s=>document.querySelector(s).click()",sel)
            J('#focusBtn'); chk('focus'); 
            if name=="pc" and key=="nvidia.cn:DEV" and off==400: p.screenshot(path=d+"/an_focus.png")
            J('#focusOff'); chk('unfocus')
            for dec in ('2010s','2000s','2010s','2020s'): J(f'[data-d="{dec}"]'); chk(dec)
            if p.evaluate(POS) is None: p.evaluate(SEL,key); p.evaluate("()=>0"); continue
            J('#focusBtn'); J('[data-d="2010s"]'); chk('focus+2010s'); J('[data-d="2020s"]'); chk('focus+2020s'); p.keyboard.press('Escape'); chk('esc')
            for t in ('#tgCompact','#tgDiff','#tgLinks','#tgTheme','[data-bulk=featured]','[data-bulk=all]','#tgMfg','#tgMfg'):
                J(t); chk(t)
                if p.evaluate(POS) is None: break
        # 転換点は、これまでどおり移動する
        J=lambda sel:p.evaluate("s=>document.querySelector(s).click()",sel)
        J('[data-launch]'); p.evaluate("[...document.querySelectorAll('.lev')].find(x=>x.textContent.includes('純粋ファウンドリ')).click()")
        p.wait_for_function("()=>{const r=document.querySelector('#cv .blk.sel').getBoundingClientRect();const w=document.getElementById('wrap').getBoundingClientRect();return r.top>=w.top+54&&r.bottom<innerHeight-40}")
        print(name,"jump ok",p.evaluate(POS))
        p.close()
    print("measured",len(seen),"gone",sorted(set(gone)),"fails",len(fails)); [print(" ",f) for f in fails[:30]]; print("errors",errs); b.close()
