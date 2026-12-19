"""Version 158: phone pass at 390 x 844 (Dr Sharma's iPhone screenshots, 16 Dec 2026)."""
import sys, re
from playwright.sync_api import sync_playwright
fails=0
def ok(c,m):
    global fails
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails+=1
OVER="""(root)=>{const r=root.getBoundingClientRect(),bad=[];root.querySelectorAll('*').forEach(e=>{const b=e.getBoundingClientRect();if(b.width&&getComputedStyle(e).display!=='none'&&b.right>innerWidth+1&&!e.closest('.sub-head,svg,pre,.ph-skip'))bad.push(e.tagName+'.'+e.className)});return bad.slice(0,5)}"""
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);pg=c.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://localhost:8765/index.html');pg.wait_for_timeout(1500)
    # study plan
    pg.evaluate("()=>spOpen()");pg.wait_for_timeout(300)
    ok(pg.evaluate("()=>[...document.getElementById('spType').options].every(o=>o.text.length<=34)"),'design picker lists names only')
    ok(pg.evaluate("()=>document.getElementById('spType').options[0].text==='Choose…'&&document.getElementById('spSampKey').options[0].text==='Choose…'"),'empty selects say Choose…')
    ok(pg.evaluate("()=>{const t=document.getElementById('spType');t.value='cohort';t.dispatchEvent(new Event('change',{bubbles:true}));return document.getElementById('spTypeDesc').textContent.length>20}"),'chosen design shows its description')
    pg.wait_for_timeout(300)
    ok(pg.evaluate(OVER,pg.query_selector('#spDlg'))==[],'study plan: nothing wider than the screen')
    ok(pg.evaluate("()=>document.getElementById('spVars').classList.contains('ph-card-t')&&getComputedStyle(document.querySelector('#spVars thead')).display==='none'"),'variables are cards on a phone')
    ok(pg.evaluate("()=>{const a=document.getElementById('spPop').getBoundingClientRect(),b=document.getElementById('spN').getBoundingClientRect();return b.top>a.bottom-2}"),'participants and sample size stacked')
    ok(pg.evaluate("()=>getComputedStyle(document.getElementById('phNav')||document.body).display==='none'||!document.getElementById('phNav')"),'bottom bar hidden while a dialog is open')
    pg.evaluate("()=>document.getElementById('spDlg').close()")
    # research steps
    for st,id in [('idea','A1'),('lit','B2'),('lit','B5'),('design','C4'),('collect','D7'),('review','F2')]:
        pg.evaluate("([s,i])=>subOpen(s,i)",[st,id]);pg.wait_for_timeout(500)
        r=pg.evaluate("()=>{const d=document.getElementById('subDlg'),h=d.querySelector('.sub-head'),t=h.querySelector('.sub-tab.on');if(!t)return null;const tr=t.getBoundingClientRect(),hr=h.getBoundingClientRect(),c=h.querySelector('.sub-close').getBoundingClientRect();return {pill:tr.left>=hr.left-1&&tr.right<=c.left+2,close:c.right<=innerWidth+1&&c.left>=0,top:c.top>=0&&c.bottom<=100}}")
        ok(bool(r) and r['pill'],st+' '+id+': current stage pill inside the strip')
        ok(bool(r) and r['close'] and r['top'],st+' '+id+': Close visible at the top without scrolling')
        txt=pg.evaluate("()=>{const d=document.getElementById('subDlg');return [...d.querySelectorAll('h1,h2,h3,.sub-item,.s1-sp,.s1-l,.sub-dockbar b')].map(e=>e.innerText).join(' | ')}")
        import re
        ok(not re.search(r'\b[A-F][0-9]{1,2}\b',txt),st+' '+id+': no step codes in headings and chips ('+', '.join(re.findall(r'\b[A-F][0-9]{1,2}\b',txt))+')')
        ok(pg.evaluate(OVER,pg.query_selector('#subDlg'))==[],st+' '+id+': nothing wider than the screen '+str(pg.evaluate(OVER,pg.query_selector('#subDlg'))))
    ok(pg.evaluate("()=>!/🧭/.test(document.getElementById('subDlg').innerHTML)"),'no compass emoji')
    pg.evaluate("()=>subOpen('idea','A1')");pg.wait_for_timeout(400)
    ok(pg.evaluate("()=>!document.querySelector('#subDlg .s1-dec .s1-a').textContent.includes('·')"),'decision choices have no dots')
    ok(pg.evaluate("()=>document.querySelectorAll('#subDlg .ph-ring').length>0&&!/[⬜🟡✅]/.test(document.getElementById('subDlg').innerText)"),'status shown as rings, not grey squares')
    pg.evaluate("()=>document.getElementById('subDlg').close()")
    # added when the two Version 158 branches were combined (18 Dec)
    pg.evaluate("()=>subOpen('lit','B6')");pg.wait_for_timeout(400)
    t6=pg.inner_text('#subDlg .sub-main')
    ok(not re.search(r'\bB1\b',t6),'B6: "B1" in running text reads as the step name')
    pg.evaluate("()=>document.getElementById('subDlg').close()")
    pg.evaluate("()=>spOpen()");pg.wait_for_timeout(300)
    ok(pg.evaluate("()=>document.getElementById('spSsBasis').options[0].text==='Choose…'"),'sample-size reason list says Choose…')
    ok(pg.evaluate("()=>{const t=document.getElementById('spType');t.value='case-control';t.dispatchEvent(new Event('change',{bubbles:true}));return /looking back/.test(document.getElementById('spTypeDesc').textContent)&&!/Case-control/.test(document.getElementById('spTypeDesc').textContent)}"),'description under the field is the explanation only')
    ok(pg.evaluate("()=>document.querySelector('#spVars .spName').getBoundingClientRect().width/document.getElementById('spDlg').clientWidth>0.6"),'variable name box uses the card width')
    pg.evaluate("()=>document.getElementById('spDlg').close()")
    ok(not errs,'no page errors '+str(errs));b.close()
print('failures:',fails);sys.exit(1 if fails else 0)
