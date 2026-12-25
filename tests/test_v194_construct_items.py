"""Version 194: in the study plan, each named variable gets a box for what it means in the study, with the items of
the Scale library scale chosen for it beside the box. Definitions are saved in design.x.defs, follow a renamed or
deleted row, count as a draft change, and print with the plan. Nothing is scored."""
import sys, os, json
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
        J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Defs';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        J("(()=>{const o=studyGet();o.design={type:'correlational',pop:'students',n:'100',hyp:'H1: x.',vars:[{name:'Self-esteem',role:'outcome',type:'score',scale:'RSES'},{name:'Exam anxiety',role:'predictor',type:'score',scale:'own'},{name:'Gender',role:'group',type:'category',scale:'',levels:'F,M'}]};studySet(o)})()")
        J("spOpen()"); pg.wait_for_timeout(500)
        ok(J("document.querySelectorAll('#spDefBox .spDefRow').length") == 3, '[%s] one row for each named variable' % lang)
        items = J("document.querySelectorAll('#spDefBox .spDefRow')[0].querySelectorAll('.spDefItems li').length")
        ok(items == J("slById('RSES').items.length"), '[%s] the RSES items sit beside Self-esteem: %s' % (lang, items))
        ok('RSES' in J("document.querySelectorAll('#spDefBox .spDefRow')[0].innerText"), '[%s] the scale is named' % lang)
        t1 = J("document.querySelectorAll('#spDefBox .spDefRow')[1].innerText")
        ok('questionnaire' in t1.lower() or 'Questionnaire' in t1, '[%s] own questions get a note, no items' % lang)
        # type a definition
        J("(()=>{const t=document.querySelector('#spDefBox .spDefT[data-i=\"0\"]');t.value='How a student values herself as a whole.';t.dispatchEvent(new Event('input',{bubbles:true}))})()")
        pg.wait_for_timeout(600)
        ok(J("(studyGet().designDraft||{}).x&&studyGet().designDraft.x.defs['self-esteem']") == 'How a student values herself as a whole.', '[%s] a definition makes a draft' % lang)
        # rename the row: definition follows
        J("(()=>{const n=document.querySelector('#spVars tbody tr .spName');n.value='Global self-esteem';n.dispatchEvent(new Event('input',{bubbles:true}))})()")
        pg.wait_for_timeout(500)
        ok(J("document.querySelector('#spDefBox .spDefT[data-i=\"0\"]').value") == 'How a student values herself as a whole.', '[%s] the definition follows a renamed variable' % lang)
        # change scale to own: box redraws without items
        J("(()=>{const s=document.querySelector('#spVars tbody tr .spScale');s.value='own';s.dispatchEvent(new Event('change',{bubbles:true}))})()")
        pg.wait_for_timeout(500)
        ok(J("document.querySelectorAll('#spDefBox .spDefRow')[0].querySelectorAll('li').length") == 0, '[%s] changing the scale redraws the box' % lang)
        J("(()=>{const s=document.querySelector('#spVars tbody tr .spScale');s.value='RSES';s.dispatchEvent(new Event('change',{bubbles:true}))})()"); pg.wait_for_timeout(500)
        J("spSave()"); pg.wait_for_timeout(300)
        ok(J("studyGet().design.x.defs['global self-esteem']") == 'How a student values herself as a whole.', '[%s] saved with the plan' % lang)
        ok(J("studyGet().designDraft") is None, '[%s] no draft left after saving' % lang)
        J("spOpen()"); pg.wait_for_timeout(500)
        ok(J("document.querySelector('#spDefBox .spDefT[data-i=\"0\"]').value") == 'How a student values herself as a whole.', '[%s] shown again when the plan opens' % lang)
        J("spClose()"); pg.wait_for_timeout(500)
        ok(J("studyGet().designDraft") is None, '[%s] opening and closing an untouched plan leaves no draft' % lang)
        J("spOpen()"); pg.wait_for_timeout(400)
        ok('values herself' in J("spPrintBody()"), '[%s] the definition prints with the plan' % lang)
        # markup stays text
        J("(()=>{const t=document.querySelector('#spDefBox .spDefT[data-i=\"1\"]');t.value='<img src=x onerror=\"window.__x=1\">';t.dispatchEvent(new Event('input',{bubbles:true}))})()"); pg.wait_for_timeout(300)
        J("spSave();spOpen()"); pg.wait_for_timeout(500)
        ok(not J("window.__x") and '<img' in J("document.querySelector('#spDefBox .spDefT[data-i=\"1\"]').value"), '[%s] markup in a definition stays text' % lang)
        # delete the first row: definitions do not shift onto the next variable
        J("(()=>{const tr=document.querySelector('#spVars tbody tr');tr.remove();document.getElementById('spDlg').dispatchEvent(new Event('input'))})()")
        J("spDefRender()"); pg.wait_for_timeout(300)
        ok(J("document.querySelector('#spDefBox .spDefT[data-i=\"0\"]').value").startswith('<img'), '[%s] after deleting a row, each definition stays with its own variable' % lang)
        real = [e for e in errors if 'favicon' not in str(e) and 'Failed to load resource' not in str(e)]  # blocked network (paper search after saving)
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
