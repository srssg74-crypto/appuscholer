"""Version 169: gap map and 'Can I do this gap?' card on the reading shelf matrix."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
def paper(i,t,s,m): return "await shPut({id:'%s',title:'%s',file:'',size:0,added:'2026-12-24',pages:[],total:0,notes:[],cells:{'Sample':%r,'Method':%r}});"%(i,t,s,m)
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("openSaveAsProject();document.getElementById('sapName').value='Gap';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("shOpen()"); pg.wait_for_timeout(400)
    J("LS.set('appu_shelf_cols',JSON.stringify(['Sample','Method']))")
    J("(async()=>{"+paper('a','Paper A','Adolescents','Survey')+paper('b','Paper B','adolescents','Interview')+paper('c','Paper C','Adults; Nurses','Survey')+"await shRefresh();SH.tab='matrix';shRender()})()"); pg.wait_for_timeout(700)
    t=J("document.getElementById('shBody').innerText")
    ok('Gap map' in t,'gap map shown')
    ok(J("document.querySelectorAll('#shBody details button[aria-label]').length")==6,'grid has 3 sample values by 2 methods')
    lab=J("Array.from(document.querySelectorAll('#shBody details button[aria-label]')).map(x=>x.getAttribute('aria-label'))")
    ok(any(l.startswith('Adolescents by Survey: 1 paper') for l in lab),'count for a filled square, values merged case-insensitively')
    ok(any(l.startswith('Nurses by Interview: 0 papers') for l in lab),'empty square counts zero')
    J("shGmPick(2,1)"); pg.wait_for_timeout(300)
    t=J("document.getElementById('shGmCard').innerText")
    ok('Can I do this gap?' in t and 'No paper on your shelf names it' in t,'card for an empty square')
    ok('Paper A' in J("(shGmPick(0,0),document.getElementById('shGmCard').innerText)"),'card lists the papers in a filled square')
    J("shGmAnswer('reach','no')"); pg.wait_for_timeout(200)
    ok('plan for this' in J("document.getElementById('shGmCard').innerText"),'answer gives a reason line')
    ok('score' in J("document.getElementById('shGmCard').innerText").lower() and 'There is no score' in J("document.getElementById('shGmCard').innerText"),'no score')
    ok('reach' in J("LS.get('appu_gapcards')"),'answers stored on the device')
    J("shGmAxis&&0"); 
    ok(not [e for e in errors if 'pageerror' in str(e).lower()],'no page errors '+str(errors[:2]))
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
