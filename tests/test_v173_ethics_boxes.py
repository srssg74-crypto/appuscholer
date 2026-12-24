"""Version 173: the ethics form uses numbered boxes; the rules and fields are unchanged."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
with sync_playwright() as p:
    for vw in ({'width':1200,'height':800},{'width':390,'height':844}):
        errors=[]; b,pg=new_page(p,errors,vw); J=lambda js: pg.evaluate(js)
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("openSaveAsProject();document.getElementById('sapName').value='Eth';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        J("(()=>{const o=studyGet();o.ethics=ethicsGet(o);o.ethics.route='app';o.ethics.risk.minor=true;studyPut&&0})()") if False else None
        J("ethicsSet('route','app')"); h=J("()=>ethicsFormHTML(studyGet())")
        d=J("(h)=>{const x=document.createElement('div');x.id='tmpEth';x.innerHTML=h;document.body.appendChild(x);return [x.querySelectorAll('.eth-sec').length,Array.from(x.querySelectorAll('.eth-sec .spd-n')).map(n=>n.textContent).join(','),x.querySelectorAll('input[name=ethR]').length,x.querySelectorAll('.sub-box').length]}" if False else "()=>0")
        r=pg.evaluate("(h)=>{const x=document.createElement('div');x.id='tmpEth';x.innerHTML=h;document.body.appendChild(x);return [x.querySelectorAll('.eth-sec').length,Array.from(x.querySelectorAll('.eth-sec .spd-n')).map(n=>n.textContent).join(','),x.querySelectorAll('input[name=ethR]').length]}",h)
        ok(r[0]==3 and r[1]=='1,2,3','three numbered boxes for the approved route (%s)'%vw['width'])
        ok(r[2]==4,'four route choices still there')
        ok(pg.evaluate("()=>{const i=document.querySelector('#tmpEth input[type=email]');return !!i&&i.getBoundingClientRect().width>200}"),'email field is wide')
        ok(pg.evaluate("()=>document.documentElement.scrollWidth<=window.innerWidth+1"),'no sideways scroll')
        ok('🔓' not in h and '🔒' not in h,'no emoji in the status line')
        ok(not [e for e in errors if 'pageerror' in str(e).lower()],'no page errors')
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
