import sys,pathlib
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(); p=b.new_page(**pw.devices["iPhone 13"]); p.goto(pathlib.Path("docs/index.html").resolve().as_uri()); p.click('[data-launch]'); p.locator('.lev').first.click(); p.evaluate("document.querySelector('#right [data-forces]').click()")
    print('はみ出し',p.evaluate("()=>{let m=0;const f=document.getElementById('forces');for(const x of [...document.querySelectorAll('.lev')]){x.click();m=Math.max(m,f.scrollWidth-f.clientWidth)}return m}"))
    print(p.evaluate("()=>{const o={};const f=document.getElementById('forces');for(const x of [...document.querySelectorAll('.lev')]){x.click();const R=f.getBoundingClientRect().right;f.querySelectorAll('.fgrid *,.fhead *,.fnote').forEach(e=>{const v=e.getBoundingClientRect().right-R;if(v>0.5){const k=e.tagName+'.'+e.className;o[k]=Math.max(o[k]||0,Math.round(v))}})}return o}"))
    p.locator('.lev',has_text='HBM3E を NVIDIA').tap(); p.click('#launcherClose'); p.screenshot(path=sys.argv[1]+'/over.png'); b.close()
