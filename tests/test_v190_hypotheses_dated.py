"""Version 190: hypotheses dated before the data. The first parse of data in the Statistics Lab keeps a dated copy of
the study's hypotheses; later changes (new, reworded, dropped, or none before) are shown in the Statistics Lab, the
study plan and the Submission step, with a note to state it in the paper. Restoring saved data does not take the copy;
the copy is kept once and never overwritten."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
DATA = "group,score\nA,12\nA,15\nB,9\nB,11"
with sync_playwright() as p:
    for lang in ('en', 'hi'):
        errors = []
        b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Dated';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{type:'correlational',hyp:'H1: Students who sleep less will have higher anxiety.\\nH2: Hostel residents will sleep less than day scholars.'});studySet(o)})()")
        ok(J("studyGet().hypLock") is None, '[%s] no copy before the data are opened' % lang)
        J("document.getElementById('statsDlg').showModal();document.getElementById('statsPaste').value=%s;statsParse()" % json.dumps(DATA)); pg.wait_for_timeout(300)
        L = J("studyGet().hypLock")
        ok(L and L['hyp'].startswith('H1:') and len(L['at']) == 10, '[%s] the first parse keeps a dated copy' % lang)
        t = J("document.getElementById('statsCols').innerText")
        ok('not changed' in t or 'नहीं बदलीं' in t, '[%s] the lab says they have not changed' % lang)
        # change: reword H1, add H3, keep H2
        J("(()=>{const o=studyGet();o.design.hyp='H1: Students who sleep less in exam week will have higher anxiety.\\nH2: Hostel residents will sleep less than day scholars.\\nH3: Screen time will predict poor sleep.';studySet(o)})()")
        d = J("hypDiff()")
        ok(d and d['changed'] == [1] and d['added'] == [3] and d['removed'] == [], '[%s] reworded and new lines are found: %s' % (lang, d))
        J("document.getElementById('statsPaste').value=%s;statsParse()" % json.dumps(DATA + "\nB,10")); pg.wait_for_timeout(300)
        ok(J("studyGet().hypLock.hyp") == L['hyp'], '[%s] a second parse does not replace the dated copy' % lang)
        t = J("document.getElementById('statsCols').innerText")
        ok(('changed after you first opened your data' in t and 'HARKing' in t) or ('बदलीं' in t and 'HARKing' in t), '[%s] the lab says they changed and how to report it' % lang)
        J("document.getElementById('statsDlg').close();spOpen()"); pg.wait_for_timeout(400)
        ok(J("!!document.querySelector('#spDlg #hypNote, #hypNote')"), '[%s] the study plan shows the note under the hypotheses' % lang)
        ok('Students who sleep less will have higher anxiety.' in J("document.getElementById('hypNote').innerHTML"), '[%s] the first version can be seen' % lang)
        J("try{spClose()}catch(e){}"); J("subOpen('review','F4')"); pg.wait_for_timeout(300)
        ok(J("!!document.querySelector('#subMain #hypNote')"), '[%s] the Submission step reminds the student' % lang)
        # dropped and none-before
        J("(()=>{const o=studyGet();o.design.hyp='H2: Hostel residents will sleep less than day scholars.';studySet(o)})()")
        ok(J("hypDiff().removed.length") == 1, '[%s] a dropped hypothesis is counted' % lang)
        J("(()=>{const o=studyGet();o.hypLock={at:'2026-12-01',hyp:'',ds:''};o.design.hyp='H1: x relates to y.';studySet(o)})()")
        ok(J("hypDiff().noneBefore") is True, '[%s] hypotheses written only after the data are noted' % lang)
        # markup in a hypothesis stays text
        J("(()=>{const o=studyGet();o.design.hyp='<img src=x onerror=\"window.__x=1\"> H1';studySet(o)})()"); J("document.body.insertAdjacentHTML('beforeend','<div id=t1>'+hypNoteHTML()+'</div>')"); pg.wait_for_timeout(100)
        ok(not J("window.__x"), '[%s] a hypothesis with markup stays text' % lang)
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
    # restoring saved data does not take the copy
    errors = []
    b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
    pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
    J("window.confirm=()=>true;openSaveAsProject();document.getElementById('sapName').value='Restore';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
    J("(()=>{const o=studyGet();o.design=Object.assign({},o.design,{hyp:'H1: a.'});studySet(o)})()")
    J("window._sdLoading=true;document.getElementById('statsPaste').value=%s;statsParse();window._sdLoading=false" % json.dumps(DATA)); pg.wait_for_timeout(200)
    ok(J("studyGet().hypLock") is None, 'restoring data saved before does not claim a date')
    b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
