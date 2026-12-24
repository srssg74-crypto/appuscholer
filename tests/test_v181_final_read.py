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
        ok(('All four passes are done' in t or 'चारों दौर' in t) and J("document.querySelectorAll('#f4Read .pm-done').length") == 4, '[%s] all four done' % lang)
        ok(('All four passes are done' in t or 'चारों दौर पूरे हुए' in t) and 'Why this step' not in t and 'यह कदम क्यों' not in t, '[%s] the closing note has no "why this step" heading' % lang)
        ok(J("document.querySelectorAll('#f4Read button').length") == 2, '[%s] two tool buttons: citations and Find (no Listen, which cannot read the document)' % lang)
        # ticks never decide the step: same answer with and without them
        for k in ['decl','cert','plag','eth','forms']: J("f4Tick('thesis','%s',true)"%k)
        J("logAdd('submit');logCell('submit',0,'to','Demo University');logCell('submit',0,'st','Submitted')")
        a1 = J("f4Ok(studyGet())")
        J("(()=>{const o=studyGet();o.write.F4.read={};studySet(o)})()")
        ok(a1 is True and J("f4Ok(studyGet())") is True, '[%s] the step is done with or without the reading ticks' % lang)
        # keyboard tick keeps focus on that box
        J("subOpen('review','F4')"); pg.wait_for_timeout(300)
        pg.focus('#f4Read input[data-k="terms"]'); pg.keyboard.press(' '); pg.wait_for_timeout(300)
        ok(J("document.activeElement&&document.activeElement.dataset.k") == 'terms', '[%s] focus stays on the ticked box after a keyboard tick' % lang)
        # Check citations opens the citation check above the step
        J("document.querySelectorAll('#f4Read button')[0].click()"); pg.wait_for_timeout(400)
        ok(J("!!(document.getElementById('ccDlg')&&document.getElementById('ccDlg').open)"), '[%s] Check citations opens the citation check' % lang)
        J("try{document.getElementById('ccDlg').close()}catch(e){}")
        # Open Find shows the Find bar, also from Home and on a phone
        J("try{apHomeShow()}catch(e){}"); pg.wait_for_timeout(200)
        J("subOpen('review','F4')"); pg.wait_for_timeout(300)
        J("document.querySelectorAll('#f4Read button')[1].click()"); pg.wait_for_timeout(500)
        r = J("(()=>{const b=document.getElementById('findReplaceBar'),r=b&&b.getBoundingClientRect();return [!!r&&r.width>0&&r.height>0,document.activeElement&&document.activeElement.id,document.getElementById('subDlg').open]})()")
        ok(r[0] and r[1] == 'findInput' and not r[2], '[%s] Open Find shows the Find bar with the cursor in it: %s' % (lang, r))
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
