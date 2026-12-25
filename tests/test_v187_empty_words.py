"""Version 187: praise words without a reason (A15) and abstract sentences that could sit anywhere (A16)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import harness
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
JS="""(h)=>{const d=document.createElement('div');d.innerHTML=h;document.body.appendChild(d);
 const r=argCheck({root:d,study:{design:{vars:[{name:'sleep quality'},{name:'exam stress'}]},idea:{}}}).filter(x=>x.id==='A15'||x.id==='A16').map(x=>x.id+' '+x.q);d.remove();return r}"""
with sync_playwright() as p:
    errs=[]; b,pg=harness.new_page(p,errs,{'width':1366,'height':900})
    pg.goto(harness.BASE); pg.wait_for_timeout(1500)
    run=lambda h: pg.evaluate(JS,h)
    for s in ['This is a novel study of young adults.','The findings shed light on the problem.','We offer a holistic view.','यह एक अनूठा अध्ययन है।','A comprehensive review was done.']:
        ok([x[:3] for x in run('<p>%s</p>'%s)]==['A15'],'flags: '+s)
    for s in ['A comprehensive review of 42 studies was done.','This is a unique study because it follows students for a year.','A nuanced account exists (Rao, 2020).',
              'She wrote a novel about college life.','The comprehensive school opened early.','यह study व्यापक नहीं है।']:
        ok(run('<p>%s</p>'%s)==[],'quiet: '+s)
    r=run('<h2>Abstract</h2><p>Mental health is an important topic in the modern world today. Sleep quality was measured in college students before the examinations. '
          'Poorer sleep was associated with greater distress among them. A total of 210 students took part in the work.</p><h2>Introduction</h2><p>Mental health is an important topic in the modern world today.</p>')
    ok(len(r)==1 and r[0].startswith('A16 Mental health'),'only the empty abstract sentence: %s'%r)
    ok(run('<p>Mental health is an important topic in the modern world today.</p>')==[],'quiet outside an abstract')
    pg.evaluate("apGoTool('style')"); pg.wait_for_timeout(300)
    pg.evaluate("editor.innerHTML='<p>This is a novel study of young adults.</p>';argOpen()"); pg.wait_for_timeout(600)
    ok(pg.evaluate("!!document.querySelector('dialog[open]')") and 'praise word' in pg.evaluate("document.body.innerText").lower(),'shown in Check my argument')
    ok(not [e for e in errs if e[0]=='pageerror'],'no page errors %s'%errs[:2]); b.close()
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
