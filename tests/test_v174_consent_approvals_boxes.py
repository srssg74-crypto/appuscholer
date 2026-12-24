"""Version 174: the consent package and approvals dialogs in the study plan's box design."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: fails.append(m)
os.makedirs('/tmp/v174',exist_ok=True)
with sync_playwright() as p:
    errors=[]; b,pg=new_page(p,errors); J=lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("openSaveAsProject();document.getElementById('sapName').value='Ethics';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    for lang in ('en','hi'):
        J("try{setLang('%s')}catch(e){LS.set('appu_lang','%s');applyLang()}"%(lang,lang))
        for w,h in ((1280,800),(390,760)):
            pg.set_viewport_size({'width':w,'height':h})
            J("document.getElementById('ecDlg').showModal();ecRender()"); pg.wait_for_timeout(600)
            n='%s-%d'%(lang,w)
            ok(J("document.querySelectorAll('#ecDlg .spd-sec').length")==3,n+': three boxes')
            ok(J("(()=>{const d=document.getElementById('ecDlg').getBoundingClientRect(),f=document.querySelector('#ecDlg .spd-foot').getBoundingClientRect();return d.right<=innerWidth+1&&f.bottom<=innerHeight+1})()"),n+': fits the screen, buttons in view')
            ok(J("(()=>{const x=document.querySelector('#ecDlg .spd-body');return x.scrollWidth<=x.clientWidth+1})()"),n+': no sideways scroll')
            pg.screenshot(path='/tmp/v174/%s.png'%n)
            J("document.getElementById('ecDlg').close()")
    J("try{setLang('en')}catch(e){}")
    J("document.getElementById('ecDlg').showModal();ecRender()"); pg.wait_for_timeout(300)
    pg.fill('#ecTitle','Sleep and exam stress'); pg.fill('#ecPI','A Student, Jaipur'); pg.select_option('#ecMinors','unsure')
    ok(pg.is_visible('#ecMinorsMsg'),'under-18 warning shows')
    pg.click('#ecDlg .spd-foot button[onclick="ecSave()"]')
    ok(J("designGet('ec').title")=='Sleep and exam stress','save keeps the fields')
    pg.click('#ecDlg .spd-x'); ok(not J("document.getElementById('ecDlg').open"),'close button')
    for w,h in ((1280,800),(390,760)):
        pg.set_viewport_size({'width':w,'height':h})
        J("designSet('reg',{});document.getElementById('regDlg').showModal();regRender()"); pg.wait_for_timeout(400)
        ok(J("document.querySelectorAll('#regDlg > .spd-head > .spd-x').length===1 && !document.querySelector('#regDlg > .dlg-x')"),'approvals %d: one close button'%w)
        ok(not pg.is_visible('#regOut'),'approvals %d: no empty result box'%w)
        pg.click('#regDlg .spd-foot button.btn-purple'); pg.wait_for_timeout(900)
        ok(pg.is_visible('#regResult') and 'ICMR' in pg.inner_text('#regResult'),'approvals %d: result shows'%w)
        ok(J("(()=>{const x=document.querySelector('#regDlg .spd-body');return x.scrollWidth<=x.clientWidth+1})()"),'approvals %d: no sideways scroll'%w)
        pg.screenshot(path='/tmp/v174/reg-%d.png'%w); J("document.getElementById('regDlg').close()")
    ok(not [e for e in errors if 'pageerror' in str(e).lower()],'no page errors '+str(errors[:2]))
print('FAILS',len(fails)); sys.exit(1 if fails else 0)
