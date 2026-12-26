import pathlib
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(); p=b.new_page(viewport={"width":1600,"height":960}); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-bulk="all"]')
    k='nvidia.cn:SYS'; p.evaluate("k=>document.querySelector(`#cv [data-key=\"${k}\"] .body`).dispatchEvent(new MouseEvent('click',{bubbles:true}))",k)
    # 空白の点：素材の列で、ブロックの無い所
    pt=p.evaluate("""()=>{const w=document.getElementById('wrap').getBoundingClientRect();for(let y=w.top+120;y<w.bottom-60;y+=13)for(let x=w.left+200;x<w.left+420;x+=17){const e=document.elementFromPoint(x,y);if(e&&document.getElementById('cv').contains(e)&&!e.closest('.blk,.ghost'))return [x,y]}return null}""")
    st=lambda: p.evaluate("()=>[document.getElementById('wrap').scrollLeft,document.getElementById('wrap').scrollTop,JSON.parse(localStorage.getItem('vcview.v2')).sel]")
    a=st(); p.mouse.move(*pt); p.mouse.down(); p.mouse.move(pt[0]-120,pt[1]-150,steps=8); p.mouse.up(); z=st()
    print('空白',pt,'ドラッグ前',a,'後',z)
    p.mouse.click(*pt); print('空白をクリック（ドラッグなし）→ 選択',st()[2])
    b.close()
