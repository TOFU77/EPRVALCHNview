import sys,pathlib
from playwright.sync_api import sync_playwright
T=sys.argv[1]; url=pathlib.Path('docs/index.html').resolve().as_uri()
ST="""()=>{const s=JSON.parse(localStorage.getItem('vcview.v2')),on=[];for(const c of DATA.companies)for(const g of c.segments)if(!s.off[c.id]&&!s.segOff[c.id+'.'+g.id])on.push(c.id+'.'+g.id);
const box=[...document.querySelectorAll('[data-co]')].filter(x=>x.checked).map(x=>x.dataset.co).sort();
return {on,box,dec:s.decade,sel:s.sel,dom:Object.fromEntries([...document.querySelectorAll('[data-dom]')].map(b=>[b.dataset.dom,b.className.replace('dom ','')])),vis:[...new Set([...document.querySelectorAll('#cv [data-key]')].map(x=>x.dataset.key.split(':')[0]))]}}"""
POS="k=>{const g=document.querySelector(`#cv [data-key=\"${k}\"] .body`);if(!g)return null;const r=g.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top)]}"
CLICK="k=>document.querySelector(`#cv [data-key=\"${k}\"] .body`).dispatchEvent(new MouseEvent('click',{bubbles:true}))"
# 右の一覧の「接続済み」「未接続の有力候補」に載る相手
PART="""()=>{const o=new Set();let s='';for(const e of document.getElementById('right').children){if(e.tagName==='H4')s=e.textContent;if(e.classList.contains('plist')&&/^(接続済み|未接続)/.test(s))e.querySelectorAll('li').forEach(x=>o.add(x.dataset.go.split(':')[0]))}return {p:[...o],hid:document.querySelectorAll('#right .hid').length}}"""
def settle(p): p.evaluate("()=>new Promise(r=>{const w=document.getElementById('wrap');let l=-1,c=0;const f=()=>{const n=w.scrollTop;c=n===l?c+1:0;l=n;c>10?r():requestAnimationFrame(f)};f()})")
SEEN="""([k,ps])=>{const w=document.getElementById('wrap').getBoundingClientRect(),T=w.top+54,B=w.bottom,H=B-T;const R=g=>g.querySelector('.body').getBoundingClientRect();const me=R(document.querySelector(`#cv [data-key="${k}"]`));const go=new Set([...document.querySelectorAll('#right .plist li')].map(x=>x.dataset.go));
const rs=[...document.querySelectorAll('#cv .blk.linked,#cv .blk.cand')].map(R);const inn=(r,t)=>r.top>=t-1&&r.bottom<=t+H+14;const n=rs.filter(r=>inn(r,T)).length;let best=0;for(const r of rs)for(const t of [r.top-10,r.bottom+10-H])if(me.top-9>=t&&me.bottom+9<=t+H)best=Math.max(best,rs.filter(q=>q.top-9>=t&&q.bottom+24<=t+H).length);return {me:inn(me,T),n,best,all:rs.length}}"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); errs=[]; bad=[]; steps=0; far=0
    for name,kw in(('pc',dict(viewport={"width":1600,"height":960},device_scale_factor=2)),('sp',pw.devices['iPhone 13'])):
        p=b.new_page(**kw); p.on('pageerror',lambda e:errs.append(str(e))); p.goto(url)
        D=p.evaluate("()=>({doms:DATA.domains.map(d=>d.id),seg:Object.fromEntries(DATA.companies.flatMap(c=>c.segments.map(s=>[c.id+'.'+s.id,s.domains]))),ch:Object.fromEntries(DATA.decades.map(d=>[d,DATA.chains.filter(c=>c.decade===d).map(c=>c.company+'.'+c.segment)]))})")
        C=lambda s:p.evaluate("q=>document.querySelector(q).click()",s); M=lambda d:{k for k,v in D['seg'].items() if d in v}; ALL=set(D['seg'])
        def chk(tag,want,only=None,extra=()):
            s=p.evaluate(ST); on=set(s['on'])
            if on!=want: bad.append((name,tag,'事業',sorted(on^want)[:6]))
            ev=(want|set(extra))&set(D['ch'][s['dec']])
            if set(s['vis'])!=ev: bad.append((name,tag,'描画',sorted(set(s['vis'])^ev)[:6]))
            if s['box']!=sorted({k.split('.')[0] for k in want}): bad.append((name,tag,'企業チェック'))
            e={d:('on' if d==only else 'off') if only else ('on' if M(d)<=want else 'part' if M(d)&want else 'off') for d in D['doms']}
            if s['dom']!=e: bad.append((name,tag,'ボタン',{k:(s['dom'][k],e[k]) for k in e if s['dom'].get(k)!=e[k]}))
            return s
        C('[data-bulk="all"]'); chk('すべて',ALL)
        for d in D['doms']:
            C('[data-bulk="all"]'); C(f'[data-dom="{d}"]'); chk('すべて→'+d,M(d),d)
            C(f'[data-dom="{d}"]'); chk('もう一度 '+d,M(d),d)
            for e in D['doms']: C(f'[data-dom="{e}"]'); chk(d+'→'+e,M(e),e)
        # 入口からブロックを押して辿る：接続先・候補が加わり、それ以外は増えず、押したブロックは動かない
        for d in D['doms']:
            C('[data-d="2020s"]'); C(f'[data-dom="{d}"]'); want=M(d); seen=set()
            for step in range(5):
                ks=p.evaluate("()=>{const w=document.getElementById('wrap').getBoundingClientRect();return [...document.querySelectorAll('#cv [data-key]')].filter(g=>{const r=g.querySelector('.body').getBoundingClientRect();return r.top>w.top+60&&r.bottom<w.bottom}).map(g=>g.dataset.key)}")
                ks=[k for k in ks if k not in seen]
                if not ks: break
                k=ks[-1 if step%2 else 0]; seen.add(k); a=p.evaluate(POS,k); before=set(p.evaluate(ST)['vis']); p.evaluate(CLICK,k); settle(p); z=p.evaluate(POS,k); r=p.evaluate(PART); steps+=1; ex=set(r['p'])|{k.split(':')[0]}
                chk(f'{d} 辿る{step} {k}',want,d,ex)
                if r['hid'] and any(q not in p.evaluate(ST)['vis'] for q in r['p']): bad.append((name,d,k,'非表示の印'))
                grew=bool(set(r['p'])-before)
                if not grew and (abs(a[1]-z[1])>1 or abs(a[0]-z[0])>1): bad.append((name,d,k,'位置',a,z))
                v=p.evaluate(SEEN,[k,r['p']]); far+=grew and v['n']==0
                if not v['me']: bad.append((name,d,k,'押したブロックが画面外',v))
                if grew and v['n']<v['best']-1: bad.append((name,d,k,'もっと見える位置がある',v))
                if any(f'{q}' not in p.evaluate(ST)['vis'] for q in r['p']): bad.append((name,d,k,'出ていない相手'))
            # 選択を外すと入口の表示に戻り、選んだ事業のチェックを外すと選択も外れる
            p.evaluate("document.getElementById('cv').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); chk(f'{d} 選択を外す',want,d)
            k=p.evaluate("document.querySelector('#cv [data-key]').dataset.key"); p.evaluate(CLICK,k); c=k.split('.')[0]; C(f'[data-co="{c}"]'); chk(f'{d} 選んだ企業を外す',{x for x in want if x.split('.')[0]!=c},d)
            if p.evaluate(ST)['sel']: bad.append((name,d,'選択が残る'))
            C(f'[data-dom="{d}"]')
        # 解除：入口に入る前の表示へ戻る（入口を渡り歩いても、最初の状態へ）
        C('[data-bulk="featured"]'); f=set(p.evaluate(ST)['on']); C('[data-co="terumo"]'); f|={"terumo.med"}; C('[data-dom="med"]'); C('[data-dom="car"]')
        if p.locator('#entryBar').is_hidden(): bad.append((name,'解除ボタンが無い'))
        k=p.evaluate("document.querySelector('#cv [data-key]').dataset.key"); p.evaluate(CLICK,k); settle(p); C('#entryOff'); r=p.evaluate(PART); chk('解除',f,None,set(r['p'])|{k.split(':')[0]})
        if not p.locator('#entryBar').is_hidden(): bad.append((name,'解除後もボタンが残る'))
        p.evaluate(CLICK,k); chk('解除して選択も外す',f)
        C('[data-bulk="featured"]'); f=set(p.evaluate(ST)['on']); k=p.evaluate("document.querySelector('#cv [data-key]').dataset.key"); p.evaluate(CLICK,k); r=p.evaluate(PART); chk('代表的な企業で押す',f,None,set(r['p'])|{k.split(':')[0]}); C('[data-bulk="none"]'); chk('なし',set())
        C('[data-bulk="all"]'); chk('すべてに戻す',ALL)
        if name=='pc':
            C('[data-d="2020s"]'); C('[data-dom="med"]'); p.wait_for_timeout(150); p.screenshot(path=T+'/ent0.png'); p.evaluate(CLICK,'olympus.med:SYS'); settle(p); p.screenshot(path=T+'/ent1.png')
            # 5つの力のカード・転換点からの移動でも加わる
            C('#right [data-forces]'); C('.fleft .fcard'); s=p.evaluate(ST); r=p.evaluate(PART); 
            if not set(r['p'])<=set(s['vis']): bad.append(('カード',sorted(set(r['p'])-set(s['vis']))[:5]))
            C('[data-launch]'); C('.lev:nth-of-type(40)'); s=p.evaluate(ST); r=p.evaluate(PART)
            if not set(r['p'])<=set(s['vis']): bad.append(('転換点',sorted(set(r['p'])-set(s['vis']))[:5]))
            C('[data-dom="car"]'); s=p.evaluate(ST)
            if s['sel'] or not p.locator('#forces').is_hidden(): bad.append('入口を変えても選択が残る')
            p.reload(); chk('読み直し',M('car'),'car'); p.evaluate(CLICK,'toyota.auto:SYS'); settle(p); p.screenshot(path=T+'/ent2.png')
    print('辿った回数',steps,'加わった相手が1つも見えない',far,'bad',bad[:8],len(bad),errs); b.close()
