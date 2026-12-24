"""Version 166: comparison cell count (qualitative, mixed) and the theory card in the study plan."""
import sys
from playwright.sync_api import sync_playwright
from harness import new_page
fails=0
def ok(c,m):
    global fails
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails+=1
with sync_playwright() as p:
    errs=[]
    _,pg=new_page(p,errs,{'width':390,'height':844})
    pg.goto('http://localhost:8765/index.html');pg.wait_for_timeout(2500)
    pg.evaluate("()=>{try{studyPatch('design',{type:'qualitative',pop:'Nurses',n:'15',hyp:'',vars:[{name:'Stress',role:'outcome',type:'scale',scale:'interval',levels:''}]})}catch(e){}; spOpen()}")
    pg.wait_for_timeout(600)
    ok(pg.evaluate("()=>!!document.getElementById('spCmp')&&!!document.getElementById('spThName')"),'comparison and theory fields exist')
    ok(pg.evaluate("()=>document.getElementById('spCmpBox').style.display!=='none'"),'comparison box shows for qualitative')
    pg.evaluate("()=>{spSet=0;document.getElementById('spCmp').value='groups';document.getElementById('spGa').value='2';document.getElementById('spGb').value='4';document.getElementById('spN').value='15';spWarn()}")
    t=pg.evaluate("()=>document.getElementById('spWarn').innerText")
    ok('2 × 4 = 8' in t and 'at least 24' in t and 'Your plan has 15' in t,'cell count and minimum shown')
    ok('p. 245' in t,'source page named')
    pg.evaluate("()=>{document.getElementById('spCmp').value='nested';spWarn()}")
    ok('mixed-methods' in pg.evaluate("()=>document.getElementById('spWarn').innerText"),'nested reminder')
    pg.evaluate("()=>{document.getElementById('spType').value='survey';spRevToggle();document.getElementById('spHyp').value='H1: A relates to B';spWarn()}")
    ok(pg.evaluate("()=>document.getElementById('spCmpBox').style.display==='none'"),'comparison hidden for survey')
    ok('Name the theory' in pg.evaluate("()=>document.getElementById('spWarn').innerText"),'hypotheses without theory flagged')
    pg.evaluate("()=>{document.getElementById('spThName').value='Theory of planned behaviour';document.getElementById('spThAuth').value='Ajzen';document.getElementById('spThYear').value='1991';document.getElementById('spThF0').checked=true;spWarn()}")
    t=pg.evaluate("()=>document.getElementById('spWarn').innerText")
    ok('Name the theory' not in t,'warning clears once named')
    ok('original source' in t,'original source reminder')
    ok('fit question' in t,'partial fit reminder')
    pg.evaluate("()=>{spSave()}");pg.wait_for_timeout(300)
    x=pg.evaluate("()=>studyGet().design.x")
    ok(x and x['th']['name']=='Theory of planned behaviour' and x['th']['fit'][0] is True,'theory saved in design.x')
    ok(not [e for e in errs if 'pageerror' in str(e).lower() or 'Error' in str(e)],'no page errors: '+str(errs[:2]))
print('FAILS',fails);sys.exit(1 if fails else 0)
