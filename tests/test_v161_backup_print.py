"""Version 161: Statistics Lab data travels in the backup, consent and questionnaire print, admin reset."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    errors = []
    b, pg = new_page(p, errors)
    J = pg.evaluate
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true")
    J("openSaveAsProject();document.getElementById('sapName').value='B';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("(async()=>{await sdPut(docPid(),{text:'id,score\\n1,4\\n2,5',ts:Date.now()})})()")
    got = J("(async()=>{const x=await bkIdbCollect();return x.stats.filter(r=>r.v.text).length})()")
    ok(got == 1, 'backup collects the Statistics Lab data')
    n = J("(async()=>{const x=await bkIdbCollect();await sdPut(docPid(),null);await bkIdbRestore(x);return (await sdGet(docPid())).text})()")
    ok('score' in n, 'restore brings the data back')
    # a plain backup with data asks first; two "no" answers write no file
    r = J("(async()=>{const m=[];window.confirm=t=>{m.push(t);return false};let c=0;const k=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){c++};await backupExport();HTMLAnchorElement.prototype.click=k;return [m.length,m[0]||'',c]})()")
    ok(r[0] == 2 and 'Statistics Lab' in r[1] and r[2] == 0, 'plain backup with data is offered as locked first %s' % r[0])
    # consent form prints with boxes, with and without a saved consent document
    J("window.confirm=()=>true;window._pr=[];window.open=()=>({document:{open(){},write(h){window._pr.push(h)},close(){}},focus(){},print(){}})")
    J("designSet('ec',{title:'Sleep and exam stress',pi:'A Student, Jaipur'});document.getElementById('ecDlg').showModal();ecRender();ecPrintConsent()")
    h = J("window._pr[0]")
    ok('Sleep and exam stress' in h and h.count('class="bx"') >= 5 and 'Print or save as PDF' in h, 'consent form prints in boxes')
    ok(J("!!document.querySelector('#ecDlg button[onclick=\"ecPrintConsent()\"]')"), 'consent print button is there')
    J("ecGenerateConsent()"); pg.wait_for_timeout(500)
    J("window._pr=[];ecPrintConsent()")
    ok('Participant signature' in J("window._pr[0]||''"), 'the saved consent document prints')
    J("window._pr=[];qnPrint()")
    q = J("window._pr[0]||''")
    ok('I agree to take part' in q and 'class="bx"' in q, 'questionnaire prints')
    pg.set_content(q); pg.pdf(path='/tmp/v161_qn.pdf'); 
    pg.set_content(h); pg.screenshot(path='/tmp/v161_consent.png', full_page=True)
    real=[e for e in errors if 'ERR_' not in str(e)]
    pg.route('**/backend.js', lambda r: r.fulfill(content_type='application/javascript', body="export const appuBackend={init:async()=>{},resetPassword:async e=>{window._reset=e;return true}};"))
    pg.goto('http://localhost:8765/admin.html'); pg.wait_for_timeout(1500)
    pg.click('#forgot')
    ok('email above' in pg.inner_text('body'), 'admin reset asks for the email first')
    pg.fill('#email','a@b.co'); pg.click('#forgot'); pg.wait_for_timeout(300)
    ok(J("window._reset")=='a@b.co' and 'reset link' in pg.inner_text('body'), 'admin reset sends the link')
    ok(not real, 'no page errors %s' % real[:3])
    b.close()
print('FAILS', len(fails)); sys.exit(1 if fails else 0)
