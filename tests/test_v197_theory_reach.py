"""Version 197: the theory card in the study plan asks how far the theory reaches (general, one field, adapted to a
population) and has a fourth fit question (simple enough to test with the sample). Older plans with three fit answers
open without a false draft."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    for lang in ('en', 'hi'):
        errors = []
        b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Th';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        # an older plan saved with three fit answers and no reach
        J("(()=>{const o=studyGet();o.design={type:'correlational',pop:'students',n:'120',hyp:'H1: x.',vars:[{name:'Intention',role:'outcome',type:'score',scale:'own'},{name:'Attitude',role:'predictor',type:'score',scale:'own'}],x:{th:{name:'Theory of planned behaviour',auth:'Ajzen',year:'1991',fit:[true,true,false]}}};o.designDraft=null;studySet(o)})()")
        J("spOpen()"); pg.wait_for_timeout(500)
        ok(J("!!document.getElementById('spThGen')") and J("document.getElementById('spThGen').options.length") == 4, '[%s] the reach choice is on the card' % lang)
        ok(J("!!document.getElementById('spThF3')") and not J("document.getElementById('spThF3').checked"), '[%s] the fourth fit question is there, unticked for an old plan' % lang)
        J("spClose()"); pg.wait_for_timeout(500)
        ok(J("studyGet().designDraft") is None, '[%s] an old plan opened and closed leaves no draft' % lang)
        J("(()=>{const o=studyGet();o.design.x.th.fit=[true,true,true];studySet(o)})()")
        J("spOpen()"); pg.wait_for_timeout(400)
        w = J("(document.getElementById('spWarn')||{}).innerText||''")
        ok('Not every fit' not in w and 'हर fit' not in w, '[%s] an old plan with all three ticked gets no fit warning: %s' % (lang, w[:120]))
        ok(J("document.getElementById('spThGen').getAttribute('aria-describedby')") == 'spThGenHint', '[%s] the hint is linked to the choice' % lang)
        J("(()=>{const c=document.getElementById('spThF2');c.checked=false;c.dispatchEvent(new Event('change',{bubbles:true}))})()"); pg.wait_for_timeout(300)
        w = J("(document.getElementById('spWarn')||{}).innerText||''")
        ok(('Not every fit' in w) if lang == 'en' else ('हर fit' in w), '[%s] the fit warning still shows when one of the first three is unticked' % lang)
        J("spClose()"); pg.wait_for_timeout(300)
        J("(()=>{const o=studyGet();o.designDraft=null;o.design.x.th.fit=[true,true,false];studySet(o)})()")
        J("spOpen()"); pg.wait_for_timeout(300)
        J("(()=>{const s=document.getElementById('spThGen');s.value='general';s.dispatchEvent(new Event('change',{bubbles:true}));const c=document.getElementById('spThF3');c.checked=true;c.dispatchEvent(new Event('change',{bubbles:true}))})()")
        J("spSave()"); pg.wait_for_timeout(300)
        th = J("studyGet().design.x.th")
        ok(th['gen'] == 'general' and th['fit'] == [True, True, False, True], '[%s] saved: %s %s' % (lang, th['gen'], th['fit']))
        J("spOpen()"); pg.wait_for_timeout(300)
        ok(J("document.getElementById('spThGen').value") == 'general' and J("document.getElementById('spThF3').checked"), '[%s] shown again on reopen' % lang)
        pr = J("spPrintBody()")
        ok(('How far it reaches' in pr) if lang == 'en' else ('कितनी दूर तक लागू' in pr), '[%s] the reach prints with the plan' % lang)
        J("(()=>{const o=studyGet();o.design.x.th.gen='<b>x</b>';studySet(o)})()")
        ok(J("spXNorm(studyGet().design.x).th.gen") == '', '[%s] an unknown reach value is dropped' % lang)
        real = [e for e in errors if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
