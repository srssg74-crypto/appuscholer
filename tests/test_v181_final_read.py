"""Version 181: on the Submission step, a path map for the final read in four passes (references, spelling and
terms, read aloud, chapters 1 and 2 last), each ticked by the student, with a tool button where one exists, and a
calm line about examiners (Golding 2017). Advice only: ticks never decide whether the step is done."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import new_page
from playwright.sync_api import sync_playwright
fails = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: fails.append(m)
with sync_playwright() as p:
    for size, lang in [((1280, 900), 'en'), ((390, 844), 'hi')]:
        errors = []
        b, pg = new_page(p, errors); J = lambda js: pg.evaluate(js)
        pg.set_viewport_size({'width': size[0], 'height': size[1]})
        pg.goto('http://localhost:8765/index.html'); pg.wait_for_timeout(1500)
        J("window.confirm=()=>true")
        J("openSaveAsProject();document.getElementById('sapName').value='Final read';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        if lang == 'hi':
            J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        hi = J("studyHi()")
        J("subOpen('review','F4')"); pg.wait_for_timeout(400)
        t = J("(document.getElementById('f4Read')||{}).innerText||''")
        ok(t and ('Before you submit' in t or 'जमा करने से पहले' in t), '[%s] the final-read box is on the Submission step' % lang)
        ok(J("document.querySelectorAll('#f4Read .pmap-band').length") == 4, '[%s] four passes on the path map' % lang)
        ok(J("document.querySelector('#f4Read .pmap-band.pm-now .pmap-h').innerText").find('References') >= 0 or hi, '[%s] references is the first pass' % lang)
        cal = J("document.getElementById('f4Calm').innerText")
        ok('Golding' in cal and ('1%' in cal), '[%s] the calm line names its sources: %s' % (lang, cal[:80]))
        if hi:
            ok('जमा करने से पहले' in t and 'Lovat' in cal, '[hi] Hindi text')
        # tick the first two; the third is now
        J("document.querySelectorAll('#f4Read input[type=checkbox]')[0].click()"); pg.wait_for_timeout(200)
        J("document.querySelectorAll('#f4Read input[type=checkbox]')[1].click()"); pg.wait_for_timeout(200)
        st = J("[...document.querySelectorAll('#f4Read .pmap-band')].map(x=>x.className.match(/pm-(\\w+)/)[1])")
        ok(st == ['done', 'done', 'now', 'next'], '[%s] ticks move the map on: %s' % (lang, st))
        ok(J("studyGet().write.F4.read") == {'ref': True, 'terms': True}, '[%s] ticks are saved with the study' % lang)
        ok(J("f4Ok(studyGet())") is False, '[%s] the ticks do not complete the step on their own' % lang)
        for i in (2, 3): J("document.querySelectorAll('#f4Read input[type=checkbox]')[%d].click()" % i); pg.wait_for_timeout(150)
        t = J("document.getElementById('f4Read').innerText")
        ok(('All four passes are done' in t or 'चारों बार' in t) and J("document.querySelectorAll('#f4Read .pm-done').length") == 4, '[%s] all four done' % lang)
        # tool buttons
        J("document.querySelectorAll('#f4Read button')[2].click()"); pg.wait_for_timeout(300)
        ok(J("cfGet().audio") is True and J("!!document.getElementById('listenBtn')") and not J("document.getElementById('subDlg').open"), '[%s] "Turn on Listen" turns it on and closes the step' % lang)
        if size[0] < 500:
            w = J("(()=>{const d=document.getElementById('subDlg');d.open||subOpen('review','F4');const e=document.getElementById('f4Read');return e?e.scrollWidth<=e.clientWidth+2:null})()")
            ok(w is not False, '[phone] the box does not overflow sideways')
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
