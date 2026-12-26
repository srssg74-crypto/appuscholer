"""Version 209: the approvals result, ethics document names and under-18 note follow the Hindi switch."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
deva=lambda t:bool(re.search('[\u0900-\u097F]',t))
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("openSaveAsProject();document.getElementById('sapName').value='Ethics';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    for lang in ('en','hi'):
        J("try{setLang('%s')}catch(e){LS.set('appu_lang','%s');applyLang()}"%(lang,lang))
        J("designSet('reg',{});document.getElementById('regDlg').showModal();regRender()")
        for t in ('observational','interventional','drug','device'):
            for pop in ('adults','minors','mental','vulnerable','pregnant'):
                J("regType.value='%s';regPop.value='%s';regBio.checked=regMulti.checked=true;regCompute()"%(t,pop))
                items=pg.locator('#regResult li').all_inner_texts()
                if lang=='hi': ok(all(deva(x) for x in items),'hi %s %s: every line has Hindi'%(t,pop))
                else: ok(items and not any(deva(x) for x in items),'en %s %s: no Hindi'%(t,pop))
        J("document.getElementById('regDlg').close();document.getElementById('ecDlg').showModal();ecRender()")
        names=pg.locator('#ecChecklist label').all_inner_texts()
        ok(len(names)==8 and (sum(deva(n) for n in names)==6 if lang=='hi' else not any(deva(n) for n in names)),lang+': checklist names')
        pg.select_option('#ecMinors','unsure'); ok(deva(pg.inner_text('#ecMinorsMsg'))==(lang=='hi'),lang+': under-18 note')
        pg.select_option('#ecMinors',''); J("document.getElementById('ecDlg').close()")
    ok(not [e for e in errors if 'pageerror' in str(e).lower()],'no page errors '+str(errors[:2]))
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
