"""Version 184: the reader sheet on step F3. The student picks a chapter from the document's headings and prints a
one-page sheet with three questions (where did you get lost; the main point in your own words; more or less of
what), credited to Golding (2017, p. 52). "Type in the answers" opens the paste box with "Classmate" chosen."""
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
        J("openSaveAsProject();document.getElementById('sapName').value='Reader';saveAsProject();try{document.getElementById('stageIntroDlg').close()}catch(e){}")
        J("editor.innerHTML='<h1>Chapter 1 Introduction</h1><p>Text.</p><h1>Chapter 2 Review of literature</h1><p>Text.</p><h1>Ch &lt;b&gt;3&lt;/b&gt;</h1>';editor.dispatchEvent(new Event('input',{bubbles:true}))")
        if lang == 'hi': J("LS.set('appu_lang','hi');try{applyLang()}catch(e){}")
        J("subOpen('review','F3')"); pg.wait_for_timeout(400)
        ok(J("!!document.getElementById('rsBox')"), '[%s] the reader-sheet box is on step F3' % lang)
        opts = J("[...document.querySelectorAll('#rsCh option')].map(o=>o.value)")
        ok(opts == ['', 'Chapter 1 Introduction', 'Chapter 2 Review of literature', 'Ch <b>3</b>'], '[%s] chapters come from the document headings: %s' % (lang, opts))
        J("window.__w=null;window.open=()=>{const d={html:'',open(){},write(h){this.html+=h},close(){}};window.__w={document:d,focus(){},print(){}};return window.__w}")
        pg.select_option('#rsCh', 'Chapter 2 Review of literature'); J("rsPrint()"); pg.wait_for_timeout(800)
        h = J("window.__w&&window.__w.document.html||''")
        ok('Chapter 2 Review of literature' in h, '[%s] the sheet names the chosen chapter' % lang)
        if lang == 'en':
            ok('Where did you get lost' in h and 'main point' in h and 'more of, or less of' in h, '[en] three questions on the sheet')
        else:
            ok('कहाँ उलझे' in h and 'मुख्य बात' in h and 'ज़्यादा, या किसे कम' in h, '[hi] three questions in Hindi')
        ok('Golding (2017)' in h and h.count('class="rsl"') == 14, '[%s] credited, with writing lines (%d)' % (lang, h.count('class="rsl"')))
        J("document.getElementById('rsCh').value='Ch <b>3</b>';rsPrint()"); pg.wait_for_timeout(700)
        ok('Ch &lt;b&gt;3&lt;/b&gt;' in J("window.__w.document.html"), '[%s] a heading with markup is printed as text' % lang)
        J("rsAnswers()"); pg.wait_for_timeout(300)
        ok(not J("document.getElementById('cmtPaste').hidden") and J("document.getElementById('cmtPasteFrom').value") == 'Classmate' and J("document.activeElement.id") == 'cmtPasteT', '[%s] "Type in the answers" opens the paste box from Classmate' % lang)
        pg.fill('#cmtPasteT', 'Lost on page 12, second paragraph\nThe main point is that sleep predicts anxiety'); J("cmtPasteAdd()"); pg.wait_for_timeout(300)
        rows = J("logRows(studyGet(),'supervisor')")
        ok(len(rows) == 2 and all(r['from'] == 'Classmate' for r in rows), '[%s] the answers become rows from Classmate' % lang)
        if size[0] < 500:
            ok(J("(()=>{const e=document.getElementById('rsBox');return e.scrollWidth<=e.clientWidth+2})()"), '[phone] the box does not overflow sideways')
        real = [e for e in errors if 'favicon' not in str(e)]
        ok(not real, '[%s] no page errors: %s' % (lang, real[:3]))
        b.close()
print('ALL PASS' if not fails else '%d FAIL' % len(fails)); sys.exit(1 if fails else 0)
